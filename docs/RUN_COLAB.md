# Run — Colab (free GPU, Strata 256K)

**English** | [한국어](RUN_COLAB.ko.md)

Colab free T4, **Inkling-2-Mini `SQ-10` at 256K context** (verified
20.37–20.58 tok/s, TTFT ~1 s). Qwen4 is too tight for Colab's 12 GiB RAM.

## Verified (2026-12-27)

| | |
|---|---|
| Model | `inkling-2-mini` / `SQ-10` (10.47 GB, 100% VRAM, FP8 KV + 4.29 GiB host KV offload) |
| Speed | 20.37–20.58 tok/s at 256K, TTFT ~1 s |
| Long context | 43,265-token prompt, TTFT 113.49 s, passphrase recalled |
| GPU | 12,999 MiB / 15,360 MiB |

## 1. Install the CLI (once)

```powershell
python -m venv .venv-colab
.\.venv-colab\Scripts\python.exe -m pip install --upgrade pip google-colab-cli
.\.venv-colab\Scripts\colab.exe login
```

`login` is remote OAuth (copy-paste code). Windows is officially
unsupported but works via venv; the token goes to the OS keyring.

## 2. Start a T4 session

```powershell
.\.venv-colab\Scripts\colab.exe new -s strata-t4 --gpu T4
.\.venv-colab\Scripts\colab.exe sessions
```

## 3. Upload and launch the runner

```powershell
.\.venv-colab\Scripts\colab.exe upload -s strata-t4 colab\serve_strata_colab.py /content/serve_strata_colab.py
.\.venv-colab\Scripts\colab.exe exec -s strata-t4 -f colab\colab_launch_server.py
```

Port is **8081** (8080 is bound by `node` on the Colab VM).

## 4. Poll for the endpoint and connect OpenCode

```powershell
.\.venv-colab\Scripts\colab.exe exec -s strata-t4 -f colab\colab_poll.py
```

Read `PUBLIC_URL` / `API_KEY`, then:

```powershell
.\.venv\Scripts\python.exe colab\update_opencode_colab.py <PUBLIC_URL> <API_KEY> inkling-2-mini-sq-10
```

Or GUI: `tools/api_buttons.py` → 9 · Colab → **연결 신청** (does steps 2–4).

## ToS (honest)

Free tier: no bypassing the notebook UI for web-UI interaction, no SSH /
remote desktop, no web-service offerings unrelated to interactive compute.
Runtimes may be terminated without warning — short interactive runs only.
Remote Python scripts must be UTF-8 **without BOM**.
