"""Probe Gemini free-tier chat models with a tiny request ("ok", max_tokens 16).

Usage: python probe_gemini_models.py [--timeout 45] [--spacing 2]
Writes gemini_probe_results.json next to this script and prints a table.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

KEY_FILE = os.path.expanduser("~/.config/opencode/gemini.key")
BASE = "https://generativelanguage.googleapis.com/v1beta/openai"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gemini_probe_results.json")

CANDIDATES = [
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
    "gemini-2.5-pro",
    "gemini-3-flash-preview",
    "gemini-3.1-flash-lite",
    "gemini-3.1-flash-lite-preview",
    "gemini-3.1-pro-preview",
    "gemini-3.1-pro-preview-customtools",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.6-flash",
    "gemini-3.7-flash",
    "gemini-3.8-flash",
    "gemini-4-argon",
    "gemini-4-carbon",
    "gemini-4-helium",
    "gemini-4-hydrogen",
    "gemini-4-neon",
    "gemini-helium",
    "gemini-flash-latest",
    "gemini-flash-lite-latest",
    "gemini-pro-latest",
    "gemini-omni-1.1-flash",
    "gemini-omni-1.2-flash",
    "gemini-omni-flash-preview",
    "gemma-4-26b-a4b-it",
    "gemma-4-31b-it",
]


def probe(key, model, timeout, attempts=2):
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": "ok"}],
        "max_tokens": 16,
        "temperature": 0,
        "stream": False,
    }).encode()
    t0 = time.time()
    last = ""
    for attempt in range(attempts):
        req = urllib.request.Request(
            BASE + "/chat/completions", data=body,
            headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                data = json.loads(r.read() or b"{}")
            dt = time.time() - t0
            ch = (data.get("choices") or [{}])[0].get("message") or {}
            content = (ch.get("content") or ch.get("reasoning_content") or "").strip()
            ok = r.status == 200 and bool(content)
            return {"model": model, "ok": ok, "status": r.status,
                    "seconds": round(dt, 2), "reply": content[:60]}
        except urllib.error.HTTPError as e:
            dt = time.time() - t0
            raw = ""
            try:
                raw = e.read().decode("utf-8", "replace")
            except Exception:
                pass
            last = f"HTTP {e.code}"
            if e.code == 429 and attempt + 1 < attempts:
                m = re.search(r"Please retry in\s*([\d.]+)\s*s", raw)
                delay = min(30.0, (float(m.group(1)) + 1) if m else 5.0)
                print(f"  429 {model} retry in {delay:.1f}s", flush=True)
                time.sleep(delay)
                continue
            return {"model": model, "ok": False, "status": e.code,
                    "seconds": round(dt, 2), "error": raw[:180]}
        except Exception as e:  # timeout etc.
            return {"model": model, "ok": False, "status": None,
                    "seconds": round(time.time() - t0, 2),
                    "error": f"{type(e).__name__}: {str(e)[:120]}"}
    return {"model": model, "ok": False, "status": None,
            "seconds": round(time.time() - t0, 2), "error": last}


def _spec_gap(model):
    """Wait at least 60/RPM for the model we just probed (free-tier spec)."""
    try:
        import setup_gemini_provider as gem
        return gem.free_tier_interval_s(model)
    except Exception:  # noqa: BLE001
        return 60.0 / 15 * 1.1


def main():
    timeout = 45.0
    spacing = 2.0
    a = sys.argv[1:]
    if "--timeout" in a:
        timeout = float(a[a.index("--timeout") + 1])
    if "--spacing" in a:
        spacing = float(a[a.index("--spacing") + 1])
    key = open(KEY_FILE).read().strip()
    results = []
    prev = None
    for i, model in enumerate(CANDIDATES):
        if i and prev:
            # Respect the previous model's RPM: spacing is only a floor.
            time.sleep(max(spacing, _spec_gap(prev)))
        prev = model
        r = probe(key, model, timeout)
        results.append(r)
        flag = "OK  " if r["ok"] else "FAIL"
        extra = r.get("reply") or r.get("error") or ""
        print(f"{flag} {model:42s} {r['seconds']:6.2f}s  {extra[:90]}", flush=True)
        json.dump(results, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("PROBE_DONE", flush=True)


if __name__ == "__main__":
    main()
