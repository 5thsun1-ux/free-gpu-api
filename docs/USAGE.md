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

## More cross-usage patterns found (8–14)

Beyond the seven above, these come from official docs (OpenRouter
routing, decisions, batch; Groq prompt caching; NVIDIA NIM) and common
hybrid-LLM practice — the ones that map straight onto this pool's tools.

### 8. Local triage → API escalation

Easy work goes to local; hard work goes to the API. Local answers
first, and if it is unsure or off-format, promote to the API.

1. Local (Gemma/Qwen4) answers first.
2. Decide promotion by **format and evidence**, not self-confidence —
   no evidence means promote to the API.
3. When the API answer arrives, local polishes it.

This is the gateway chain's default behaviour, but with local in front.
Free API quota lasts longer.

### 9. API teacher → local student (distillation)

Use API-generated high-quality Q&A as fine-tuning data for the local
model, so local eventually answers well without the API.

1. Have the orchestrator produce 50–200 domain Q&As with answers.
2. Filter them with the verifier (judgement models).
3. Use the survivors as local fine-tuning data (see `local-ai` guides).
4. Re-run the benchmark periodically and compare with API judgement (7).

### 10. Local embedding search → API generation (RAG)

Search private documents locally; only generation goes to the API. The
source text never leaves the machine.

1. Build embeddings and an index locally.
2. Retrieve only the relevant chunks with local embeddings.
3. Send chunks + question to the API.

The API sees a short context, and the full source stays private.

### 11. Context compression: local summarises, API judges

Feeding whole logs, chats, and code to the API blows the TPM cap.
Let local compress first; the API only sees a short summary.

1. Local summarises the long input (key facts + open issues only).
2. Send summary + question to the API.
3. The API judges; local fetches raw text again when needed.

Similar to 4, but different purpose: 4 is when local is down; 11 is
the everyday flow when local is alive.

### 12. Multi-model consensus (voting)

Important decisions go to three models, decided by majority. With
three-plus free APIs this is cheap, and the verdict is cleaner.

1. Ask Groq / NVIDIA / Cloudflare the same question.
2. The verifier (API) or a judgement model compares the answers.
3. Majority wins; on a split, take the answer with the strongest evidence.

Three times the calls, but the easiest way to raise decision quality
inside free limits.

### 13. Prompt caching for API repetition, local for heavy one-offs

Repeated-template work (same report format, same code skeleton) suits
the API's prompt cache — Groq does not count cached tokens against
rate limits. One-off heavy generation belongs on local.

- Repeated templates → API (cache hits)
- One-off long / bulk generation → local (no cap)

### 14. Let the API write the local benchmark exam

To compare local models and fine-tunes, you need the same exam every
time. The API writes it, local takes it, the API grades it (an
extension of 7).

1. Have the orchestrator write domain exam questions + answers.
2. Local takes the same questions.
3. The verifier grades and records the score change.

With a fixed exam, model swaps and fine-tunes can be compared by
numbers.

## Ground rules

- Stay inside free limits: RPM · TPM · RPD. Over them is 429; the
  gateway paces calls, but do not burst in parallel.
- Private data stays local: free API tiers may log prompts (see
  `MODEL_SPECS`). Private data goes to local / rented GPU.
- Rentals come empty every time: connect → install model → use. The
  triple queue keeps only the first success.
- Keys live only in `~/.config/opencode/<name>.key`. Never commit them.
