# Colab (free GPU) — Strata 256K

**English** | [한국어](COLAB.ko.md)

Google Colab's free T4 through the official `google-colab-cli`, with
Strata serving **Inkling-2-Mini `SQ-10` at 256K context**.

## Verified (2026-12-27)

| | |
|---|---|
| Model | `inkling-2-mini` / `SQ-10` (10.47 GB, 100% VRAM, FP8 KV + 4.29 GiB host KV offload) |
| Speed | 20.37–20.58 tok/s at 256K, TTFT ~1 s |
| Long context | 43,265-token prompt, TTFT 113.49 s, passphrase recalled |
| GPU | 12,999 MiB / 15,360 MiB |

Qwen4-35B-A3B is too tight for Colab's 12 GiB RAM, so Colab uses Inkling.

## Install

1. Install `google-colab-cli` in a venv (`pip install google-colab-cli`).
   Windows is officially unsupported, but works via venv.
2. `colab login` — remote OAuth (copy-paste code). Token goes to the OS keyring.
3. `colab new -s strata-t4 --gpu T4`.
4. Upload and run `colab/serve_strata_colab.py` (port **8081** — 8080 is
   bound by `node`), poll for `PUBLIC_URL` / `API_KEY`, then update
   OpenCode with `colab/update_opencode_colab.py`.
5. Or use the GUI: `tools/api_buttons.py` → 4 · Colab → **연결 신청**.

## Honest ToS caveats

Colab free tier: no bypassing the notebook UI for web-UI interaction,
no SSH/remote desktop, no web-service offerings unrelated to interactive
compute. Runtimes may be terminated without warning — use for short
interactive runs, not 24/7. For sustained use, Kaggle is the stable
option.

Remote Python scripts must be UTF-8 **without BOM** (PowerShell 5.1
`Set-Content -Encoding UTF8` writes a BOM → `SyntaxError`).
