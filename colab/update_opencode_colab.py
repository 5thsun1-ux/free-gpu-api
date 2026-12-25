"""Add/update an OpenCode provider for a Colab Strata server.

    python update_opencode_colab.py <PUBLIC_URL> <API_KEY> [MODEL_ID] [PROVIDER] [ALIAS]

Defaults: MODEL_ID=inkling-2-mini-sq-10, PROVIDER=colab-inkling, ALIAS=inkling-2-mini.
Backs up ~/.config/opencode/opencode.json, sets baseURL/apiKey/modelID, makes the
provider model the default, then verifies GET /v1/models returns HTTP 200 with the
model ID present.
"""
import json
import os
import shutil
import sys
import time
import urllib.request

CONFIG = os.path.expanduser("~/.config/opencode/opencode.json")


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    url = sys.argv[1].strip().rstrip("/")
    key = sys.argv[2].strip()
    model_id = sys.argv[3].strip() if len(sys.argv) > 3 else "inkling-2-mini-sq-10"
    provider = sys.argv[4].strip() if len(sys.argv) > 4 else "colab-inkling"
    alias = sys.argv[5].strip() if len(sys.argv) > 5 else "inkling-2-mini"
    if not url.startswith("http"):
        url = "https://" + url
    base = url if url.endswith("/v1") else url + "/v1"

    with open(CONFIG, encoding="utf-8") as f:
        cfg = json.load(f)
    prov = cfg["providers"].setdefault(provider, {})
    prov.setdefault("name", "Google Colab free T4 - Inkling-2-Mini SQ-10 256K (Strata + trycloudflare)")
    prov.setdefault("package", "@opencode/ai/providers/openai-compatible")
    prov.setdefault("settings", {})
    prov["settings"]["baseURL"] = base
    prov["settings"]["apiKey"] = key
    prov.setdefault("compatibility", {})["reasoningField"] = "reasoning_content"
    model = prov.setdefault("models", {}).setdefault(alias, {})
    model["modelID"] = model_id
    model["name"] = "Inkling-2-Mini SQ-10 (Colab free T4, Strata, 256K, ~20.5 tok/s)"
    model.setdefault("capabilities", {
        "tools": True,
        "input": ["text"],
        "output": ["text"],
        "reasoning": {"supported": True, "effort": ["low", "medium", "high"]},
    })
    model["limit"] = {"context": 262144, "input": 262144, "output": 8192}
    cfg["model"] = f"{provider}/{alias}"

    stamp = time.strftime("%Y%m%d-%H%M%S")
    backup = f"{CONFIG}.bak-colab-{stamp}"
    shutil.copy2(CONFIG, backup)
    tmp = CONFIG + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, CONFIG)
    print(f"updated {CONFIG} (backup: {backup})")
    print(f"provider={provider} baseURL={base} modelID={model.get('modelID')} default={cfg['model']}")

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
