"""Add/update the Google Gemini (free tier) provider in OpenCode and probe models.

Usage:
    python setup_gemini_provider.py                 # add provider only (key file expected)
    python setup_gemini_provider.py --key <KEY>     # write ~/.config/opencode/gemini.key, add, probe
    python setup_gemini_provider.py --probe         # probe the key file and set the default model

Provider: gemini (OpenAI-compatible endpoint
https://generativelanguage.googleapis.com/v1beta/openai), apiKey read from
{file:~/.config/opencode/gemini.key}. Registers the 10 free-tier models
(chat, decision, transcribe); the first chat model that answers a tiny probe
(default: gemini-3.5-flash-lite) becomes the OpenCode default.
"""

import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.request

CONFIG = os.path.expanduser("~/.config/opencode/opencode.json")
KEY_FILE = os.path.expanduser("~/.config/opencode/gemini.key")
PROVIDER = "gemini"
BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"

# Free-tier limits per model (per-minute / per-day), as supplied for the
# 10-model free tier table. Probe with spacing + 429 retry honoring Retry-After.
FREE_TIER_LIMITS = {
    "gemma-4-26b-a4b-it": {"rpm": 30, "tpm": 16000, "rpd": 14400},
    "gemini-3.5-flash-lite": {"rpm": 15, "tpm": 0, "rpd": 500},
    "gemini-3.1-flash-lite": {"rpm": 15, "tpm": 0, "rpd": 500},
    "gemini-3.8-flash": {"rpm": 5, "tpm": 250000, "rpd": 20},
    "gemini-3.6-flash": {"rpm": 5, "tpm": 250000, "rpd": 20},
    "gemini-helium": {"rpm": 5, "tpm": 250000, "rpd": 20},
    "gemini-4-hydrogen": {"rpm": 5, "tpm": 250000, "rpd": 20},
    "gemini-decision-2": {"rpm": 200, "tpm": 50000, "rpd": 10000},
    "gemini-decision-1": {"rpm": 200, "tpm": 50000, "rpd": 10000},
    "gemini-transcribe-1": {"rpm": 30, "tpm": 100000, "rpd": 300},
}
PROBE_SPACING_S = 3.0


def _retry_delay_s(exc):
    """Honour 'Please retry in <n>s' / Retry-After, default 5 s, cap 60 s."""
    try:
        body = exc.read().decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        body = ""
    m = re.search(r"Please retry in\s*([\d.]+)\s*s", body)
    if m:
        return min(60.0, float(m.group(1)) + 1.0)
    if getattr(exc, "headers", None) and exc.headers.get("Retry-After"):
        try:
            return min(60.0, float(exc.headers["Retry-After"]) + 1.0)
        except ValueError:
            pass
    return 5.0


# (alias, modelID, display name, kind) — 16 models.
# Order = probe/recovery priority: models confirmed live (2026-12-31 probe,
# tiny "ok" request) first, then the earlier 10-model set (some temporarily
# 503/429/timeout), then decision/transcribe.
# kind: chat = text/image chat, decision = fast classifier/probability,
#       audio = speech-to-text (audio input).
MODELS = [
    ("gemini-flash-lite-latest", "gemini-flash-lite-latest",
     "Gemini Flash Lite Latest (free tier, default)", "chat"),
    ("gemini-3-flash-preview", "gemini-3-flash-preview",
     "Gemini 3 Flash Preview (free tier, fast)", "chat"),
    ("gemini-3.1-flash-lite", "gemini-3.1-flash-lite",
     "Gemini 3.1 Flash Lite (free tier, fast)", "chat"),
    ("gemini-3.1-flash-lite-preview", "gemini-3.1-flash-lite-preview",
     "Gemini 3.1 Flash Lite Preview (free tier)", "chat"),
    ("gemini-2.5-flash", "gemini-2.5-flash",
     "Gemini 2.5 Flash (free tier)", "chat"),
    ("gemini-3.5-flash-lite", "gemini-3.5-flash-lite",
     "Gemini 3.5 Flash Lite (free tier)", "chat"),
    ("gemini-3.5-flash", "gemini-3.5-flash",
     "Gemini 3.5 Flash (free tier, slow/intermittent)", "chat"),
    ("gemma-4-31b-it", "gemma-4-31b-it",
     "Gemma 4 31B IT (open weights, free tier)", "chat"),
    ("gemini-3.6-flash", "gemini-3.6-flash",
     "Gemini 3.6 Flash (free tier, 5 RPM)", "chat"),
    ("gemma-4-26b-a4b-it", "gemma-4-26b-a4b-it",
     "Gemma 4 26B A4B IT (open weights, free tier)", "chat"),
    ("gemini-3.8-flash", "gemini-3.8-flash",
     "Gemini 3.8 Flash (free tier, 5 RPM)", "chat"),
    ("gemini-helium", "gemini-helium",
     "Gemini Helium (experimental, free tier, 5 RPM)", "chat"),
    ("gemini-4-hydrogen", "gemini-4-hydrogen",
     "Gemini 4 Hydrogen (next-gen lite, free tier, 5 RPM)", "chat"),
    ("gemini-decision-2", "gemini-decision-2",
     "Gemini Decision 2 (classifier/probability, free tier)", "decision"),
    ("gemini-decision-1", "gemini-decision-1",
     "Gemini Decision 1 (classifier/probability, free tier)", "decision"),
    ("gemini-transcribe-1", "gemini-transcribe-1",
     "Gemini Transcribe 1 (speech-to-text, free tier)", "audio"),
]


def _model_shape(kind):
    if kind == "audio":
        return {
            "capabilities": {
                "tools": False,
                "input": ["audio"],
                "output": ["text"],
                "reasoning": {"supported": False},
            },
            "limit": {"context": 1048576, "input": 1048576, "output": 65536},
        }
    if kind == "decision":
        return {
            "capabilities": {
                "tools": False,
                "input": ["text"],
                "output": ["text"],
                "reasoning": {"supported": False},
            },
            "limit": {"context": 1048576, "input": 1048576, "output": 8192},
        }
    return {
        "capabilities": {
            "tools": True,
            "input": ["text", "image"],
            "output": ["text"],
            "reasoning": {"supported": True, "effort": ["low", "medium", "high"]},
        },
        "limit": {"context": 1048576, "input": 1048576, "output": 65536},
    }


def load_config():
    with open(CONFIG, encoding="utf-8") as f:
        return json.load(f)


def save_config(cfg):
    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = f"{CONFIG}.bak-gemini-{stamp}"
    shutil.copy2(CONFIG, backup)
    tmp = CONFIG + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, CONFIG)
    print(f"updated {CONFIG} (backup: {backup})")


def ensure_provider(cfg):
    prov = cfg["providers"].setdefault(PROVIDER, {})
    prov.setdefault("name", "Google Gemini API (free tier)")
    prov.setdefault("package", "@opencode/ai/providers/openai-compatible")
    prov.setdefault("settings", {})
    prov["settings"]["baseURL"] = BASE_URL
    prov["settings"]["apiKey"] = "{file:~/.config/opencode/gemini.key}"
    prov.setdefault("compatibility", {})["reasoningField"] = "reasoning_content"
    new_models = {}
    for alias, model_id, display, kind in MODELS:
        m = {"modelID": model_id, "name": display}
        m.update(_model_shape(kind))
        new_models[alias] = m
    prov["models"] = new_models
    return prov


def request(method, path, key, body=None, timeout=20):
    url = BASE_URL + path
    headers = {"Authorization": f"Bearer {key}"}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, json.loads(r.read() or b"{}")


def probe_model(key, model_id, attempts=3):
    """Tiny probe; on 429 wait the API's 'Please retry in <s>s' and retry."""
    last = ""
    for attempt in range(attempts):
        try:
            status, data = request("POST", "/chat/completions", key, {
                "model": model_id,
                "messages": [{"role": "user", "content": "ok"}],
                "max_tokens": 16,
                "temperature": 0,
                "stream": False,
            }, timeout=20)
            choices = data.get("choices") or []
            ok = bool(status == 200 and choices and (choices[0].get("message") or {}).get("content"))
            return ok, f"HTTP {status}"
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code == 429 and attempt + 1 < attempts:
                delay = _retry_delay_s(e)
                print(f"  429 on {model_id} (attempt {attempt + 1}/{attempts}) — retrying in {delay:.1f}s")
                time.sleep(delay)
                continue
            return False, f"{last}: {e.read()[:200].decode('utf-8', 'replace')}"
        except Exception as e:  # noqa: BLE001
            return False, f"{type(e).__name__}: {e}"
    return False, f"{last} after {attempts} attempts"


def main() -> int:
    args = sys.argv[1:]
    key_arg = None
    do_probe = False
    if "--key" in args:
        i = args.index("--key")
        key_arg = args[i + 1] if i + 1 < len(args) else None
        do_probe = True
    elif "--probe" in args:
        do_probe = True

    if key_arg:
        os.makedirs(os.path.dirname(KEY_FILE), exist_ok=True)
        with open(KEY_FILE, "w", encoding="ascii") as f:
            f.write(key_arg.strip())
        print(f"wrote {KEY_FILE} ({len(key_arg.strip())} chars)")

    cfg = load_config()
    ensure_provider(cfg)
    if not do_probe:
        save_config(cfg)
        print(f"provider={PROVIDER} baseURL={BASE_URL} key={{file:~/.config/opencode/gemini.key}}")
        print("next: put your AI Studio key in ~/.config/opencode/gemini.key, then run --probe")
        return 0

    if not os.path.exists(KEY_FILE):
        print(f"key file missing: {KEY_FILE} (add provider only, no probe)")
        save_config(cfg)
        return 1
    with open(KEY_FILE, encoding="utf-8") as f:
        key = f.read().strip()
    if not key:
        print("key file is empty")
        return 1

    try:
        status, data = request("GET", "/models", key, timeout=20)
        ids = [d["id"] for d in data.get("data") or []]
        print(f"GET /models HTTP {status}: {len(ids)} models")
        wanted = {model_id for _a, model_id, _d, _k in MODELS}
        print("  present:", sorted(i.split("/", 1)[-1] for i in ids if i.split("/", 1)[-1] in wanted))
        print("  missing:", sorted(w for w in wanted if "models/" + w not in ids and w not in ids))
    except Exception as e:  # noqa: BLE001
        print(f"GET /models failed: {type(e).__name__}: {e}")

    working = None
    first = True
    for alias, model_id, _display, kind in MODELS:
        if kind != "chat":  # decision/audio endpoints are not chat models
            continue
        if not first:
            time.sleep(PROBE_SPACING_S)  # stay under the free-tier RPM/token quota
        first = False
        ok, info = probe_model(key, model_id)
        print(f"probe {model_id}: {'OK' if ok else 'FAIL'} ({info})")
        if ok:
            working = (alias, model_id)
            break
    save_config(cfg)
    if working:
        cfg = load_config()
        ensure_provider(cfg)
        cfg["model"] = f"{PROVIDER}/{working[0]}"
        save_config(cfg)
        print(f"default model set to {cfg['model']} ({working[1]})")
        return 0
    print("all chat models failed — check the key and free-tier capacity, then retry --probe")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
