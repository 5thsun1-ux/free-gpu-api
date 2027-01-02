# Kaggle Free GPU + Strata + OpenCode

**English** | [한국어](README.ko.md) | [日本語](README.ja.md) | [繁體中文](README.zh-TW.md) | [简体中文](README.zh-CN.md)


A complete runbook for serving **Qwen4-35B-A3B** (MoE) on Kaggle's free T4 GPU with the
**Strata** engine, exposing it through Strata's built-in Cloudflare quick tunnel, and
connecting it to **OpenCode** as an OpenAI-compatible provider.
Verified result (2026-12-26): **~68 tok/s**, first token 0.5–1.3 s.


## 📋 What this repository contains

This repository stores setup methods grouped by series. Every API-series
guide opens with **data conditions (prompt training / retention)** and the
**OpenCode data conditions** for free models.

### Free API series

1. **Gemini (free API)** — [docs/RUN_GEMINI.md](docs/RUN_GEMINI.md)
2. **NVIDIA NIM (free developer)** — [docs/RUN_NVIDIA.md](docs/RUN_NVIDIA.md)
3. **Groq (free)** — [docs/RUN_GROQ.md](docs/RUN_GROQ.md)
4. **OpenRouter (free models)** — [docs/RUN_OPENROUTER.md](docs/RUN_OPENROUTER.md)
5. **Cloudflare Workers AI (free)** — [docs/RUN_CLOUDFLARE.md](docs/RUN_CLOUDFLARE.md)
6. **DeepSeek (web-chat API bypass)** — [5thsun1-ux/ds-free-api](https://github.com/5thsun1-ux/ds-free-api) · [docs/DEEPSEEK.md](docs/DEEPSEEK.md)
7. **EXAONE (free API)** — [docs/RUN_EXAONE.md](docs/RUN_EXAONE.md)

### Rental series (free rented GPU/TPU)

1. **Kaggle (free rented GPU)** — [README (this file)](#2-initial-setup-once) · [docs/INSTALL_AND_USE_256K.md](docs/INSTALL_AND_USE_256K.md)
2. **Kaggle TPU v5e-8 (free rented TPU)** — [docs/KAGGLE_TPU.md](docs/KAGGLE_TPU.md) · `kernels/kaggle-tpu-v5e8/`
3. **Colab (free rented GPU)** — [docs/RUN_COLAB.md](docs/RUN_COLAB.md)

### Model auto-setup series (local)

1. **Language model** — [local-ai/LOCAL_AI_AGENT_GUIDE.md](local-ai/LOCAL_AI_AGENT_GUIDE.md)
2. **Image model** — [universal-guides/image-studio.md](universal-guides/image-studio.md)
3. **Video model** — [universal-guides/video-studio.md](universal-guides/video-studio.md)
4. **Voice model** — [universal-guides/tts.md](universal-guides/tts.md)
5. **Music model** — [universal-guides/ace-music.md](universal-guides/ace-music.md)

### Auto-run launcher series

1. **One-click launcher** — [docs/LAUNCHER.md](docs/LAUNCHER.md) · `tools/api_buttons.py` (button GUI) · `tools/launch_all.py` (all in priority order)
2. **Orchestration launcher (Pool Gateway + GUI)** — [docs/POOL_GATEWAY.md](docs/POOL_GATEWAY.md) · [docs/MULTI_AGENT_PLAN.ko.md](docs/MULTI_AGENT_PLAN.ko.md) · `tools/pool_gateway.py` · `tools/pool_dashboard.py` (Desktop GUI) · `tools/pool_config.json` · `examples/test_google_set.mjs`

### 🤖 Give this repository to an agent

When an agent (e.g. OpenCode) is given this repository, it should **first ask
which item(s) to set up, or all of them**, then set up only what was chosen:

> "이 저장소에는 무료 API 계열(제미니, 엔비디아 NIM, Groq, OpenRouter,
> Cloudflare, 딥시크 웹 우회, 엑사원), 임대 계열(Kaggle, Kaggle TPU v5e-8,
> Colab), 모델 자동 세팅 계열(언어/이미지/동영상/음성/음악), 자동실행 런처
> 계열(원클릭 런처, 오케스트레이션 런처)이 저장되어 있습니다. 무엇을 설정할까요?
> 번호를 고르거나 '전체'를 선택하세요."

Rules for the agent: set up **one at a time**; automate what is automatable;
for the rest, follow the linked guide and report what needs the user (API
key, OAuth, account). DeepSeek web-chat bypass must use a **dedicated
account only** (blocking risk). Do not commit keys or tokens. For free APIs
(Gemini etc.), call each model only within its own RPM / TPM / RPD spec, and on
429 wait the stated retry delay before switching models.

> **256K context (Kaggle + Colab):** the kernels now default to `--context 256k` and Colab scripts are included. See [`docs/SETUP_256K.md`](docs/SETUP_256K.md) for the complete 256K runbook (Qwen4 on Kaggle, Inkling-2-Mini on Colab, memory plan, benchmarks, ToS caveats). The Kaggle steps below remain valid; they now run at 256K.
>
> **Start from scratch:** [`docs/INSTALL_AND_USE_256K.md`](docs/INSTALL_AND_USE_256K.md) covers initial installation, model selection for Google's free T4, OpenCode, and API usage.
>
> **Button launcher (1–6):** [`docs/LAUNCHER.md`](docs/LAUNCHER.md) — `tools/api_buttons.py` connects Gemini / EXAONE / Kaggle / Colab / DeepSeek / Local AI from buttons, one at a time, with a desktop icon.
>
> **Universal (PC-independent) local-AI guides:** [`universal-guides/`](universal-guides/README.md) — image (ComfyUI), video (Wan2.1-T2V-1.3B), TTS (Qwen3-TTS), and ACE Music, written with path variables (`$AI`, `$Comfy`, `$Out`) instead of one PC's layout.

## 0. At a Glance

```
[Your PC]                        [Kaggle free GPU worker]              [Internet]
Python venv + kaggle CLI  push    serve_strata.py (1x T4, 12 h session)
~/.kaggle/kaggle.json  ─────────▶  ├ installs Strata Terminal (no sudo)
OpenCode                           ├ downloads/loads Qwen4 GGUF (~36 GB)
~/.config/opencode/opencode.json   ├ strata launch --access cloudflare ──▶ https://<random>.trycloudflare.com
  (kaggle-qwen4 provider)  ◀───────┤  + --new-key (API key required)
                                    └ /v1/models, /v1/chat/completions (Bearer auth)
```

- GPU: **one** of Kaggle's free `NvidiaTeslaT4` cards (`--gpu 0 --parallel 1`, 16 GB VRAM).
- Engine: Strata Terminal v0.2.42 / engine 0.1.94 (MIT). The kernel handles install and launch.
- Model: `qwen4-35b-a3b` family, `GSQ-RCO-IQ2_S` (2.75 bpw, min 14 GiB VRAM, **256K context**).
- Tunnel: Strata's built-in `--access cloudflare` (cloudflared quick tunnel) + API key.
- Weekly quota: 30 GPU hours/week. **Time spent QUEUED is not charged.**
- Biggest variable: the **Kaggle T4 worker queue**. Startup can take 30–60+ minutes.

## 1. Requirements

| Item | Notes |
|---|---|
| Kaggle account | Free account, enabled for GPU use |
| Kaggle API token | Kaggle → Settings → API → **Create New Token** → download `kaggle.json` |
| PC | Windows PowerShell (Linux/macOS: adjust paths only) |
| Python | 3.10+ (inside a venv) |
| Disk (PC) | A few dozen MB (the kernel downloads the model) |

> The engine + model (~36 GB) are downloaded to the Kaggle container's disk.

## 2. Initial Setup (once)

```powershell
git clone <repo-url> kaggle-strata-opencode
cd kaggle-strata-opencode
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle
```

Install Kaggle credentials:

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.kaggle" | Out-Null
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 5
.\.venv\Scripts\kaggle.exe quota
```

- `~/.kaggle/kaggle.json` is a password-equivalent secret. Never commit or share it.
- On Windows PowerShell, set `$env:PYTHONIOENCODING='utf-8'` first to avoid cp949 encoding crashes.
- The `id`/`title` in `kernel-metadata.json` and `your-kaggle-username` in the commands refer to this repo's author's Kaggle account.
  If you use another account, change `id`/`title` in every `kernels/*/kernel-metadata.json` to `yourname/<slug>`.

## 3. Launch the Server Kernel (Qwen4)

### 3.1 Check concurrent sessions

Free Kaggle accounts can run up to **2 concurrent GPU sessions**. Run benchmarks **one at a time**.

```powershell
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 10
```

> If two are already active, pushing fails with `Maximum batch GPU session count of 2 reached`.
> Delete unused kernels with `kaggle kernels delete <owner/slug> -y`.

### 3.2 Push

```powershell
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4
.\.venv\Scripts\kaggle.exe kernels status your-kaggle-username/kaggle-strata-qwen4
```

### 3.3 Wait for RUNNING and watch logs

`kaggle kernels logs -f` **never exits while the server is alive** (it prints a heartbeat every 60 s).
While QUEUED, the log stream API returns 400. `tools/watch_kernel.ps1` handles both.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60
```

- It exits when `BENCH ...` or `Traceback`/`RuntimeError` appears in the log. You can run it in the background.
- Status history: `out\qwen4\status.txt`; raw log: `out\qwen4\follow.txt`.
- **QUEUED can last 30–60+ minutes.** Waiting does not consume GPU quota, and re-pushing does not jump the queue.
- Check status anytime with `kaggle kernels status <owner/slug>`: `QUEUED → RUNNING → COMPLETE/ERROR`.

### 3.4 Values to read from the log

Once RUNNING, the kernel installs cloudflared and Strata Terminal, downloads the engine + model,
starts the server and tunnel, and prints (first model load takes ~60 s):

```
PUBLIC_URL=https://<random-words>.trycloudflare.com
OPENAI_BASE_URL=https://<random-words>.trycloudflare.com/v1
API_KEY=sk-strata-...
MODELS: {'object': 'list', 'data': [{'id': 'qwen4-35b-a3b-gsq-rco-iq2_s', ...}]}
BENCH chunks=... seconds=... TOK_S=...
heartbeat: serving
```

```powershell
Select-String -Path out\qwen4\follow.txt -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH'
```

- **`PUBLIC_URL` and `API_KEY` rotate every time the kernel restarts.** Repeat steps 3.5 and 5 each time.

### 3.5 Verify the tunnel/API and measure speed

```powershell
curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  <PUBLIC_URL>/v1/models -H "Authorization: Bearer <API_KEY>"

$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
# Optional args: "<prompt>" <max_tokens>
```

## 4. Connect OpenCode

### 4.1 Automatic setup (recommended)

```powershell
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <PUBLIC_URL> <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
```

What it does:
1. Backs up `~/.config/opencode/opencode.json` with a timestamp
2. Updates `baseURL` / `apiKey` / model ID of `providers["kaggle-qwen4"]`
3. Sets the top-level default model to `kaggle-qwen4/qwen4-35b-a3b`
4. Calls `/v1/models` on the new `baseURL` to verify HTTP 200 and that the model ID exists

### 4.2 Manual setup

Add to `providers` in `~/.config/opencode/opencode.json`:

```json
"kaggle-qwen4": {
  "name": "Kaggle GPU Qwen4 35B-A3B MoE (free T4, Strata + trycloudflare)",
  "package": "@opencode/ai/providers/openai-compatible",
  "settings": {
    "baseURL": "<PUBLIC_URL>/v1",
    "apiKey": "<API_KEY>"
  },
  "compatibility": {
    "reasoningField": "reasoning_content"
  },
  "models": {
    "qwen4-35b-a3b": {
      "modelID": "qwen4-35b-a3b-gsq-rco-iq2_s",
      "name": "Qwen4 35B-A3B MoE (Kaggle T4, Strata IQ2_S, 256K)",
      "capabilities": {
        "tools": true,
        "input": ["text"],
        "output": ["text"],
        "reasoning": { "supported": true, "effort": ["low", "medium", "high"] }
      },
      "limit": { "context": 262144, "input": 262144, "output": 8192 }
    }
  }
}
```

See [`examples/opencode-provider.example.json`](examples/opencode-provider.example.json) for a full example.
Also set top-level `"model": "kaggle-qwen4/qwen4-35b-a3b"`.
Validate JSON:

```powershell
.\.venv\Scripts\python.exe -c "import json,os; json.load(open(os.path.expanduser('~/.config/opencode/opencode.json'),encoding='utf-8')); print('ok')"
```

### 4.3 End-to-end test

```powershell
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s "Reply with exactly: OPENCODE_KAGGLE_OK" 200
```

Then pick `kaggle-qwen4/qwen4-35b-a3b` in OpenCode and chat.

## 5. Behaviour and Measured Performance (2026-12-26)

| Model | Strata family / model | Result |
|---|---|---|
| Muse Glimmer 1.5 30B (llama.cpp IQ2_XS, reference) | — | 1–2 tok/s (abandoned) |
| **Qwen4-35B-A3B** | `qwen4-35b-a3b` / `GSQ-RCO-IQ2_S` | **840 tokens / 12.36 s ≈ 68 tok/s**, TTFT 0.5–1.3 s |
| Muse Glimmer 1.5 30B (Strata) | `glimmer` / `GSQ-RCO-IQ2_XS` | GPU queue never started (44 min), not measured |
| Qwen3.8-Flash-Next | `qwen` / `Q2_0` | Kernel included, benchmark pending |
| Inkling-2-Mini | `inkling-2-mini` / `SQ-10` | Kernel included, benchmark pending |

- **Qwen4 runs in thinking mode by default** and can spend hundreds of reasoning tokens on short prompts.
  - Disable: `"chat_template_kwargs": {"enable_thinking": false}` in the request body (verified: 4-token reply)
  - Reduce: `"reasoning_effort": "low"` (supported by Strata). Example: [`examples/chat-thinking-off.example.json`](examples/chat-thinking-off.example.json)
  - To disable by default in OpenCode, add `"body": {"chat_template_kwargs": {"enable_thinking": false}}` to the provider (currently left enabled)
- Server context: `262144` tokens. OpenCode provider limit: context 262144, output 8192.
- Cloudflare quick tunnel returns 524 after ~100 s without data. OpenCode streams, so it is fine,
  but always test with `"stream": true`.

## 6. Session Operations

- Max kernel runtime: **12 hours**. When it ends, the tunnel and key die with it.
- GPU quota: 30 hours/week (check `refreshAt` in `kaggle quota`). QUEUED time is not charged.
- Max **2 concurrent GPU sessions** on free accounts. Benchmark one at a time.

### Restart (rotating tunnel URL / key)

```powershell
# 1) Stop the old kernel (there is no stop command; delete ends the session; tunnel returns HTTP 530)
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y
# 2) Push again
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4
# 3) Watch
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60
# 4) Update OpenCode with the new PUBLIC_URL / API_KEY
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <NEW_PUBLIC_URL> <NEW_API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
```

> If Kaggle refuses to reuse a deleted slug, rename `id`/`title` in `kernel-metadata.json`.

## 7. Switching Models

Use the other folders in `kernels/`. **One at a time**: delete the previous kernel, then push the next.

| Model | Folder | family / model | Size / requirements | Notes |
|---|---|---|---|---|
| Qwen4-35B-A3B | `kaggle-strata-qwen4` | `qwen4-35b-a3b` / `GSQ-RCO-IQ2_S` | ~36 GB, min 14 GiB VRAM | **verified, 68 tok/s** |
| Qwen3.8-Flash-Next | `kaggle-strata-qwen38` | `qwen` / `Q2_0` | 66.4 GB download, 34 GB arena, 48 GB RAM recommended | If Kaggle disk/RAM is too small, try `coder`/`IQ1_M` (58.4 GB) or `gyro`/`Gyro-S` (58.5 GB) |
| Inkling-2-Mini | `kaggle-strata-inkling` | `inkling-2-mini` / `SQ-10` | 10.47 GB `.strata` | 100%-VRAM build for 12 GiB cards, with DFlash2. `SQ-15` (14.35 GB) is borderline on T4 |
| Muse Glimmer 1.5 30B | `kaggle-strata-glimmer` | `glimmer` / `GSQ-RCO-IQ2_XS` | ~10 GiB | dense 30B |

To add a new model kernel, copy a folder and change three things:
1. `STRATA_FAMILY` default in `serve_strata.py`
2. `STRATA_MODEL` default in `serve_strata.py`
3. `id` and `title` in `kernel-metadata.json`

Qwen4 alternatives: `GSQ-RCO-Q3_K_XXS` (15 GiB), `GSQ-RCO-Q2_K_XL` (15 GiB), `UD-IQ3_XXS` (16 GiB).
They are tight or slower on a 16 GB T4, so `GSQ-RCO-IQ2_S` is the default.

### What the kernel actually runs

```bash
~/.local/bin/strata launch \
  --family <FAMILY> --model <MODEL> \
  --gpu 0 --parallel 1 --vision off --context 256k \
  --access cloudflare --port 8080 \
  --new-key --yes --no-tui
```

- `--access cloudflare` locates cloudflared and starts a quick tunnel (path can be set with `STRATA_CLOUDFLARED`).
- `--new-key` is mandatory: without a key, the tunnel hostname hits Strata's DNS-rebinding protection
  (`403 forbidden ... DNS rebinding protection`). With a key, that check is off and every request needs
  `Authorization: Bearer <key>`.
- Show the key: `strata launch --show-key`.
- After `--no-tui` exits, the server keeps running in the background; the kernel script heartbeats every 60 s.

## 8. Troubleshooting

| Symptom | Cause / Fix |
|---|---|
| Stays `QUEUED` | Waiting for a free Kaggle T4 worker. Can take 30–60+ min; quota is not charged; re-pushing does not jump the queue |
| `logs -f` never ends | Normal while the server is alive (60 s heartbeat). Exit on the `BENCH` pattern like `watch_kernel.ps1` |
| Empty log / `400 Bad Request ... /logs/stream` while QUEUED | The log stream API returns 400 until RUNNING. Follow logs only after RUNNING |
| `403 forbidden ... DNS rebinding protection` | Launched with `--no-api-key`. Use `--new-key` and send the Bearer key |
| `401 Unauthorized` on local `/v1/models` after key creation | Once a key is set, local polling/benchmarks also need `Authorization: Bearer <key>` (current `serve_strata.py` includes it) |
| `Maximum batch GPU session count of 2 reached` | More than 2 concurrent GPU sessions. Delete unused kernels with `kaggle kernels delete <owner/slug> -y` |
| `'cp949' codec can't encode character ...` | PowerShell encoding. Set `$env:PYTHONIOENCODING='utf-8'` and rerun |
| Tunnel returns `HTTP 530` | Kernel stopped or 12 h session expired. Use the restart procedure |
| Non-streaming request returns 524 / times out | Cloudflare quick tunnel 100 s limit. Use `"stream": true` |
| `kaggle kernels status ... 404 Not Found` | Typo in slug or deleted kernel. Check `kaggle kernels list --mine` |
| Kernel status `ERROR` | For finished kernels run `kaggle kernels logs <owner/slug>` (without `-f`). Check download failures / disk space |
| Qwen3.8 `Q2_0` fails to download/load | Kaggle disk/RAM limit. Change `STRATA_MODEL`/`STRATA_FAMILY` in `serve_strata.py` to `IQ1_M`/`coder` or `Gyro-S`/`gyro` |
| OpenCode still calls the old URL | URL/key rotate on restart. Rerun `update_opencode_provider.py` and restart OpenCode |

## 9. Security Notes

- `~/.kaggle/kaggle.json`, `~/.config/opencode/opencode.json` (contains the API key), and `API_KEY` in kernel logs are secrets. Never commit or share them.
- The Strata API key lives only as long as the tunnel. Stopping the kernel discards it; restarting issues a new one.
- The tunnel URL is public, but `/v1/*` is closed without the Bearer key. If the key leaks, delete/restart the kernel to rotate it.
- Keep `is_private: true` in `kernel-metadata.json`.
- This repository contains no secrets. Logs, backups, `kaggle.json`, and `.venv` are ignored by `.gitignore`.

## 10. Copy-Paste Checklist

```powershell
cd <repo-folder>
$env:PYTHONIOENCODING='utf-8'

# (once)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 5

# Push the server kernel
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4

# Watch for RUNNING + BENCH (separate terminal recommended)
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60

# Read the values from the log
Select-String -Path out\qwen4\follow.txt -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH'

# Connect OpenCode + verify
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <PUBLIC_URL> <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s

# Measure
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s

# Stop
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y
```

## 11. Repository Layout

```
kaggle-strata-opencode/
├─ README.md / README.ko.md / README.ja.md / README.zh-TW.md / README.zh-CN.md
├─ kernels/
│  ├─ kaggle-strata-qwen4/     Qwen4-35B-A3B (qwen4-35b-a3b / GSQ-RCO-IQ2_S) — default
│  ├─ kaggle-strata-qwen38/    Qwen3.8-Flash-Next (qwen / Q2_0)
│  ├─ kaggle-strata-inkling/   Inkling-2-Mini (inkling-2-mini / SQ-10)
│  └─ kaggle-strata-glimmer/   Muse Glimmer 1.5 (glimmer / GSQ-RCO-IQ2_XS)
├─ docs/
│  ├─ INSTALL_AND_USE_256K.md    install-from-scratch + OpenCode/API guide (English)
│  ├─ INSTALL_AND_USE_256K.ko.md Korean install-from-scratch guide
│  ├─ SETUP_256K.md              Kaggle + Colab 256K setup guide (English)
│  └─ SETUP_256K.ko.md           Korean guide
├─ colab/
│  ├─ serve_strata_colab.py / colab_launch_server.py / colab_stop_server.py
│  ├─ colab_poll.py / colab_probe.py / colab_auth_helper.py
│  └─ update_opencode_colab.py
├─ tools/
│  ├─ watch_kernel.ps1             QUEUED→RUNNING watcher + log tail
│  ├─ measure_stream.py            streaming tok/s, TTFT, usage meter
│  ├─ long_context_probe.py        >32K-token prompt + passphrase recall test
│  └─ update_opencode_provider.py  update/backup/verify OpenCode provider
├─ examples/
│  ├─ opencode-provider.example.json
│  ├─ opencode-provider-colab.example.json
│  └─ chat-thinking-off.example.json
├─ local-ai/
│  └─ LOCAL_AI_AGENT_GUIDE.* (5 languages: EN/KO/JA/zh-TW/zh-CN)
│     hardware-first local AI agent instructions (Basalt / Strata / autonomous)
├─ .gitignore
└─ LICENSE
```

## 12. Credits / License

- Strata Terminal/engine: MIT — <https://github.com/Niko1221/Strata> (this repo only installs and runs Strata; it bundles no Strata code).
- Model weights (Qwen4-35B-A3B, Glimmer, Qwen3.8-Flash-Next, Inkling-2-Mini) follow their respective model/distribution licenses.
- Scripts and docs in this repo: MIT ([`LICENSE`](LICENSE)).
