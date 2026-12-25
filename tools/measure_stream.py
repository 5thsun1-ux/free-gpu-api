"""Measure real streaming speed of an OpenAI-compatible endpoint.

Usage: python measure_stream.py <base_url> <api_key> <model>
"""
import json
import sys
import time
import urllib.request

base, key, model = sys.argv[1], sys.argv[2], sys.argv[3]
prompt = sys.argv[4] if len(sys.argv) > 4 else "Count from 1 to 20, one number per line."
max_tokens = int(sys.argv[5]) if len(sys.argv) > 5 else 200
body = json.dumps({
    "model": model,
    "messages": [{"role": "user", "content": prompt}],
    "max_tokens": max_tokens,
    "temperature": 0.1,
    "stream": True,
}).encode()

req = urllib.request.Request(
    base.rstrip("/") + "/chat/completions", data=body,
    headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
)
t0 = time.time()
first = None
chunks = 0
reasoning_chunks = 0
content_chunks = 0
usage = None
content_parts = []
reasoning_parts = []
finish = None
with urllib.request.urlopen(req, timeout=300) as r:
    for raw in r:
        line = raw.decode("utf-8", "replace").strip()
        if not line.startswith("data: "):
            continue
        payload = line[6:]
        if payload == "[DONE]":
            break
        try:
            obj = json.loads(payload)
        except Exception:
            continue
        if first is None:
            first = time.time() - t0
        chunks += 1
        if obj.get("usage"):
            usage = obj["usage"]
        for ch in obj.get("choices", []):
            if ch.get("finish_reason"):
                finish = ch["finish_reason"]
            d = ch.get("delta", {}) or {}
            if d.get("reasoning_content"):
                reasoning_chunks += 1
                reasoning_parts.append(d["reasoning_content"])
            if d.get("content"):
                content_chunks += 1
                content_parts.append(d["content"])
dt = time.time() - t0
print(f"chunks={chunks} content_chunks={content_chunks} reasoning_chunks={reasoning_chunks}")
print(f"first_token_s={first:.2f} total_s={dt:.2f} finish={finish}")
print(f"content_tok_s={(content_chunks + reasoning_chunks) / max(dt, 0.001):.2f} (delta-based)")
print(f"usage={usage}")
print("--- reasoning (first 500) ---")
print("".join(reasoning_parts)[:500])
print("--- content ---")
print("".join(content_parts)[:1000])
