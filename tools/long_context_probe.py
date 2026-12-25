"""Send a >N-token-filled prompt to an OpenAI-compatible server and check recall.

Usage:
    python long_context_probe.py <base_url> <api_key> <model_id> [repeat] [max_tokens]

repeat defaults to 3600 (~36k tokens of filler plus the instructions).
Prints TTFT, total time, prompt_tokens/completion_tokens from usage, and the
model's answer. Exits 1 if prompt_tokens <= 32768 (the old context limit) or
the secret passphrase is missing from the answer.
"""

import json
import sys
import time
import urllib.request

SECRET = "COBALT-7421-RIVER"


def main() -> int:
    if len(sys.argv) < 4:
        print(__doc__)
        return 2
    base = sys.argv[1].rstrip("/")
    key = sys.argv[2]
    model = sys.argv[3]
    repeat = int(sys.argv[4]) if len(sys.argv) > 4 else 3600
    max_tokens = int(sys.argv[5]) if len(sys.argv) > 5 else 64

    filler_unit = "The quick brown fox jumps over the lazy dog. "
    prompt = (
        f"Remember this secret passphrase: {SECRET}. It must be recalled at the end.\n\n"
        + filler_unit * repeat
        + "\nQuestion: What is the secret passphrase given at the start? Reply with only the passphrase."
    )
    print(f"filler repeats={repeat} chars={len(prompt)} (approx tokens={len(prompt)//4})", flush=True)

    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": 0,
        "stream": True,
        "stream_options": {"include_usage": True},
    }).encode()
    req = urllib.request.Request(
        base + "/chat/completions",
        data=body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    t0 = time.time()
    first = None
    reasoning_parts, content_parts = [], []
    usage = None
    finish = None
    with urllib.request.urlopen(req, timeout=1800) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data: "):
                continue
            payload = line[6:]
            if payload == "[DONE]":
                break
            try:
                obj = json.loads(payload)
            except json.JSONDecodeError:
                continue
            if obj.get("usage"):
                usage = obj["usage"]
            for ch in obj.get("choices") or []:
                if ch.get("finish_reason"):
                    finish = ch["finish_reason"]
                d = ch.get("delta") or {}
                if d.get("reasoning_content"):
                    if first is None:
                        first = time.time() - t0
                    reasoning_parts.append(d["reasoning_content"])
                if d.get("content"):
                    if first is None:
                        first = time.time() - t0
                    content_parts.append(d["content"])
    total = time.time() - t0
    content = "".join(content_parts)
    reasoning = "".join(reasoning_parts)
    print(f"first_token_s={first if first is not None else -1:.2f} total_s={total:.2f} finish={finish}", flush=True)
    print("usage=", usage, flush=True)
    print("reasoning[:300]=", reasoning[:300].replace("\n", " "), flush=True)
    print("content=", content.strip(), flush=True)
    prompt_tokens = (usage or {}).get("prompt_tokens", 0)
    ok = prompt_tokens > 32768 and SECRET in content
    print(f"PROMPT_TOKENS={prompt_tokens} SECRET_IN_ANSWER={SECRET in content} OK={ok}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
