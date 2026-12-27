# Kaggle free GPU — measured machine specs

**English** | [한국어](KAGGLE_SPECS.ko.md)

Specs taken from actual kernel runs (2026-12-26) and the 256K memory
planner. "Measured" = printed by the Strata installer / kernel log;
"Planner / documented" = used by the Strata planner or Kaggle's public
limits, not directly probed in the logs.

## Measured (kernel log, `kernels/kaggle-strata-qwen4`)

| Item | Value |
|---|---|
| OS / arch | Linux x86_64 (`linux-x86_64`) |
| GPUs | **2 × NVIDIA Tesla T4** — installer prints: `This computer: Linux x86_64 (linux-x86_64), graphics: 2 x NVIDIA Tesla T4` |
| GPU selection | GPU 1 is main (`--gpu 0`), GPU 2 is off (`--gpu 1`). Kernels use **one** T4. |
| Strata Terminal | 0.1.94 (92 MB, checksum + signature verified) |
| Strata engine | Qwen4 engine 0.1.94, package `linux-x86_64-cuda-cuda13` (638 MB) |
| Model download | Qwen4-35B-A3B `GSQ-RCO-IQ2_S`, **36.0 GB** (`Getting the model files: 0.0 of 36.0 GB`) |
| cloudflared | Linux amd64, 38.8 MB |

## Planner / documented (not directly probed)

| Item | Value | Source |
|---|---|---|
| VRAM per T4 | **15 GiB (15,360 MiB)** | Kaggle free T4 class; planner input `kv_spill_plan(15, 29, 262144, kv="int8")` |
| Host RAM | **~29 GB** | Planner input (`29`); see [SETUP_256K.md](SETUP_256K.md) — Colab's 12 GiB is the contrast |
| 256K KV plan | 2.949 GiB total (int8): 32,768-token window in VRAM (0.693 GiB) + **2.578 GiB spilled to host RAM** | `kv_spill_plan` / `hot_expert_floor` |
| Quota | **30 GPU h/week**, QUEUED time not charged, max 2 concurrent GPU sessions | Kaggle free tier (`kaggle quota`: 30.00 h remaining on 2026-12-27) |
| Max kernel runtime | 12 h | Kaggle kernel limit |

## Measured performance

| Context | Result |
|---|---|
| 32K (2026-12-26) | 840 tokens / 12.36 s ≈ **68 tok/s**, TTFT 0.5–1.3 s |
| 256K | Not measured — kernel stayed QUEUED > 75 min (free T4 queue), then deleted by the user |

## What is not known

- Exact host RAM figure from `free -h` on a Kaggle worker (the kernel
  logs found do not include it; `~29 GB` is the planner/documented value).
- CPU cores / disk size on the Kaggle worker (not probed in the logs).
- Driver version on Kaggle (`580.82.07` in the docs is the **Colab**
  probe output, not Kaggle).

To probe directly, run in a kernel:

```bash
nvidia-smi
free -h
df -h
nproc
python3 --version
```
