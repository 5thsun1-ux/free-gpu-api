"""Colab GPU server: Strata engine serving a model on ONE free T4.

Runs on a Google Colab GPU runtime (Linux, root). Installs the Strata
Terminal (no admin rights), then launches the engine with a Cloudflare quick
tunnel. Strata itself starts the tunnel; this script prints
``PUBLIC_URL=...`` / ``API_KEY=...`` once /v1/models answers, benchmarks one
streaming request (``TOK_S=...``), then stays alive while the runtime lives.
A key is required: with one, the tunnel hostname passes Strata's DNS-rebinding
host check.

Environment variables (defaults shown):
    STRATA_FAMILY    inkling-2-mini
    STRATA_MODEL     SQ-10           (10.47 GB native .strata, 100% VRAM on 12 GiB)
    GPU              0
    CONTEXT          256k           (T4 15 GiB + 12 GiB RAM: FP8 KV, 4.3 GiB host KV offload)
    PORT             8081           (8080 is already bound by a node process on Colab VMs)
    WORK_DIR         /content/strata-work
"""

import json
import os
import re
import subprocess
import time
import urllib.request

WORK = os.environ.get("WORK_DIR", "/content/strata-work")
FAMILY = os.environ.get("STRATA_FAMILY", "inkling-2-mini")
MODEL = os.environ.get("STRATA_MODEL", "SQ-10")
GPU = os.environ.get("GPU", "0")
CONTEXT = os.environ.get("CONTEXT", "256k")
PORT = os.environ.get("PORT", "8081")


def run(cmd, **kw):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run(cmd, check=True, **kw)


def main() -> None:
    os.makedirs(WORK, exist_ok=True)
    env = dict(os.environ)
    env["PATH"] = os.path.expanduser("~/.local/bin") + ":" + env.get("PATH", "")

    # 1) cloudflared (Strata finds it via STRATA_CLOUDFLARED / PATH)
    cf = os.path.join(WORK, "cloudflared")
    if not os.path.exists(cf):
        run(["curl", "-L", "-o", cf,
             "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64"])
        os.chmod(cf, 0o755)
    env["STRATA_CLOUDFLARED"] = cf

    # 2) Strata Terminal (installs under ~/.local/share/strata, no sudo)
    strata = os.path.expanduser("~/.local/bin/strata")
    if not os.path.exists(strata):
        install_sh = os.path.join(WORK, "strata-install.sh")
        run(["curl", "-fsSL", "--connect-timeout", "15", "--max-time", "120",
             "https://github.com/Niko1221/Strata/releases/latest/download/install.sh",
             "-o", install_sh])
        run(["sh", install_sh], env=env)

    # 3) Launch: downloads the CUDA engine + model files, starts the
    #    OpenAI-compatible server and its own quick tunnel.
    #    --no-tui returns once serving; the server keeps running.
    log_path = os.path.join(WORK, "strata-launch.log")
    with open(log_path, "w") as log:
        proc = subprocess.run(
            [strata, "launch", "--family", FAMILY, "--model", MODEL,
             "--gpu", GPU, "--parallel", "1", "--vision", "off",
             "--context", CONTEXT, "--access", "cloudflare",
             "--port", PORT, "--new-key", "--yes", "--no-tui"],
            stdout=log, stderr=subprocess.STDOUT, env=env)
    out = open(log_path, errors="ignore").read()
    print(out[-4000:], flush=True)
    if proc.returncode != 0:
        raise RuntimeError(f"strata launch exited {proc.returncode}; see strata-launch.log")

    # An API key turns off the DNS-rebinding host check, so the tunnel
    # hostname is reachable. Print it once for the OpenCode provider.
    api_key = ""
    try:
        shown = subprocess.run([strata, "launch", "--show-key"],
                               capture_output=True, text=True, env=env, timeout=60)
        print("SHOW-KEY:", shown.stdout[-500:], shown.stderr[-500:], flush=True)
        m = re.search(r"\b([A-Za-z0-9_-]{16,})\b", shown.stdout)
        if m:
            api_key = m.group(1)
            print(f"API_KEY={api_key}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"--show-key failed: {exc}", flush=True)

    m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", out)
    if not m:
        raise RuntimeError("no trycloudflare URL in strata launch output")
    public_url = m.group(0)
    print(f"PUBLIC_URL={public_url}", flush=True)
    print(f"OPENAI_BASE_URL={public_url}/v1", flush=True)

    # 4) Wait for the server, then report the model id it serves
    base = f"http://127.0.0.1:{PORT}/v1"
    auth = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    for _ in range(120):
        try:
            req = urllib.request.Request(base + "/models", headers=auth)
            with urllib.request.urlopen(req, timeout=10) as r:
                data = json.loads(r.read())
                print("MODELS:", data, flush=True)
                break
        except Exception:
            time.sleep(5)
    else:
        raise RuntimeError("local /v1/models never answered")

    # 5) One streaming benchmark (non-fatal)
    try:
        body = json.dumps({
            "model": data["data"][0]["id"],
            "messages": [{"role": "user", "content": "Reply with: OK"}],
            "max_tokens": 32, "temperature": 0.1, "stream": True,
        }).encode()
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        req = urllib.request.Request(base + "/chat/completions", data=body, headers=headers)
        t0, n = time.time(), 0
        with urllib.request.urlopen(req, timeout=300) as r:
            for raw in r:
                if raw.startswith(b"data: ") and b'"delta"' in raw:
                    n += 1
        dt = time.time() - t0
        print(f"BENCH chunks={n} seconds={dt:.1f} TOK_S={n / max(dt, 0.1):.2f}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"BENCH failed: {exc}", flush=True)

    # 6) Stay alive while the server answers
    fails = 0
    while True:
        time.sleep(60)
        try:
            req = urllib.request.Request(base + "/models", headers=auth)
            with urllib.request.urlopen(req, timeout=10):
                fails = 0
                print("heartbeat: serving", flush=True)
        except Exception:
            fails += 1
            if fails >= 3:
                print("server stopped answering; exiting", flush=True)
                return


if __name__ == "__main__":
    main()
