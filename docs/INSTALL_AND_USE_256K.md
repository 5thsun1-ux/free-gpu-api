# Install & Use — Strata 256K on Kaggle + Google Colab (OpenCode + API)

**English** | [한국어](INSTALL_AND_USE_256K.ko.md)

A from-scratch guide: install everything once, then serve a **256K-context** model on
Google's free GPUs with the **Strata** engine, and use it from **OpenCode** or any
**OpenAI-compatible API** client. Two verified setups:

| Path | Free hardware (2026-12-26) | Model | Context | Measured |
|---|---|---|---|---|
| **Kaggle** | 2× Tesla T4 15 GiB VRAM, ~29 GB RAM (use **1** T4) | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | **256K** | 32K baseline **~68 tok/s**; 256K kernel queued > 75 min (free T4 queue), benchmark pending |
| **Colab** | Tesla T4 15 GiB VRAM, **12 GiB RAM** | Inkling-2-Mini `SQ-10` | **256K** | **20.37–20.58 tok/s**, TTFT ~1 s, 43,265-token recall OK |

> Deeper troubleshooting and memory-plan numbers: [`SETUP_256K.md`](SETUP_256K.md) /
> [`SETUP_256K.ko.md`](SETUP_256K.ko.md). Kaggle base runbook: [`../README.md`](../README.md).
>
> **One at a time:** run a single GPU session / benchmark at a time. Stop Colab before
> starting a Kaggle kernel, and vice versa.

---

## 0. What you will get

```
[Your PC]                          [Free GPU worker]                 [Internet]
Python venv + kaggle CLI  push      Kaggle kernel / Colab runtime    Cloudflare quick tunnel
~/.kaggle/kaggle.json ───────────▶  ├ Strata Terminal (no sudo)  ──▶ https://<random>.trycloudflare.com
google-colab-cli OAuth          ──▶  ├ Strata launch --context 256k
OpenCode (~/.config/opencode)   ◀───┤  └ /v1/models, /v1/chat/completions (Bearer key)
  kaggle-qwen4 / colab-inkling
```

- Every request needs `Authorization: Bearer <API_KEY>` (Strata's `--new-key`).
- The tunnel URL **and** key rotate on every restart — re-read them from the log each time.
- Always test with `"stream": true` (Cloudflare quick tunnel drops idle non-streaming requests after ~100 s).

---

## 1. Why these models for Google's free hardware

Google's free tier currently offers the **Tesla T4** (15 GiB VRAM). The two platforms
differ mainly in host RAM, which decides the model:

| | Colab free | Kaggle free |
|---|---|---|
| VRAM | T4 15 GiB | 2× T4 15 GiB (kernel uses **1**) |
| RAM | **12 GiB** | **~29 GB** |
| Disk | ~113 GB | large |

Strata's own planners (Terminal 0.1.95, `strata_control/inkling_fit.py`, `qwen4_fit.py`):

- **Inkling-2-Mini `SQ-10`** (10.47 GB `.strata`, experts 100% in VRAM) fits Colab:
  at 256K the global KV pool is **4.295 GB (FP8)**, offloaded to host RAM
  (`--kv-offload auto`, 4.29 GiB pinned); planner verdict `fits: True, refuse: False`.
  Observed: GPU 12,999 MiB / 15,360 MiB, host RAM available 10,076 MiB.
- **Qwen4-35B-A3B `GSQ-RCO-IQ2_S`** (~36 GB download, hybrid VRAM + RAM, min 14 GiB VRAM)
  fits Kaggle: at 256K the KV/state is **2.949 GiB** (int8); the engine keeps a
  32,768-token window in VRAM (0.693 GiB) and spills **2.578 GiB** to host RAM
  (`kv_spill_plan` → `hot_expert_floor`). On Colab's 12 GiB RAM this is too tight.
- **Qwen3.8-Flash-Next `Q2_0`** recommends 48 GB RAM / 34 GB arena → **excluded** from
  the free tier (kernel is included for completeness; fallbacks `coder/IQ1_M`, `gyro/Gyro-S`).

Launch line (both platforms, only family/model/port differ):

```bash
~/.local/bin/strata launch \
  --family <FAMILY> --model <MODEL> \
  --gpu 0 --parallel 1 --vision off --context 256k \
  --access cloudflare --port <8080|8081> \
  --new-key --yes --no-tui
```

- `--context 256k` = 262,144 tokens (both families list 256K in their context menu).
- Colab VMs already bind **port 8080** with a `node` process → use **8081** there.
- `--new-key` is mandatory: without a key, the tunnel hostname fails Strata's
  DNS-rebinding check (`403 forbidden … DNS rebinding protection`).

---

## 2. Prerequisites

| Item | Notes |
|---|---|
| Kaggle account | Free, GPU enabled (phone verification) |
| Google account | Free, Colab Terms of Service accepted in the browser on first OAuth |
| PC | Windows 11 + PowerShell (tested), or Linux/macOS (adjust paths only) |
| Python | 3.10+ (tested 3.14 on Windows) |
| Local disk | A few hundred MB (venvs); models download to the remote worker only |

## 3. Initial installation (once)

```powershell
git clone <repo-url> kaggle-strata-opencode
cd kaggle-strata-opencode

# Two environments: Kaggle/tools vs Colab CLI
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle

python -m venv .venv-colab
.\.venv-colab\Scripts\python.exe -m pip install --upgrade pip google-colab-cli
.\.venv-colab\Scripts\colab.exe version          # Version: 0.8.1
```

### 3.1 Kaggle credentials

Kaggle → **Settings → API → Create New Token** → download `kaggle.json`.

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.kaggle" | Out-Null
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"

$env:PYTHONIOENCODING = 'utf-8'   # avoid cp949 encoding crashes on Windows
.\.venv\Scripts\kaggle.exe whoami
.\.venv\Scripts\kaggle.exe quota   # free tier: 30.00 h/week GPU
```

`~/.kaggle/kaggle.json` is a password-equivalent secret — never commit or share it.

### 3.2 Colab CLI first OAuth (one-time browser approval)

The default `oauth2` flow is a **remote copy-paste** flow (URL printed, code pasted at
`Enter the authorization code:`; token cached in the OS keyring).

```powershell
# Simplest: interactive terminal
.\.venv-colab\Scripts\colab.exe sessions
# Open the printed https://accounts.google.com/... URL, sign in, approve
# (Advanced -> Go to ... if "unverified app"), paste the code back.
```

Or with the helper (scripting/agent-friendly):

```powershell
# Terminal 1: drives the CLI, writes the URL to colab-auth\url.txt (waits up to 15 min)
.\.venv-colab\Scripts\python.exe .\colab\colab_auth_helper.py colab-auth .\.venv-colab\Scripts\colab.exe sessions

# Terminal 2: while it waits
Get-Content .\colab-auth\url.txt
Set-Content -Path .\colab-auth\code.txt -Value '<authorization-code>' -Encoding ascii

.\.venv-colab\Scripts\colab.exe whoami   # email + scopes + expiry
.\.venv-colab\Scripts\colab.exe usage    # free account: Current balance: 0.00 compute units
```

- Token lives in the OS keyring (Windows: Credential Manager). No token file in the repo.
- `colab-auth/` and `.venv-colab/` are in `.gitignore`.
- Officially Linux/macOS only; Windows 11 + Python 3.14 venv worked in testing.

---

## 4. Kaggle — Qwen4-35B-A3B at 256K

### 4.1 Push and watch

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 10
# One at a time: delete a previous GPU kernel first (delete = stop; there is no stop command)
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y   # if it exists

# kernels/kaggle-strata-qwen4/serve_strata.py defaults to CONTEXT="256k"
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4

# Second terminal / background: QUEUED -> RUNNING watcher + log tail
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4-256k -MaxMinutes 240
```

- `QUEUED` waiting does not consume quota, but the free T4 worker queue can exceed
  75 minutes (observed 2026-12-26). Re-pushing does not jump the queue.
- The watcher exits on `BENCH ...` or errors and writes `out\qwen4-256k\follow.txt`.

### 4.2 Read the endpoint and verify 256K

```powershell
Select-String -Path out\qwen4-256k\follow.txt -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH|heartbeat' | Select-Object -First 8

$url = '<PUBLIC_URL from log>'
$key = '<API_KEY from log>'

curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  "$url/v1/models" -H "Authorization: Bearer $key"
# Expect: "max_model_len": 262144, "context_length": 262144, "n_ctx": 262144
```

### 4.3 Benchmark

```powershell
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s `
  "Write a clear explanation of how GPU memory bandwidth affects LLM token generation speed. About 400 words." 700

# ~36K-token prompt: must exceed the old 32K limit and recall the passphrase
.\.venv\Scripts\python.exe tools\long_context_probe.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s 3600 64
```

`long_context_probe.py` passes (`OK=True`) only if `prompt_tokens > 32768` **and** the
passphrase is in the answer.

### 4.4 Connect OpenCode

```powershell
.\.venv\Scripts\python.exe tools\update_opencode_provider.py $url $key qwen4-35b-a3b-gsq-rco-iq2_s
# provider kaggle-qwen4, alias qwen4-35b-a3b -> modelID qwen4-35b-a3b-gsq-rco-iq2_s
# baseURL <url>/v1, apiKey, reasoningField reasoning_content, context limit 262144
# backs up ~/.config/opencode/opencode.json and verifies GET /v1/models
```

Manual alternative: [`examples/opencode-provider.example.json`](../examples/opencode-provider.example.json).

### 4.5 Restart / stop / logout

```powershell
# Restart (URL/key rotate): delete, push, watch, then re-run update_opencode_provider.py
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y

# Logout: disable the CLI credential (rename back to kaggle.json to log in again)
Move-Item "$env:USERPROFILE\.kaggle\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json.disabled" -Force
```

---

## 5. Google Colab — Inkling-2-Mini `SQ-10` at 256K

### 5.1 Start a free T4 runtime and probe it

```powershell
$colab = ".\.venv-colab\Scripts\colab.exe"
& $colab new -s strata-t4 --gpu T4      # -> Session READY (free tier, 0.00 compute units)
& $colab status -s strata-t4            # Hardware: T4 | Variant: GPU | Status: IDLE
& $colab exec -s strata-t4 -f .\colab\colab_probe.py
```

Expected probe: `Tesla T4, 15360 MiB`, `Mem: 12Gi`, disk `113G`, Python 3.13,
`strata: None`, `cloudflared: None`. If you get a CPU-only runtime, stop it and retry
later — free T4 availability is not guaranteed.

### 5.2 Launch Strata with 256K context

`colab/serve_strata_colab.py` downloads cloudflared, installs Strata Terminal, then runs
`strata launch … --context 256k --port 8081 --new-key …`, extracts `API_KEY` via
`strata launch --show-key`, waits for `/v1/models`, prints `MODELS:`/`BENCH`, and
heartbeats every 60 s. The launcher starts it **detached** (logs:
`/content/strata-colab.log`, `/content/strata-work/strata-launch.log`).

```powershell
# Runner must exist at /content/serve_strata_colab.py (launcher spawns it by path)
& $colab upload -s strata-t4 .\colab\serve_strata_colab.py /content/serve_strata_colab.py

# Start detached (returns immediately: "launched pid ... log /content/strata-colab.log")
& $colab exec -s strata-t4 -f .\colab\colab_launch_server.py

# Poll until PUBLIC_URL / API_KEY / MODELS / BENCH appear (cold start ~6–7 min, warm ~4 min)
& $colab exec -s strata-t4 -f .\colab\colab_poll.py
```

`colab status` showing `IDLE` between calls is normal — the detached server keeps running.

### 5.3 Verify, benchmark, long-context probe

```powershell
$url = '<PUBLIC_URL from poll>'
$key = '<API_KEY from poll>'

curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  "$url/v1/models" -H "Authorization: Bearer $key"
# Expect: id inkling-2-mini-sq-10, max_model_len / context_length / n_ctx = 262144

.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key inkling-2-mini-sq-10 `
  "Count from 1 to 20, one number per line." 200
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key inkling-2-mini-sq-10 `
  "Write a clear explanation of how GPU memory bandwidth affects LLM token generation speed. About 400 words." 700
.\.venv\Scripts\python.exe tools\long_context_probe.py "$url/v1" $key inkling-2-mini-sq-10 3600 64
```

Verified 256K results (2026-12-26): 20.58 tok/s (TTFT 0.96 s) and 20.37 tok/s
(TTFT 0.98 s); long-context probe: 43,265 prompt tokens, TTFT 113.49 s
(prefill ≈ 381 tok/s), passphrase recalled, `OK=True`.

### 5.4 Connect OpenCode

```powershell
.\.venv\Scripts\python.exe .\colab\update_opencode_colab.py $url $key inkling-2-mini-sq-10
# provider colab-inkling, alias inkling-2-mini -> modelID inkling-2-mini-sq-10
# baseURL <url>/v1, apiKey, reasoningField reasoning_content, context limit 262144
```

Manual alternative: [`examples/opencode-provider-colab.example.json`](../examples/opencode-provider-colab.example.json).

### 5.5 Restart / stop / logout

```powershell
# Restart in the same runtime (stops current Strata, relaunches 256K, poll for new URL/key)
& $colab exec -s strata-t4 -f .\colab\colab_stop_server.py
& $colab exec -s strata-t4 -f .\colab\colab_launch_server.py
& $colab exec -s strata-t4 -f .\colab\colab_poll.py

# Stop everything (releases the GPU), then sign out
& $colab exec -s strata-t4 -f .\colab\colab_stop_server.py
& $colab stop -s strata-t4
& $colab sessions
& $colab logout          # clears the local OAuth2 token
```

---

## 6. API usage (both platforms)

Base URL: `https://<random-words>.trycloudflare.com/v1` · Header: `Authorization: Bearer <API_KEY>`

### 6.1 List models

```powershell
curl.exe -s -m 30 <BASE_URL>/models -H "Authorization: Bearer <API_KEY>"
```

### 6.2 Chat completion (streaming, recommended)

```powershell
curl.exe -s -m 300 <BASE_URL>/chat/completions -H "Authorization: Bearer <API_KEY>" -H "Content-Type: application/json" -d '{
  "model": "qwen4-35b-a3b-gsq-rco-iq2_s",
  "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
  "max_tokens": 200,
  "temperature": 0.1,
  "stream": true,
  "stream_options": {"include_usage": true}
}'
```

Use the model id served by your platform (`inkling-2-mini-sq-10` on Colab). Responses
stream SSE `data: {...}` chunks; the final chunk carries `usage` when
`stream_options.include_usage` is set.

### 6.3 Thinking control

Both models think by default (`reasoning_content` chunks before `content`). To cut
reasoning tokens on short prompts:

```json
"chat_template_kwargs": {"enable_thinking": false}
```

or reduce effort:

```json
"reasoning_effort": "low"
```

Example: [`examples/chat-thinking-off.example.json`](../examples/chat-thinking-off.example.json).
In OpenCode, add `"body": {"chat_template_kwargs": {"enable_thinking": false}}` to the
provider to disable thinking by default (currently left enabled in the examples).

### 6.4 Practical limits

- Input context: **262,144 tokens** (`limit.input` in the OpenCode examples).
- Output: the server reports up to 262,136 output tokens, but use sane values
  (200–4,096) — generation speed is ~20 tok/s (Colab) / ~68 tok/s (Kaggle 32K baseline).
- Long prompts: prefill at 256K is slow on a T4 (Colab measured ≈ 381 tok/s for a
  43K-token prompt; host-KV spill adds PCIe traffic). Budget minutes for > 32K prompts.

### 6.5 Common errors

| Symptom | Cause / Fix |
|---|---|
| `401 Unauthorized` | Missing/wrong Bearer key. Keys rotate on restart — re-read from the log / `strata launch --show-key` |
| `403 … DNS rebinding protection` | Launched without `--new-key`. Relaunch with `--new-key` and always send the Bearer key |
| `524` / timeout (non-streaming) | Cloudflare quick tunnel ~100 s limit. Use `"stream": true` |
| `HTTP 530` | Session/kernel stopped or expired (Kaggle 12 h; Colab runtime stopped/reclaimed). Relaunch, then re-run the OpenCode update script |
| `max_model_len` is 32768 | You are on a 32K launch. Restart with `--context 256k` (`CONTEXT="256k"`) |

---

## 7. OpenCode usage

- Pick the provider model: `kaggle-qwen4/qwen4-35b-a3b` (Kaggle) or
  `colab-inkling/inkling-2-mini` (Colab). The update scripts make it the default.
- After editing `~/.config/opencode/opencode.json`, restart OpenCode.
- If the tunnel URL/key changed, re-run the matching update script (§4.4 / §5.4) —
  the old URL returns 530 and the old key returns 401.
- Validate the JSON after manual edits:

```powershell
.\.venv\Scripts\python.exe -c "import json,os; json.load(open(os.path.expanduser('~/.config/opencode/opencode.json'),encoding='utf-8')); print('ok')"
```

---

## 8. Measured results (2026-12-26)

All results are streaming through the Cloudflare quick tunnel.

| Platform | Model | Context | Test | TTFT | Total | Completion | Speed |
|---|---|---|---|---|---|---|---|
| Kaggle T4 | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | 32K | baseline | 0.5–1.3 s | 12.36 s | 840 | **~68 tok/s** |
| Kaggle T4 | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | **256K** | queued > 75 min (free T4 queue) | _pending_ | _pending_ | _pending_ | _pending_ |
| Colab T4 | Inkling-2-Mini `SQ-10` | 32K | short / 700-token | 0.94–1.02 s | 4.17–4.39 s / 33.0–34.3 s | 117 / 700 | 20.1–21.8 tok/s |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | Count 1–20 | **0.96 s** | **4.42 s** | 117 | **20.58 tok/s** |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | ~400-word explanation | **0.98 s** | **33.87 s** | 700 | **20.37 tok/s** |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | 43,265-token passphrase recall | **113.49 s** | 116.72 s | 62 | OK=True |

- **Colab 32K → 256K:** decode speed is unchanged (~20.5 tok/s); the cost is prefill
  (host-KV spill) and ~4.3 GiB pinned host RAM.
- **Kaggle 256K:** the kernel defaults to 256K, but the free T4 queue kept it `QUEUED`
  for over 75 minutes on 2026-12-26 (quota is not consumed while queued). Re-push and
  watch with `tools/watch_kernel.ps1` when the queue is shorter.

---

## 9. Troubleshooting

| Symptom | Fix |
|---|---|
| Kaggle stays `QUEUED` | Free T4 worker queue; 30–60+ min (observed > 75 min). Quota is not charged; re-pushing does not jump the queue |
| Kaggle 256K OOM at startup | Check `kaggle kernels logs <owner/slug>` (no `-f`). Try `--kv q4_0` in the launch list (KV → ~1.72 GiB), or fall back to `CONTEXT="128k"` |
| Colab `strata launch` exits code 6 / "address already in use" | Port 8080 is taken by `node` on Colab VMs. The scripts use **8081** |
| Colab `SyntaxError: invalid non-printable character U+FEFF` | Local script saved as UTF-8 **with BOM** (Windows PowerShell 5.1 `Set-Content -Encoding UTF8`). Save as UTF-8 no-BOM |
| Colab first `colab sessions` hangs at "Enter the authorization code:" | OAuth remote copy-paste flow. Use the printed URL, approve, paste the code — or `colab/colab_auth_helper.py` (§3.2). Codes expire quickly |
| Colab `colab new --gpu T4` gives a CPU runtime | Free T4 capacity unavailable. `colab status -s strata-t4` + `colab exec -f colab/colab_probe.py` to check `nvidia-smi`; stop and retry later |
| Colab OOM / runtime dies at 256K startup | 12 GiB RAM holds ~4.3 GiB pinned host KV. Use a fresh session; fall back to `CONTEXT="128k"` in `colab_launch_server.py` |
| `colab status` shows `IDLE` while the server runs | Normal between `colab exec` calls; the detached server keeps running. Check `colab_poll.py` / `/v1/models` |
| `long_context_probe.py` fails `OK=False` | Check `prompt_tokens`; if ≤ 32768, the server is not on 256K. Verify `/v1/models` shows `max_model_len: 262144` and restart after editing `CONTEXT` |

---

## 10. Security & Colab free-tier terms

- `PUBLIC_URL` + `API_KEY`, `~/.kaggle/kaggle.json`, `~/.config/opencode/opencode.json`
  (and its backups), `colab-auth/`, `out/`, `colab-output/` are secrets/local state —
  excluded by `.gitignore`. Never commit logs containing a live URL/key.
- The Colab OAuth token lives in the OS keyring; `colab-auth/code.txt` is one-time and
  should be deleted after use.
- **Colab free tier (0 compute units):** Google's FAQ prohibits, among other things,
  bypassing the notebook UI to interact primarily via a web UI, remote control such as
  SSH shells/remote desktops, file hosting/media serving or other web services
  unrelated to interactive compute, and connecting to remote proxies. Violations can
  get the runtime **terminated without warning**. Use the Colab path for short
  interactive/experimental use, not as an unattended 24/7 backend — Kaggle (published
  30 h/week, kernel API, ~29 GB RAM) is the stable choice.

---

## 11. Repository layout

```
kaggle-strata-opencode/
├─ README.md / README.ko.md / README.ja.md / README.zh-TW.md / README.zh-CN.md
├─ docs/
│  ├─ INSTALL_AND_USE_256K.md   ← this guide (English)
│  ├─ INSTALL_AND_USE_256K.ko.md← Korean guide
│  ├─ SETUP_256K.md             ← detailed 256K runbook (English)
│  └─ SETUP_256K.ko.md          ← detailed 256K runbook (Korean)
├─ kernels/
│  ├─ kaggle-strata-qwen4/      Qwen4-35B-A3B (qwen4-35b-a3b / GSQ-RCO-IQ2_S) — CONTEXT 256k
│  ├─ kaggle-strata-inkling/    Inkling-2-Mini (inkling-2-mini / SQ-10) — CONTEXT 256k
│  ├─ kaggle-strata-qwen38/     Qwen3.8-Flash-Next (qwen / Q2_0) — needs 48 GB RAM
│  └─ kaggle-strata-glimmer/    Muse Glimmer 1.5 (glimmer / GSQ-RCO-IQ2_XS)
├─ colab/
│  ├─ serve_strata_colab.py     Strata + cloudflared runner (256K, port 8081)
│  ├─ colab_launch_server.py    detached launcher (inkling-2-mini / SQ-10 / 256k / 8081)
│  ├─ colab_stop_server.py      stop server
│  ├─ colab_poll.py / colab_probe.py / colab_auth_helper.py
│  └─ update_opencode_colab.py  OpenCode provider "colab-inkling"
├─ tools/
│  ├─ watch_kernel.ps1          QUEUED → RUNNING watcher + log tail
│  ├─ measure_stream.py         streaming tok/s, TTFT, usage meter
│  ├─ long_context_probe.py     >32K-token prompt + passphrase recall test
│  └─ update_opencode_provider.py  OpenCode provider "kaggle-qwen4"
├─ examples/
│  ├─ opencode-provider.example.json
│  ├─ opencode-provider-colab.example.json
│  └─ chat-thinking-off.example.json
├─ .gitignore
└─ LICENSE
```
