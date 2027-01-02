# Usage — cross-using APIs and local models

**English** | [한국어](USAGE.ko.md)

The core idea of this repo: **use free APIs like a local AI**. Local is
slow or flaky sometimes; APIs have quotas; rented GPUs come empty. So
cross-use them: **the API orchestrates, local does the heavy work, the
API judges.**

Three tools are enough:

| Tool | Use |
|---|---|
| **Dashboard** `pool_dashboard.py` (desktop `AI 풀 컨트롤.lnk`) | Start the gateway, check chains, connect rentals, check local |
| **Free API launcher** `api_buttons.py` (desktop `api-buttons.lnk`) | Connect each API key, load/unload local engines |
| **OpenCode** `pool/orchestrator` · `pool/worker` · `pool/verifier` · `pool/quick` · `pool/burst` | The actual work (gateway behind it) |

The gateway runs at `http://127.0.0.1:8095/v1`. Click **▶ Start** in the
dashboard to bring it up and register it in OpenCode.

## 1. Fully API-driven

Local off, no rentals — the pool still runs. The gateway falls through
Flash-Lite → free APIs (Groq/NVIDIA/OpenRouter/Cloudflare) → Flash.

- Single-shot Q&A: `pool/quick` (Flash-Lite x4 only, no subagents)
- Planning / verification / fan-out: `pool/orchestrator`
- Bulk work: `pool/worker`, burst: `pool/burst`

Free limits are small (e.g. Groq 10 RPM / 100 RPD, OpenRouter 20 RPM /
50 RPD). No parallel bursts. On 429 the gateway falls through to the
next model.

## 2. Write orchestration with the API

The orchestrator decomposes the task, delegates to workers, and the
verifier cross-checks. The API orchestrates, so the pipeline runs even
with local off.

1. Dashboard **▶ Start** → in OpenCode `/agent pool-orchestrator`
2. Throw the task at it once. The orchestrator decomposes it.
3. Collect results as "conclusion + evidence + uncertainty".

All agents share the same quota pool — do not duplicate-fire the same
question at several workers. Light questions go to `pool/quick`; use the
full orchestrator only for planning, verification, and fan-out.

## 3. Cross-using API and local

Local (Amperite/Basalt) is strong at Korean, private data, and unlimited
calls; the API is fast and judges cleanly. Split the work:

| Job | Goes to |
|---|---|
| Planning, decomposition, orchestration | API (orchestrator) |
| Long generation, repetition, private data | Local |
| Judgement, verification, summary | API (verifier) |
| Media generation | Local (ComfyUI/Wan/TTS/ACE) |
| Media direction / queue management | API (see 6) |

The dashboard worker's 4 tiers follow this order: Flash-Lite/Gemma →
free APIs → rentals (Kaggle → TPU → Colab) → local → DeepSeek (OpenCode).

## 4. When local stops working — tidy state with the API, then go back to local

When local hangs or answers badly, do not burn time fixing it first.
**Use the API to tidy the current state.**

1. Ask `pool/quick` or the orchestrator for a **summary (progress +
   next steps)**.
2. Check local status in the dashboard (if DOWN, go to step 3).
3. In the launcher's Local section, **Stop**, then press the model
   button to load it again.
4. Hand the summary to local and continue.

With a summary in hand, a local restart does not lose context. That is
the point of cross-using.

## 5. When the local model will not come down from RAM — unload via the API, then reload

When a local model stays resident in RAM, there is no room for the next
one and everything stalls. Tidy state with the API, then unload.

1. Have the API tidy the current state (same as 4).
2. Press **Stop** in the launcher's Local section. It kills the process
   holding the engine port, unloading the engine.
3. Confirm RAM is free, then load the model again from its button.
4. Hand over the summary and continue.

The dashboard's local load also kills the port PID first, so engine
switching works the same way. Do not just open a second window — two
processes on one port break both.

## 6. Media on local, control on the API

If local does media generation *and* direction (prompts, queue,
judgement) at once, it gets busy and both get slow. **Media on local,
control on the API** is stronger.

- Media: Kaggle/Colab/local ComfyUI (image Anima/MOSS, video Wan2.1,
  TTS Qwen3, music ACE). Rental cards take a **language / media mode**.
- Control: the API orchestrator tidies prompts, orders the queue, and
  judges results. Judgement uses OpenRouter deciders (`/decisions`) or
  Groq Prompt Guard.
- Transcription: `gemini-transcribe-1` (audio only) or Groq Whisper.

## 7. Local benchmarks / resource-heavy jobs — let the API judge

When a local model is eating most of the machine (benchmarks, long
generation), judging with the local itself gives muddy results. **Local
generates, API judges.**

- Feed local output to `pool/verifier` for cross-checking.
- Read benchmark numbers (speed, context) from local logs directly, and
  let the API judge "good or bad".
- Judgement models: Gemini decision-1/2, OpenRouter deciders, Groq
  Prompt Guard — in the dashboard worker's **Decision** column.

## Ground rules

- Stay inside free limits: RPM · TPM · RPD. Over them is 429; the
  gateway paces calls, but do not burst in parallel.
- Private data stays local: free API tiers may log prompts (see
  `MODEL_SPECS`). Private data goes to local / rented GPU.
- Rentals come empty every time: connect → install model → use. The
  triple queue keeps only the first success.
- Keys live only in `~/.config/opencode/<name>.key`. Never commit them.
