#!/usr/bin/env bash
# Drama-3-Japanese v2 on DGX Spark (GB10, 128 GB unified memory).
# Installs SGLang-Omni into ~/venvs/sgl-omni, serves the model on :8000,
# then smoke-tests one Japanese utterance. Run on the Spark itself:
#   bash tools/drama3_spark.sh
set -euo pipefail

MODEL="${MODEL:-Aratako/Drama-3-Japanese-v2}"
PORT="${PORT:-8000}"
VENV="${VENV:-$HOME/venvs/sgl-omni}"

command -v nvidia-smi >/dev/null || { echo "nvidia-smi not found - is this a DGX Spark?"; exit 1; }
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader

python3 -m venv "$VENV"
# shellcheck disable=SC1091
source "$VENV/bin/activate"
pip install -U pip
pip install "sglang[all]" "sglang-omni"

echo "Serving $MODEL on http://127.0.0.1:$PORT ..."
sgl-omni serve --model-path "$MODEL" --port "$PORT" &
SERVER_PID=$!
trap 'kill "$SERVER_PID" 2>/dev/null || true' EXIT

for _ in $(seq 1 60); do
  curl -sf "http://127.0.0.1:$PORT/health" >/dev/null 2>&1 && break
  sleep 10
done

curl -s "http://127.0.0.1:$PORT/v1/audio/speech" \
  -H 'Content-Type: application/json' \
  -d '{"input":"[calm, matter-of-fact]手続きは以上です。何かあれば、いつでも聞いてくださいね。","response_format":"wav"}' \
  --output drama3_smoke.wav
echo "smoke test: drama3_smoke.wav ($(stat -c%s drama3_smoke.wav 2>/dev/null || stat -f%z drama3_smoke.wav) bytes)"
wait "$SERVER_PID"
