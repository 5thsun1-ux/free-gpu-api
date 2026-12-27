# 256K Context Setup Guide — Kaggle (Qwen4) + Google Colab (Inkling-2-Mini)

**English** | [한국어](SETUP_256K.ko.md)

This guide sets up **both** free-GPU paths with a **262,144-token (256K) context window**:

| Platform | GPU / RAM | Model served | Launch context | Status (2026-12-26) |
|---|---|---|---|---|
| **Kaggle Notebooks (free)** | 1× Tesla T4 15 GiB VRAM (2 exposed, `--gpu 0` used) + ~29 GB RAM | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` (~36 GB download) | `--context 256k` | Kernel default updated; benchmark in progress |
| **Google Colab (free, 0 compute units)** | Tesla T4 15 GiB VRAM + 12 GiB RAM | Inkling-2-Mini `SQ-10` (10.47 GB `.strata`) | `--context 256k` | **Verified** — 20.4–20.6 tok/s, TTFT ~1 s |

> The base Kaggle runbook is in the [README](../README.md) (also [한국어](../README.ko.md), [日本語](../README.ja.md), [繁體中文](../README.zh-TW.md), [简体中文](../README.zh-CN.md)). This document covers only the 256K configuration and the Colab path.
>
> **One at a time:** run a single GPU session / benchmark at a time. Stop Colab (`colab stop -s strata-t4`) before starting a Kaggle kernel, and do not keep two model servers alive simultaneously.

---

## 1. Memory plan at 256K

The numbers below come from Strata Terminal 0.1.95's own planners (`strata_control/inkling_fit.py` and `strata_control/qwen4_fit.py`), run inside the Colab T4 runtime.

### 1.1 Colab — Inkling-2-Mini `SQ-10`

| Item | 32K (baseline) | **256K** |
|---|---|---|
| DSpark drafter KV (`dspark_gb`, FP16) | 0.244 GB | **1.184 GB** |
| KV + SWA-1024 + ShortConv (`kv_cache_gb`, FP8) | 0.625 GB | **4.383 GB** |
| MLP/global KV pool (`global_kv_total_gb`, FP8) | 0.537 GB | **4.295 GB** |
| KV placement (`compute(...)`) | all in VRAM | **host KV offload (`--kv-offload auto`), 4.29 GiB pinned host RAM** |
| Expert weights (`SQ-10` footprint) | 10.47 GB, 100% VRAM | 10.47 GB, 100% VRAM |
| Planner verdict (`context_check`) | fits | **`{'fits': True, 'refuse': False}`** |
| Observed GPU memory while loaded | ~12.7 GiB / 15 GiB | **12.7 GiB (12,999 MiB) / 15 GiB** (engine: `--max-context 262144 --vram-experts-gb 8.06`) |
| Observed host memory while loaded | — | 12,975 MiB total, 2,899 MiB used, 10,334 MiB buff/cache, **10,076 MiB available** (after the 43K-token probe) |
| Measured speed (streaming, tunnel) | 20.1–21.8 tok/s | **20.37–20.58 tok/s** |

- Inkling's context menu is `8K, 32K, 64K, 128K, 256K`; `--context 256k` is accepted.
- CUDA uses **FP8 KV** automatically and spills the global KV pool to host RAM. The T4 has only 12 GiB RAM, so at 256K about **4.3 GiB is pinned** for the KV pool — keep the VM otherwise idle.
- If the runtime cannot allocate host KV (or you see an OOM at startup), fall back to `CONTEXT="128k"` and re-run. The repo's launcher uses 256K by default.

Reproduce the planner result on Colab (after Strata is installed):

```python
from strata_control import inkling_fit
print(inkling_fit.context_check("SQ-10", 262144, 15.0, 12.0, backend="cuda"))
print(inkling_fit.compute("SQ-10", 15.0, 12.0, ctx=262144, backend="cuda", dspark=True))
```

### 1.2 Kaggle — Qwen4-35B-A3B `GSQ-RCO-IQ2_S`

| Item | 32K (baseline) | **256K** |
|---|---|---|
| K/V + indexer + GDN state (`kv_gib(..., kv="int8")`) | 0.42 GiB | **2.949 GiB** |
| K/V layout (`kv_spill_plan(15, 29, 262144, kv="int8")`) | all in VRAM | **keep 32,768-token window in VRAM (0.693 GiB); spill 2.578 GiB to host RAM** |
| Reason | `within_budget` | `hot_expert_floor` |
| Host RAM needed | ~0 | **+2.6 GiB** on top of the hybrid expert placement |
| Measured speed (streaming, tunnel) | ~68 tok/s | see [§5](#5-measured-results-2026-12-26) (benchmark in progress) |

- Kaggle's `NvidiaTeslaT4` session exposes **two** T4s, but the kernel deliberately launches **one** (`--gpu 0 --parallel 1 --vision off`); the second stays off.
- The kernel file in this repo now defaults to `CONTEXT = "256k"` (`kernels/kaggle-strata-qwen4/serve_strata.py`).
- If 256K fails to start on the free Kaggle worker (host RAM/OOM), try `--kv q4_0` (halves KV: `5,760 + 1,280` bytes/token → ~1.72 GiB at 256K) or fall back to `128k`. Report the error with `kaggle kernels logs <owner/slug>`.

---

## 2. Kaggle — Qwen4-35B-A3B at 256K (PowerShell)

Prerequisites are the same as the main README: a free Kaggle account with GPU enabled, `kaggle.json` in `~/.kaggle/`, and Python 3.10+.

```powershell
git clone <repo-url> kaggle-strata-opencode
cd kaggle-strata-opencode
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle

New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.kaggle" | Out-Null
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"

$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe whoami
.\.venv\Scripts\kaggle.exe quota
```

### 2.1 Check the context default

```powershell
Select-String -Path .\kernels\kaggle-strata-qwen4\serve_strata.py -Pattern 'CONTEXT ='
# -> CONTEXT = os.environ.get("CONTEXT", "256k")
```

The launch line inside the kernel is:

```bash
~/.local/bin/strata launch \
  --family qwen4-35b-a3b --model GSQ-RCO-IQ2_S \
  --gpu 0 --parallel 1 --vision off --context 256k \
  --access cloudflare --port 8080 \
  --new-key --yes --no-tui
```

To change the context later (for example to `128k`), edit line 30 of `serve_strata.py` or set the `CONTEXT` value directly. To request a specific KV format, add `--kv q4_0` (or `--kv fp16`) to the launch list.

### 2.2 Push and watch

Only one benchmark at a time: delete any previous GPU kernel first (there is no stop command; delete ends the session).

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 10
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y   # if it still exists

.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4

# Background / second terminal: QUEUED -> RUNNING watcher + log tail
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4-256k -MaxMinutes 75
```

- `QUEUED` waiting does not consume quota (30 h/week), but can last 30–60+ minutes. Re-pushing does not jump the queue.
- The watcher stops on `BENCH ...` or errors and writes `out\qwen4-256k\follow.txt`.

### 2.3 Read the endpoint, verify 256K, benchmark

```powershell
Select-String -Path out\qwen4-256k\follow.txt -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH|heartbeat' | Select-Object -First 8

$url = '<PUBLIC_URL from log>'
$key = '<API_KEY from log>'

curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  "$url/v1/models" -H "Authorization: Bearer $key"
# Expect: "max_model_len": 262144, "context_length": 262144, "n_ctx": 262144

.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s `
  "Write a clear explanation of how GPU memory bandwidth affects LLM token generation speed. About 400 words." 700

# Prove the server accepts a prompt larger than the old 32K limit (~36K tokens, asks for a secret at the start)
.\.venv\Scripts\python.exe tools\long_context_probe.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s 3600 64
```

In `long_context_probe.py`, `OK=True` requires `prompt_tokens > 32768` **and** the passphrase to be present in the answer.

> Qwen4 runs in thinking mode by default. Add `"chat_template_kwargs": {"enable_thinking": false}` or `"reasoning_effort": "low"` to the request body to cut reasoning tokens (see `examples/chat-thinking-off.example.json`).

### 2.4 Connect OpenCode and stop

```powershell
.\.venv\Scripts\python.exe tools\update_opencode_provider.py $url $key qwen4-35b-a3b-gsq-rco-iq2_s
# -> updates provider kaggle-qwen4, sets context limit 262144, backs up opencode.json, checks /v1/models

# Stop when done (ends the kernel, tunnel and key)
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y
```

---

## 3. Google Colab Free T4 — Inkling-2-Mini `SQ-10` at 256K

### 3.1 Requirements and installation

| Item | Notes |
|---|---|
| Google account | Free account, **0 compute units** works for `--gpu T4` (tested) |
| CLI | Official `google-colab-cli` 0.8.1 (`pip install google-colab-cli`, Apache-2.0; <https://github.com/googlecolab/google-colab-cli>) |
| OS | Linux / macOS officially; **Windows 11 works experimentally** (Python 3.14 venv, OAuth token in Windows Credential Manager) |
| Browser | Needed once for OAuth consent + accepting Colab Terms of Service |

```powershell
cd kaggle-strata-opencode
python -m venv .venv-colab
.\.venv-colab\Scripts\python.exe -m pip install --upgrade pip google-colab-cli
.\.venv-colab\Scripts\colab.exe version        # Version: 0.8.1
```

Use `.venv` (main) for `tools/*.py` and `.venv-colab` for `colab.exe`.

### 3.2 First-time OAuth (one-time browser approval)

The CLI's default `oauth2` flow is a **remote copy-paste** flow: it prints a Google URL, waits at `Enter the authorization code:`, and caches the token in the OS keyring.

**Option A — interactive terminal (simplest):**

```powershell
.\.venv-colab\Scripts\colab.exe sessions
# Open the printed https://accounts.google.com/... URL in a browser,
# sign in, approve (Advanced -> Go to ... if "unverified app"), paste the code back.
```

**Option B — helper for scripting/agents (Windows-friendly):**

```powershell
# Terminal 1: helper drives the CLI; writes the URL to colab-auth\url.txt
.\.venv-colab\Scripts\python.exe .\colab\colab_auth_helper.py colab-auth .\.venv-colab\Scripts\colab.exe sessions

# Terminal 2: while it waits (up to 15 min)
Get-Content .\colab-auth\url.txt          # open this URL in a browser and approve
# paste the shown authorization code into colab-auth\code.txt (single line, ASCII)
Set-Content -Path .\colab-auth\code.txt -Value '<authorization-code>' -Encoding ascii

# Terminal 1 finishes with "No active sessions found on server." or a session list; colab-auth\done.txt gets exit=0
.\.venv-colab\Scripts\colab.exe whoami     # shows email + scopes + expiry
```

- The token is stored in the OS keyring (on Windows: Credential Manager); no token file is written to the repo.
- Never commit `colab-auth/` (URL/codes) or `.venv-colab/`. They are listed in `.gitignore`.
- If authorization fails or expires, delete `colab-auth/code.txt` and re-run to get a fresh URL.

### 3.3 Start a free T4 runtime and probe it

```powershell
$env:PYTHONIOENCODING = 'utf-8'
$colab = ".\.venv-colab\Scripts\colab.exe"

& $colab whoami
& $colab usage                          # free account: Current balance: 0.00 compute units
& $colab new -s strata-t4 --gpu T4      # -> Session READY (may fail if T4 capacity is unavailable)
& $colab status -s strata-t4            # Hardware: T4 | Variant: GPU | Status: IDLE

& $colab exec -s strata-t4 -f .\colab\colab_probe.py
```

Expected probe output on a free T4 runtime:

```
Tesla T4, 15360 MiB, 0 MiB, 580.82.07
Mem: 12Gi total ... (~11Gi available), Swap: 0B
overlay 113G ... /content
python: 3.13.x | cpu: 2 | curl: /usr/bin/curl | strata: None
```

- `colab usage` shows **0.00 compute units** on the free plan; the T4 still allocates immediately when capacity is available.
- Free Colab GPU availability is not guaranteed. If `colab new --gpu T4` returns a CPU-only runtime or fails, stop it (`colab stop -s strata-t4`) and retry later.
- **Port 8080 is already bound by a `node` process on Colab VMs** (`ss -ltnp` shows `node` on `*:8080`). Strata would exit with code 6 ("address already in use") — the scripts therefore default to **port 8081**.

### 3.4 Launch Strata with 256K context

The server runner `colab/serve_strata_colab.py` does the same work as the Kaggle kernel:

1. downloads `cloudflared` (Linux amd64) into `/content/strata-work/`,
2. installs Strata Terminal via the official `install.sh` (no sudo; `~/.local/bin/strata`),
3. runs `strata launch --family inkling-2-mini --model SQ-10 --gpu 0 --parallel 1 --vision off --context 256k --access cloudflare --port 8081 --new-key --yes --no-tui`,
4. extracts `API_KEY` with `strata launch --show-key` and the tunnel URL from the launch output,
5. waits for local `/v1/models` (Bearer auth), prints `MODELS:`, runs a small streaming `BENCH`, and heartbeats every 60 s while the server answers.

Because `colab exec` runs a short kernel cell, the actual server is started **detached** (`start_new_session=True`) by `colab/colab_launch_server.py`; it keeps running inside the Colab VM across `colab exec` calls. Its logs are `/content/strata-colab.log` (wrapper) and `/content/strata-work/strata-launch.log` (Strata).

```powershell
$colab = ".\.venv-colab\Scripts\colab.exe"

# 1) The runner must exist at /content/serve_strata_colab.py (launcher spawns it by path)
& $colab upload -s strata-t4 .\colab\serve_strata_colab.py /content/serve_strata_colab.py

# 2) Start it detached (returns immediately with "launched pid ... log /content/strata-colab.log")
& $colab exec -s strata-t4 -f .\colab\colab_launch_server.py

# 3) Poll until PUBLIC_URL / API_KEY / MODELS / BENCH appear (cold start ~6–7 min; warm restart ~4 min)
& $colab exec -s strata-t4 -f .\colab\colab_poll.py
```

Poll every ~15–20 s (or loop in PowerShell) until the output contains `PUBLIC_URL=http...`, `API_KEY=sk-strata-...`, `MODELS:` (`max_model_len: 262144`) and `BENCH`. Example:

```powershell
for ($i = 0; $i -lt 20; $i++) {
  Start-Sleep -Seconds 15
  $o = & $colab exec -s strata-t4 -f .\colab\colab_poll.py 2>&1 | Out-String
  Write-Output "===== $(Get-Date -Format 'HH:mm:ss') poll $i ====="
  Write-Output $o
  if ($o -match 'PUBLIC_URL=http|BENCH failed|Traceback|RuntimeError|already in use|refus|cannot be loaded') { break }
}
```

What the log contains when ready:

```
PUBLIC_URL=https://<random-words>.trycloudflare.com
OPENAI_BASE_URL=https://<random-words>.trycloudflare.com/v1
API_KEY=sk-strata-...
MODELS: {..., 'id': 'inkling-2-mini-sq-10', 'max_model_len': 262144, 'context_length': 262144, 'n_ctx': 262144, 'limit': {'context': 262144, 'output': 262136} ...}
BENCH chunks=18 seconds=1.3 TOK_S=13.79
heartbeat: serving
```

- `colab status -s strata-t4` showing `Status: IDLE` while the server runs is normal: the kernel is idle between `colab exec` calls, not the detached server.
- Defaults can be overridden by editing `colab/colab_launch_server.py`: `STRATA_FAMILY=inkling-2-mini`, `STRATA_MODEL=SQ-10`, `CONTEXT=256k`, `PORT=8081`.
- First launch on a fresh VM: cloudflared ~39 MB + Terminal ~92 MB + Inkling engine ~467 MB + model 10.5 GB → about 6–7 minutes until serving (drafting probe included). Warm restart: ~4 minutes.

### 3.5 Verify, benchmark, long-context probe

```powershell
$url = '<PUBLIC_URL from poll>'
$key = '<API_KEY from poll>'

curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  "$url/v1/models" -H "Authorization: Bearer $key"

.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key inkling-2-mini-sq-10 `
  "Count from 1 to 20, one number per line." 200
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key inkling-2-mini-sq-10 `
  "Write a clear explanation of how GPU memory bandwidth affects LLM token generation speed. About 400 words." 700

# ~36K-token prompt: must exceed the old 32K limit and recall the passphrase
.\.venv\Scripts\python.exe tools\long_context_probe.py "$url/v1" $key inkling-2-mini-sq-10 3600 64
```

- Inkling-2-Mini also thinks by default (`reasoning_content` + `content` stream); short prompts can spend ~70 reasoning tokens.
- Non-streaming requests can hit Cloudflare quick-tunnel's ~100 s limit; always test with `"stream": true`.

### 3.6 Connect OpenCode

```powershell
.\.venv\Scripts\python.exe .\colab\update_opencode_colab.py $url $key inkling-2-mini-sq-10
# -> provider "colab-inkling", alias "inkling-2-mini" -> modelID inkling-2-mini-sq-10
#    baseURL <url>/v1, apiKey <key>, reasoningField reasoning_content, context limit 262144
#    backs up ~/.config/opencode/opencode.json and verifies GET /v1/models
```

Or copy the structure from [`examples/opencode-provider-colab.example.json`](../examples/opencode-provider-colab.example.json). The tunnel URL/key may change after a restart — re-run the script each time.

### 3.7 Restart and stop

```powershell
$colab = ".\.venv-colab\Scripts\colab.exe"

# Restart the server with the same runtime (stops current Strata, relaunches 256K, poll for the new URL/key)
& $colab exec -s strata-t4 -f .\colab\colab_stop_server.py
& $colab exec -s strata-t4 -f .\colab\colab_launch_server.py
& $colab exec -s strata-t4 -f .\colab\colab_poll.py

# Stop everything when finished (releases the GPU)
& $colab exec -s strata-t4 -f .\colab\colab_stop_server.py
& $colab stop -s strata-t4
& $colab sessions
```

Do not forget `colab stop`: the free T4 stays attached to the session until stopped or until Colab reclaims it.

---

## 4. Google Colab free tier — terms-of-service caveats (read before relying on it)

Google Colab's FAQ restricts prohibited uses on free / zero-compute-unit runtimes; violating or looking like violating them can get the runtime **terminated without warning**. Documented examples include:

- bypassing the notebook UI to interact primarily via a web UI,
- remote control such as SSH shells or remote desktops,
- file hosting, media serving, or other web service offerings not related to interactive compute with Colab,
- connecting to remote proxies, and multiple accounts to circumvent limits.

Using the official CLI is still the free tier; the same restrictions apply. Colab GPU type, idle timeout and quota are unpublished and can change. Treat the Colab path as **short interactive/experimental use** — not as an unattended 24/7 OpenCode backend. Kaggle (30 h/week published, kernel API, ~29 GB RAM) is the more stable choice for sustained serving.

---

## 5. Measured results (2026-12-26)

All results are streaming through the Cloudflare quick tunnel.

| Platform | Model | Context | Test | TTFT | Total | Completion tokens | Speed |
|---|---|---|---|---|---|---|---|
| Colab T4 | Inkling-2-Mini `SQ-10` | 32K | Count 1–20 / 700-token explanation | 0.94–1.02 s | 4.17–4.39 s / 33.0–34.3 s | 117 / 700 | 20.1–21.8 tok/s |
| **Colab T4** | **Inkling-2-Mini `SQ-10`** | **256K** | internal probe (right after load) | — | 1.3 s | 18 chunks | 13.79 tok/s |
| **Colab T4** | **Inkling-2-Mini `SQ-10`** | **256K** | Count 1–20 (`max_tokens 200`) | **0.96 s** | **4.42 s** | 117 (73 reasoning + 44 content) | **20.58 tok/s** (content delta; usage 26.5) |
| **Colab T4** | **Inkling-2-Mini `SQ-10`** | **256K** | ~400-word explanation (`max_tokens 700`) | **0.98 s** | **33.87 s** | 700 (284 reasoning + 416 content) | **20.37 tok/s** (usage 20.67) |
| **Colab T4** | **Inkling-2-Mini `SQ-10`** | **256K** | 43,265-token passphrase recall (`long_context_probe.py`) | **113.49 s** (prefill ≈ 381 tok/s) | 116.72 s | 62 (48 reasoning + 14 content) | OK=True — passphrase recalled |
| Kaggle T4 | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | 32K | baseline (previous run) | 0.5–1.3 s | 12.36 s | 840 | **~68 tok/s** |
| **Kaggle T4** | **Qwen4-35B-A3B `GSQ-RCO-IQ2_S`** | **256K** | queued > 75 min as of 04:13 (free T4 worker queue; quota not consumed) — results to be added here | _pending_ | _pending_ | _pending_ | _pending_ |

- **Colab 32K vs 256K:** speed is essentially unchanged (20.1–21.8 → 20.37–20.58 tok/s) for short and 700-token generations. The context is configured as 262,144 tokens (`max_model_len: 262144`, `n_ctx: 262144`); the planner offloads ~4.3 GiB of KV to host RAM.
- **Strata drafting probe at 256K (Colab):** `1.65x with drafting (code 2.50x, chat 1.09x) (plain decoding 19 tok/s)`.

---

## 6. Troubleshooting

| Symptom | Fix |
|---|---|
| Colab: `strata launch` exits with code 6 / "address already in use" | Port 8080 is taken by `node` on Colab VMs. The scripts use 8081; if you changed it, set `PORT=8081` in `colab/colab_launch_server.py` |
| Colab: `SyntaxError: invalid non-printable character U+FEFF` in `colab exec -f` | Your local script was saved as UTF-8 **with BOM** (Windows PowerShell 5.1 `Set-Content -Encoding UTF8` does this). Save with `write`/VS Code as UTF-8 (no BOM) or Python `open(..., encoding="utf-8")` |
| Colab: first `colab sessions` / `colab new` hangs at "Enter the authorization code:" | OAuth remote copy-paste flow. Use the printed URL, approve, paste code; or use `colab/colab_auth_helper.py` (§3.2). Codes expire quickly; rerun for a new one |
| Colab: `colab new --gpu T4` gives a CPU runtime or error | Free T4 capacity unavailable or account/entitlement restriction. `colab status -s strata-t4` + `colab exec -f colab/colab_probe.py` to check `nvidia-smi`; stop and retry later |
| Colab: OOM / runtime dies while starting 256K | 12 GiB RAM holds ~4.3 GiB pinned host KV at 256K. Close anything else in the runtime, use a fresh session, or fall back to `CONTEXT="128k"` in `colab_launch_server.py` |
| Colab: `colab exec` says session IDLE | Normal between calls; the detached server keeps running. Check `colab_poll.py` and `/v1/models` |
| Colab: Windows keyring/CLI quirks | `google-colab-cli` officially supports Linux/macOS only. Windows 11 + Python 3.14 venv worked in testing; if OAuth token storage misbehaves, use WSL/Linux/macOS |
| Kaggle stays `QUEUED` | Free T4 worker queue; 30–60+ min normal; quota is not charged; re-pushing does not jump the queue |
| Kaggle 256K kernel errors/OOM at startup | Check `kaggle kernels logs <owner/slug>` (no `-f`). Try `--kv q4_0` in the launch list (KV → ~1.72 GiB), or fall back to `CONTEXT="128k"` |
| `403 forbidden ... DNS rebinding protection` | Launched without an API key. Use `--new-key` and send `Authorization: Bearer <key>` on every `/v1/*` request |
| `401 Unauthorized` | Missing/wrong Bearer key. The key changes across restarts; re-read it from the log / `strata launch --show-key` |
| Non-streaming request times out (524) | Cloudflare quick tunnel ~100 s idle limit; use `"stream": true` |
| Tunnel HTTP 530 | Session/kernel stopped or expired (Kaggle 12 h; Colab runtime stopped/reclaimed). Relaunch and update OpenCode |
| `long_context_probe.py` fails `OK=False` | Check `prompt_tokens`; if ≤32768, the server is not running 256K. Verify `/v1/models` shows `max_model_len: 262144`; ensure you restarted after editing `CONTEXT` |

---

## 7. Security

- `PUBLIC_URL` + `API_KEY` rotate on restart. Treat them as secrets; never commit logs containing them.
- `~/.kaggle/kaggle.json`, `~/.config/opencode/opencode.json` (and its backups), `colab-auth/`, `out/`, `colab-output/` are secrets/local state — excluded by `.gitignore`.
- The Colab OAuth token lives in the OS keyring; `colab-auth/code.txt` is one-time and should be deleted after use.
- Do not share the trycloudflare URL without a key, and keep `is_private: true` in `kernel-metadata.json`.

---

## 8. Repository layout additions

```
kaggle-strata-opencode/
├─ docs/
│  ├─ SETUP_256K.md          ← this guide (English)
│  └─ SETUP_256K.ko.md       ← Korean guide
├─ colab/
│  ├─ serve_strata_colab.py  Strata + cloudflared runner (256K, port 8081)
│  ├─ colab_launch_server.py detached launcher (defaults: inkling-2-mini / SQ-10 / 256k / 8081)
│  ├─ colab_stop_server.py   stop server (strata launch --stop + cleanup)
│  ├─ colab_poll.py          tail launch/server logs, processes, GPU
│  ├─ colab_probe.py         GPU/RAM/disk probe for the runtime
│  ├─ colab_auth_helper.py   OAuth copy-paste flow helper
│  └─ update_opencode_colab.py  add/update OpenCode provider "colab-inkling"
├─ tools/
│  └─ long_context_probe.py  >32K-token prompt + passphrase recall test
└─ kernels/
   ├─ kaggle-strata-qwen4/    CONTEXT default 256k
   └─ kaggle-strata-inkling/  CONTEXT default 256k
```
