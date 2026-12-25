"""Update the OpenCode provider for a (re)launched Kaggle Strata server.

The tunnel URL and API key rotate every time the Kaggle kernel restarts.
After reading PUBLIC_URL / API_KEY from the kernel logs, run:

    python update_opencode_provider.py <PUBLIC_URL> <API_KEY> [MODEL_ID]

It backs up ~/.config/opencode/opencode.json, updates the
``kaggle-qwen4`` provider settings/modelID, makes it the default model,
checks ``/v1/models`` and prints the result.
"""
import json
import os
import shutil
import sys
import time
import urllib.request

CONFIG = os.path.expanduser("~/.config/opencode/opencode.json")
PROVIDER = "kaggle-qwen4"
ALIAS = "qwen4-35b-a3b"


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    url = sys.argv[1].strip().rstrip("/")
    key = sys.argv[2].strip()
    model_id = sys.argv[3].strip() if len(sys.argv) > 3 else None
    if not url.startswith("http"):
        url = "https://" + url
    base = url if url.endswith("/v1") else url + "/v1"

    with open(CONFIG, encoding="utf-8") as f:
        cfg = json.load(f)
    prov = cfg["providers"].setdefault(PROVIDER, {})
    prov.setdefault("name", "Kaggle GPU Qwen4 35B-A3B MoE (free T4, Strata + trycloudflare)")
    prov.setdefault("package", "@opencode/ai/providers/openai-compatible")
    prov.setdefault("settings", {})
    prov["settings"]["baseURL"] = base
    prov["settings"]["apiKey"] = key
    prov.setdefault("compatibility", {})["reasoningField"] = "reasoning_content"
    models = prov.setdefault("models", {})
    model = models.setdefault(ALIAS, {})
    if model_id:
        model["modelID"] = model_id
    model["name"] = "Qwen4 35B-A3B MoE (Kaggle T4, Strata IQ2_S, 256K)"
    model.setdefault("capabilities", {"tools": True, "input": ["text"], "output": ["text"],
                                      "reasoning": {"supported": True, "effort": ["low", "medium", "high"]}})
    model["limit"] = {"context": 262144, "input": 262144, "output": 8192}
    cfg["model"] = f"{PROVIDER}/{ALIAS}"

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = f"{CONFIG}.bak-strata-{stamp}"
    shutil.copy2(CONFIG, backup)
    tmp = CONFIG + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, CONFIG)
    print(f"updated {CONFIG} (backup: {backup})")
    print(f"baseURL={base} modelID={model.get('modelID')} default={cfg['model']}")

    try:
        req = urllib.request.Request(base + "/models", headers={"Authorization": f"Bearer {key}"})
        with urllib.request.urlopen(req, timeout=30) as r:
            ids = [d["id"] for d in json.loads(r.read())["data"]]
        print(f"GET /models HTTP {r.status}: {ids}")
        if model.get("modelID") not in ids:
            print("WARNING: configured modelID is not in the served model list")
            return 1
    except Exception as exc:  # noqa: BLE001
        print(f"GET /models failed: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
