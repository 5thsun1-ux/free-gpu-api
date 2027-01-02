# Pool Gateway — free API + rented GPU/TPU multi-agent

`tools/pool_gateway.py` + `tools/pool_dashboard.py` + `tools/pool_config.json`

The goal: use **free APIs like a local AI on a low-end PC**. OpenCode sees a
few stable virtual models (`pool/orchestrator`, `pool/worker`, `pool/verifier`,
`pool/quick`, `pool/burst`) backed by the Gemini free tier, local models,
rented Kaggle/TPU/Colab GPUs, and the DeepSeek web bypass. When a model is
rate-limited, cooling down, or down, the gateway falls through the chain in
order.

## Quick start

```powershell
cd tools
python pool_gateway.py install-opencode   # register pool provider + pool-* agents
python pool_gateway.py check              # GET /models reachability (no quota used)
python pool_gateway.py serve              # http://127.0.0.1:8095/v1
python pool_gateway.py status             # per-chain active/quota/cooldown
python pool_gateway.py probe              # one live call per model (USES quota)
```

The GUI is the **AI 풀 컨트롤.lnk** desktop shortcut (`pythonw.exe pool_dashboard.py`).
Regenerate the shortcut:

```powershell
python -c "import pool_dashboard; pool_dashboard.make_desktop_shortcut()"
```

In OpenCode: `/agent pool-orchestrator` for the full queue, or the `pool/quick`
model for single-shot Q&A. `pool-worker` / `pool-verifier` are subagents the
orchestrator launches.

## Routes

| Route | Chain |
|---|---|
| `orchestrator` | Flash-Lite x4 (500 RPD each) -> Groq x3 -> NVIDIA NIM x3 -> OpenRouter x2 -> Cloudflare x2 -> Flash x10 (20 RPD each, hard-planning fallback) |
| `worker` | Flash-Lite x4 -> Gemma 31B -> Gemma 26B -> Groq / NVIDIA NIM / OpenRouter / Cloudflare -> Kaggle GPU -> Kaggle TPU -> Colab -> local -> DeepSeek web |
| `verifier` | Flash-Lite x4 -> Gemma 31B -> Gemma 26B -> Groq / NVIDIA NIM / OpenRouter / Cloudflare -> Kaggle GPU -> Kaggle TPU -> Colab -> local -> DeepSeek web |
| `quick` | Flash-Lite x4 only (single-shot, no subagents) |
| `burst` | Kaggle GPU -> Kaggle TPU -> Colab -> DeepSeek web |

- Daily counters reset at **midnight Pacific (17:00 KST)**. Per-model RPM/TPM/RPD
  live in `pool_config.json`; the gateway tracks spacing, per-minute tokens and
  daily counts.
- 429 waits `Retry-After`/`retry in`; 5xx/timeouts cool down from 30s, growing;
  404 cools down 60 minutes. Failures fall through immediately.
- Local upstreams are health-checked every 30s, cloud every 5 minutes.
- `fromProvider` upstreams (Kaggle/Colab/local/DeepSeek web) read `baseURL` and
  `apiKey` live from `~/.config/opencode/opencode.json`, so a refreshed tunnel
  needs no config edit and `pool_config.json` stores no secrets.
- `gemini-decision-1/2` appear in model lists but return 404 on both
  `generateContent` (v1alpha/v1/v1beta) and OpenAI chat, so they are not chat
  routes. `gemini-transcribe-1` is audio-only and needs a tool endpoint.

## GUI (pool_dashboard.py)

- Top bar: IP (`127.0.0.1` / `0.0.0.0` / LAN IP), port, Start (gateway +
  OpenCode registration), Stop, Register, Refresh, **60-second auto-refresh
  (unattended work)** — off by default. When on and all APIs are confirmed OK
  it pauses pinging; a disconnect pops up a dialog and re-checks only on
  confirmation.
- 1 Orchestration: Flash-Lite / Flash / local / DeepSeek (OpenCode)
- 2 Worker: decision (Gemini decision + OpenRouter /decisions deciders) / language 4-tier
  (Gemma -> free APIs -> rentals -> local -> DeepSeek) / media (incl. transcription,
  OpenRouter Nano Omni / Super VL)
- 3 Independent verifier: Flash-Lite (then 31b/26b) -> rentals -> DeepSeek -> local
- 4 Rentals: Kaggle GPU / Colab / DeepSeek web / TPU cards. Each **Connect
  button toggles** (1st click connects, 2nd disconnects). Mode: **language /
  media** — media mode sets up ComfyUI + model weights + tunnel following
  `universal-guides`.
- **Triple queue**: submit Kaggle GPU + Colab + TPU at once, keep the first
  that connects, terminate the rest.

## Measured (2027-01-02)

- Orchestration -> worker -> verifier set (17 x 24): **98.2s total** with
  Flash first (orchestrator preview models were the bottleneck: 12.3s + 72.8s).
- After flipping to Flash-Lite first: **3.1s total** (orchestrator 1.8s,
  worker 0.7s, verifier 0.6s), cost 0.
- Takeaway: light Q&A via `pool/quick` alone; use the full orchestrator only
  for planning, verification, and fan-out.

## Runtime artifacts (do not commit)

`pool_state.json`, `pool-gateway.log`, `pool-gateway.out`, `pool-gateway.err`,
`ds-free-api.log`, `kernel-push/`, `pool-dashboard-shortcut.ps1` are gitignored.
