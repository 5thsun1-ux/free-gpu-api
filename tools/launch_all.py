#!/usr/bin/env python3
"""Launch all six free-API sources in priority order (one click).

  1 Gemini (free)      probe recovery models, set OpenCode default
  2 EXAONE (free)      probe k-exaone_v2.5
  3 Kaggle             push (if needed) -> wait RUNNING -> read PUBLIC_URL/API_KEY
                       -> update OpenCode provider (kaggle-qwen4)
  4 Colab              create T4 session -> upload runner -> launch Strata 256K
                       -> poll PUBLIC_URL/API_KEY -> update OpenCode (colab-inkling)
  5 DeepSeek           open web chat + probe API (if key present)
  6 Local AI           generate launch-<engine>.ps1 (PID kill -> start -> weights
                       loaded -> dashboard) and run it, poll /v1/models

Usage:
    python launch_all.py [--skip-kaggle] [--skip-colab] [--skip-local]
                         [--kaggle-wait 60] [--colab-wait 15] [--local-provider basalt]
                         [--no-browser]

Progress goes to stdout and logs\\launch-all-<timestamp>.log.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))

import free_api_hub as hub          # noqa: E402
import setup_gemini_provider as gem # noqa: E402

LOG_DIR = BASE / "logs"


def log(msg, fh=None):
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    if fh:
        fh.write(line + "\n")
        fh.flush()


def run(cmd, timeout=120, fh=None):
    log(f"$ {' '.join(map(str, cmd))}", fh)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    try:
        r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True,
                           timeout=timeout, env=env, cwd=str(BASE))
        out = (r.stdout or "") + (r.stderr or "")
        log(f"exit={r.returncode} {out.strip().splitlines()[-1] if out.strip() else ''}", fh)
        return r.returncode, out
    except Exception as e:  # noqa: BLE001
        log(f"ERR {type(e).__name__}: {e}", fh)
        return 1, ""


def wait_for(patterns, fn, every, deadline_s, what, fh):
    """Poll fn() until all regexes match its output; return matched text or ''."""
    end = time.time() + deadline_s
    while time.time() < end:
        out = fn()
        if all(re.search(p, out, re.M) for p in patterns):
            return out
        time.sleep(every)
    return ""


def phase_gemini(fh):
    log("== 1 · Gemini (free) ==", fh)
    key = hub.read_key("gemini")
    if not key:
        log("Gemini: key missing (~/.config/opencode/gemini.key)", fh)
        return False
    cfg = gem.load_config()
    gem.ensure_provider(cfg)
    gem.save_config(cfg)
    for alias, model_id, _display in gem.MODELS:
        ok, info = gem.probe_model(key, model_id)
        log(f"Gemini {model_id}: {'OK' if ok else 'FAIL'} ({info})", fh)
        if ok:
            cfg = gem.load_config()
            gem.ensure_provider(cfg)
            cfg["model"] = f"gemini/{alias}"
            gem.save_config(cfg)
            log(f"Gemini ACTIVE: gemini/{alias} ({model_id})", fh)
            return True
    log("Gemini: all 5 models failed (free-tier capacity?)", fh)
    return False


def phase_exaone(fh):
    log("== 2 · EXAONE (free) ==", fh)
    key = hub.read_key("exaone")
    if not key:
        log("EXAONE: key missing (~/.config/opencode/exaone.key)", fh)
        return False
    ok, info = hub.probe_chat(hub.EXAONE_BASE, key, hub.EXAONE_MODEL[1])
    log(f"EXAONE {hub.EXAONE_MODEL[1]}: {'OK' if ok else 'FAIL'} ({info})", fh)
    return ok


def phase_kaggle(fh, wait_min):
    log("== 3 · Kaggle ==", fh)
    kernel = "your-kaggle-username/kaggle-strata-qwen4"
    rc, out = run([hub.KAGGLE_EXE, "kernels", "status", kernel], fh=fh)
    if "RUNNING" not in out and "QUEUED" not in out:
        log("Kaggle: pushing kernel...", fh)
        run([hub.KAGGLE_EXE, "kernels", "push", "-p", "serve-strata",
             "--accelerator", "NvidiaTeslaT4"], timeout=180, fh=fh)
    out = wait_for([r"KernelWorkerStatus\.RUNNING"],
                   lambda: run([hub.KAGGLE_EXE, "kernels", "status", kernel], fh=fh)[1],
                   15, wait_min * 60, "RUNNING", fh)
    if not out:
        log("Kaggle: still not RUNNING after wait (queue). Check later with watch_kernel.ps1.", fh)
        return False
    log("Kaggle: RUNNING — waiting for PUBLIC_URL/API_KEY in logs...", fh)
    out = wait_for([r"PUBLIC_URL=https://", r"API_KEY=sk-strata-"],
                   lambda: run([hub.KAGGLE_EXE, "kernels", "logs", kernel], timeout=90, fh=fh)[1],
                   20, 30 * 60, "logs", fh)
    if not out:
        log("Kaggle: logs did not show PUBLIC_URL/API_KEY in time.", fh)
        return False
    url = re.search(r"PUBLIC_URL=(https://\S+)", out).group(1)
    key = re.search(r"API_KEY=(sk-strata-\S+)", out).group(1)
    rc, o = run([sys.executable, "update_opencode_provider.py", url, key,
                 "qwen4-35b-a3b-gsq-rco-iq2_s"], timeout=120, fh=fh)
    log(f"Kaggle ACTIVE: {url} (OpenCode update rc={rc})", fh)
    return rc == 0


def phase_colab(fh, wait_min):
    log("== 4 · Colab ==", fh)
    rc, out = run([hub.COLAB_EXE, "sessions"], fh=fh)
    if "strata-t4" not in out:
        log("Colab: creating T4 session...", fh)
        rc, out = run([hub.COLAB_EXE, "new", "-s", "strata-t4", "--gpu", "T4"], timeout=180, fh=fh)
        if "READY" not in out and "strata-t4" not in out:
            log(f"Colab: session creation unclear: {out.strip()[:200]}", fh)
            return False
    run([hub.COLAB_EXE, "upload", "-s", "strata-t4",
         "serve-strata-colab/serve_strata_colab.py", "/content/serve_strata_colab.py"], timeout=120, fh=fh)
    rc, out = run([hub.COLAB_EXE, "exec", "-s", "strata-t4", "-f",
                   "serve-strata-colab/colab_launch_server.py"], timeout=120, fh=fh)
    log(f"Colab: launcher started ({out.strip().splitlines()[-1] if out.strip() else ''})", fh)
    out = wait_for([r"PUBLIC_URL=https://", r"API_KEY=sk-strata-"],
                   lambda: run([hub.COLAB_EXE, "exec", "-s", "strata-t4", "-f",
                                "serve-strata-colab/colab_poll.py"], timeout=120, fh=fh)[1],
                   15, wait_min * 60, "poll", fh)
    if not out:
        log("Colab: PUBLIC_URL/API_KEY not seen in time.", fh)
        return False
    url = re.search(r"PUBLIC_URL=(https://\S+)", out).group(1)
    key = re.search(r"API_KEY=(sk-strata-\S+)", out).group(1)
    rc, o = run([sys.executable, "serve-strata-colab/update_opencode_colab.py", url, key,
                 "inkling-2-mini-sq-10"], timeout=120, fh=fh)
    log(f"Colab ACTIVE: {url} (OpenCode update rc={rc})", fh)
    return rc == 0


def phase_deepseek(fh, no_browser):
    log("== 5 · DeepSeek ==", fh)
    if not no_browser:
        webbrowser.open(hub.DEEPSEEK_WEB)
        log("DeepSeek web chat opened in browser.", fh)
    key = hub.read_key("deepseek")
    if not key:
        log("DeepSeek API: key missing (~/.config/opencode/deepseek.key) — web chat only.", fh)
        return False
    ok, info = hub.probe_chat(hub.DEEPSEEK_BASE, key, "deepseek-chat")
    log(f"DeepSeek API deepseek-chat: {'OK' if ok else 'FAIL'} ({info})", fh)
    return ok


def phase_local(fh, provider_name):
    log("== 6 · Local AI one-click launcher ==", fh)
    providers, _ = hub.load_providers()
    local = [(n, p) for n, p in providers.items()
             if (p.get("baseURL") or "").startswith(("http://127.0.0.1", "http://localhost"))]
    if not local:
        log("Local: no local provider in OpenCode config.", fh)
        return False
    name, p = next(((n, pp) for n, pp in local if n == provider_name), local[0])
    try:
        port = __import__("urllib.parse", fromlist=["urlparse"]).urlparse(p["baseURL"]).port or 8080
    except Exception:
        port = 8080
    alias = next(iter(p.get("models") or {}), "")
    family = alias if alias in hub.STRATA_FAMILIES else "qwen4-35b-a3b"
    model = hub.STRATA_FAMILIES[family][0]
    engine = name.replace(" ", "-").replace("(", "").replace(")", "")
    d = BASE / "launchers"
    d.mkdir(parents=True, exist_ok=True)
    ps1 = d / f"launch-{engine}.ps1"
    ps1.write_text(hub.launcher_ps1(engine, port, hub.local_launch_command(family, model, port),
                                    f"http://127.0.0.1:{port}/v1/models"), encoding="utf-8")
    log(f"Local: launcher generated {ps1} (family={family}, model={model}, port={port})", fh)
    subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1)],
                     cwd=str(d), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = p["baseURL"]
    key = hub.resolve_key(p.get("apiKey", ""))
    for _ in range(30):
        time.sleep(4)
        ok, info = hub.probe_models(base, key)
        if ok:
            log(f"Local ACTIVE: {name} {base} ({info})", fh)
            return True
    log(f"Local: {name} not answering yet ({base}) — check {d / 'logs'}", fh)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-kaggle", action="store_true")
    ap.add_argument("--skip-colab", action="store_true")
    ap.add_argument("--skip-local", action="store_true")
    ap.add_argument("--kaggle-wait", type=int, default=60)
    ap.add_argument("--colab-wait", type=int, default=15)
    ap.add_argument("--local-provider", default=None)
    ap.add_argument("--no-browser", action="store_true")
    args = ap.parse_args()

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f"launch-all-{time.strftime('%Y%m%d-%H%M%S')}.log"
    fh = open(log_path, "w", encoding="utf-8")
    results = {}
    try:
        results["1 Gemini"] = phase_gemini(fh)
        results["2 EXAONE"] = phase_exaone(fh)
        if not args.skip_kaggle:
            results["3 Kaggle"] = phase_kaggle(fh, args.kaggle_wait)
        if not args.skip_colab:
            results["4 Colab"] = phase_colab(fh, args.colab_wait)
        results["5 DeepSeek"] = phase_deepseek(fh, args.no_browser)
        if not args.skip_local:
            results["6 Local"] = phase_local(fh, args.local_provider)
        log("=== SUMMARY ===", fh)
        for k, v in results.items():
            log(f"  {k}: {'OK' if v else 'FAIL/SKIP'}", fh)
        log(f"Log: {log_path}", fh)
    finally:
        fh.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
