# Kaggle TPU v5e-8 — free rented TPU

**English** | [한국어](KAGGLE_TPU.ko.md)

Notebook → **Settings → Accelerator → TPU v5e-8**. It is a separate
free quota pool from the GPU: **20 GPU h/week + 20 TPU h/week = up to
50 h/week** (reset Saturday 09:00 KST / 00:00 UTC). Max session: GPU
12 h, **TPU 9 h**. TPU requires **Persona ID verification** (GPU needs
only phone verification). One running hour charges one quota hour,
whether it is 2 GPUs or 8 TPU chips.

## Specs (v5e-8, one host / one VM)

| | |
|---|---|
| Chips | 8 × v5e, 2×4 slice, single host |
| Memory | **128 GB HBM2** (8 × 16 GB), ~819 GB/s per chip, ~6.55 TB/s total |
| Compute | **1,576 TFLOPS** bf16 (197 × 8); int8 ~393–394 TOPS per chip |
| Host VM | `ct5lp-hightpu-8t` — 224 vCPU, 384 GB RAM, 2 NUMA nodes (GKE API) |

vs GPU T4 ×2: 32 GB GDDR6, ~640 GB/s, ~130 TFLOPS, 30 h/week.
TPU is a different class of hardware, but CUDA-only tooling does not run
on it: no Strata, llama.cpp, GGUF, EXL2, bitsandbytes, AWQ,
FlashAttention. Use JAX / TorchTPU / vLLM-TPU / SGLang-TPU instead.

## Engines (official)

| Engine | Notes |
|---|---|
| **vLLM-TPU / vLLM-JAX** (`tpu-inference`) | Most widely used serving engine; native TorchTPU backend |
| **SGLang-TPU / SGLang-JAX** | RadixAttention caching, structured output |
| **TorchTPU** (`torch.device("tpu")`) | Standard PyTorch code, eager or `torch.compile(backend="tpu")` |
| **MaxText / Tunix** (JAX native) | Fine-tuning / pretraining / RL |

## Models that fit 128 GB HBM (TP=8, bf16 unless noted)

| Family | Examples | Fit |
|---|---|---|
| **Muse Glimmer 1.5** | **meta-models/Muse-Glimmer-1.5-30B** (29.6B Dense + Vision) | **Best pick: bf16 ~59 GB, half the HBM; room for 1M-token KV. This kernel's default.** |
| Qwen4 | Qwen/Qwen4-35B-A3B (57B total: 35B MoE + 20B N-gram + 2B MTP) | bf16 ≈ 114 GB — too tight. Use **INT8 (~57 GB)** or confirm vLLM-TPU `qwen4_moe` N-gram sharding first. |
| Gemma 4 / 3 | Gemma 4 31B, Gemma 4 26B-A4B (MoE), Gemma 3 27B | bf16 full load (~54–62 GB) |
| Qwen 3 / 3.5 / 3.8 | Qwen3-30B-A3B, Qwen3-32B, Qwen3.8-27B | bf16 full load; Qwen3.8-27B ~130 tok/s reported (kaggle-tpu-lab) |
| Not suitable | NemoChonk-Nano-95B-A7B (MXFP4 + CUDA/Triton sparse-MQA fork), GLM-5.4 (754B) | CUDA-kernel-bound / 8-bit still > 750 GB |
| Llama 3.1 / 3.3 | 8B (TP=2), 70B (int8/fp8 W8A8 only) | 70B bf16 is 140 GB — exceeds 128 GB |
| Experimental MoE | GLM-5.3-Flash (320B), DeepSeek-R1, Kimi-K2.6, gpt-oss-120b | Needs 3–4-bit + int8 mixed quantization, custom JAX kernels |

Rule of thumb: bf16 ≤ ~32B, int8/fp8 ≤ ~70B is the stable zone.
First run: XLA compile takes 10–20 min (package install + compile);
cache it with `JAX_COMPILATION_CACHE_DIR`.

## Persona identity verification (TPU only)

TPU access requires one-time identity verification through the **Persona**
platform (Kaggle staff announcement, Jan 2026). It is separate from phone
verification (which GPUs need) and from the login.

1. Open <https://www.kaggle.com/settings?show-verification-modal=1> in a
   logged-in browser.
2. Follow Persona: it may ask for an **ID document** and/or a **live face
   check** (selfie). Do this yourself — the status is private, visible
   only in your account settings.
3. If you already verified for a prize competition, no action is needed.

If TPU stays QUEUED / greyed out, verify first, then re-select
Settings → Accelerator → TPU v5e-8. Login alone is not enough.

## Run this repo's TPU kernel

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe kernels push -p kernels\kaggle-tpu-v5e8 --accelerator TpuV5E8
.\.venv\Scripts\kaggle.exe kernels status your-kaggle-username/kaggle-tpu-v5e8
.\.venv\Scripts\kaggle.exe kernels logs your-kaggle-username/kaggle-tpu-v5e8
```

`kernels/kaggle-tpu-v5e8/serve_tpu.py` probes `jax.devices()`, installs
`tpu-inference`, serves `meta-models/Muse-Glimmer-1.5-30B` (bf16,
override with `TPU_MODEL`, e.g. an INT8 Qwen4 build) on port 8080 behind
a Cloudflare quick tunnel, and prints `PUBLIC_URL` / `API_KEY`.
**Untested on a live TPU session** — the first run is a probe + install
check. Stop with `kaggle kernels delete`.

## When to pick TPU vs T4 ×2

- **TPU v5e-8**: 30B+ models in bf16/int8, long context, fast batch
  inference — if you accept JAX/vLLM-TPU setup.
- **T4 ×2**: GGUF/quantized models, llama.cpp / Strata, copy-paste
  GitHub code. Much friendlier ecosystem; smaller memory.
- Debug on CPU/T4 first; spend TPU queue + quota only on the real run.
