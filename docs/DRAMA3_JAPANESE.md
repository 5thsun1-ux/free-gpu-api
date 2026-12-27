# Drama-3-Japanese v2 on DGX Spark

**English** | [한국어](DRAMA3_JAPANESE.ko.md)

Japanese single-speaker TTS: a fine-tune of Fish Audio Drama 3
(`Aratako/Drama-3-Japanese-v2`), served with **SGLang-Omni**.

## Why DGX Spark

| | |
|---|---|
| Model | 35.9B params: BF16 3.69B + **F8_E4M3 32.21B** (FP8 MoE experts) |
| Weights | ~39.6 GB total |
| Spark | NVIDIA GB10, **128 GB unified memory**, CUDA, Linux aarch64 |
| Fit | Weights fit easily; KV + audio decode have ample headroom |

Not a TPU fit in practice: the checkpoint is `bsgemm-moe` (CUDA MoE
kernel) and the reference server is SGLang-Omni (CUDA). Kaggle T4 ×2
(32 GB) is also too small for the 39.6 GB checkpoint.

## Install (DGX Spark, Linux)

```bash
# 1) Python 3.11+ venv, then SGLang-Omni with Drama 3 support
python3 -m venv ~/venvs/sgl-omni
source ~/venvs/sgl-omni/bin/activate
pip install -U pip
pip install "sglang[all]" "sglang-omni"   # follow the SGLang-Omni Drama 3 cookbook for the exact release
```

Or run `tools/drama3_spark.sh` (checks `nvidia-smi`, creates the venv,
installs, serves, and smoke-tests).

## Serve

```bash
sgl-omni serve --model-path Aratako/Drama-3-Japanese-v2 --port 8000
```

OpenAI-compatible audio endpoint: `POST http://localhost:8000/v1/audio/speech`.

## Generate

```bash
curl http://localhost:8000/v1/audio/speech \
  -H 'Content-Type: application/json' \
  -d '{"input":"[calm, matter-of-fact]手続きは以上です。何かあれば、いつでも聞いてくださいね。","response_format":"wav"}' \
  --output output.wav
```

Voice / Style captions go first, in order: `[voice: ...][style: ...]text`.
Voice cloning: pass up to three same-speaker reference clips in
`references` (with transcripts) instead of a Voice caption.

## Notes

- Japanese only; single-speaker; up to 3 reference clips.
- Benchmarks (SGLang-Omni v0.3.0): Joyo Kanji reading accuracy 94.81%,
  JVS voice-cloning similarity slightly below the base Drama 3.
- License: Fish Audio Community License 1.0.
- Base model: `fishaudio/drama-3`. Inference code is upstream-compatible;
  just replace the model path.
