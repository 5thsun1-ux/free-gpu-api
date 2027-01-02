# Free API model specs (verified live, 2027-01-02)

**English** | [한국어](MODEL_SPECS.ko.md)

Only models that answered a real chat probe with a real key are listed.
Limits are from official docs / gateway settings and change often.

Legend: `—` = not published · `*` = Flash-tier pattern estimate ·
`config` = registered value in OpenCode `opencode.json` (live API omits context).

## Google Gemini (free tier, 19)

Input: text+image · Output: text (decision models are judgement-only)

| Model | Context | Max output | RPM | TPM | RPD |
|---|---|---|---|---|---|
| gemini-flash-lite-latest | 1,048,576 | 65,536 | 15 | 250,000 | 500 |
| gemini-3.1-flash-lite | 1,048,576 | 65,536 | 15 | 250,000 | 500 |
| gemini-3.1-flash-lite-preview | 1,048,576 | 65,536 | 15 | 250,000 | 500 |
| gemini-3.5-flash-lite | 1,048,576 | 65,536 | 15 | 250,000 | 500 |
| gemini-3-flash-preview | 1,048,576 | 65,536 | 5 | 250,000 | 20 |
| gemini-2.5-flash | 1,048,576 | 65,536 | 5 | 250,000 | 20 |
| gemini-3.5-flash | 1,048,576 | 65,536 | 5 | 250,000 | 20 |
| gemini-3.6-flash | 1,048,576 | 65,536 | 5 | 250,000 | 20 |
| gemini-3.8-flash | 1,048,576 | 65,536 | 5 | 250,000 | 20 |
| gemini-helium | 1,048,576 | 65,536 | 5 | 250,000 | 20 |
| gemini-4-hydrogen | 1,048,576 | 65,536 | 5 | 250,000 | 20 |
| gemini-3.7-flash | 262,144 | 32,768 | 5* | 250,000* | 20* |
| gemini-4-helium | 262,144 | 32,768 | 5* | 250,000* | 20* |
| gemini-flash-latest | 262,144 | 32,768 | 5* | 250,000* | 20* |
| gemma-4-31b-it | 1,048,576 | 65,536 | 30 | 16,000 | 14,400 |
| gemma-4-26b-a4b-it | 1,048,576 | 65,536 | 30 | 16,000 | 14,400 |
| gemini-decision-1 / -2 | 1,048,576 | 8,192 | — | — | — (chat API unsupported, 404 confirmed) |
| gemini-transcribe-1 | 1,048,576 | 65,536 | — | — | — (audio only, tool layer) |

## Groq (free, 5)

Input: text · Output: text. **Free Plan** limits (ping-verified 2027-01-02:
all models HTTP 200, response header `x-ratelimit-limit-requests` = RPD 100).
The per-1M prices in `docs/models` are the **paid Developer Plan**.

| Model | Context | Max output | RPM | TPM | RPD |
|---|---|---|---|---|---|
| openai/gpt-oss-120b | 131,072 | 32,768 | 10 | 8,000 | 100 |
| openai/gpt-oss-20b | 131,072 | 32,768 | 10 | 8,000 | 100 |
| qwen/qwen3.8-27b | 131,072 | 32,768 | 10 | 8,000 | 100 |
| openai/gpt-oss-safeguard-20b | 131,072 | 32,768 | 3 | 2,000 | 100 |
| allam-2-7b | 4,096 | 4,096 | 10* | 6,000 | 100 |

(See the media/guard table below for Whisper, Orpheus and Prompt Guard.)

### Groq Free Plan media / guard (non-chat)

| Model | Kind | Context | RPM | TPM | RPD | Note |
|---|---|---|---|---|---|---|
| canopylabs/orpheus-v1-english | TTS | 4,000 | 10 | 1,200 | 100 | Needs terms acceptance in console playground (400 confirmed) |
| canopylabs/orpheus-arabic-saudi | TTS | 4,000 | 10 | 1,200 | 100 | Same as above |
| meta-llama/llama-prompt-guard-2-22m | Prompt guard | 512 | 10 | 15,000 | 100 | Responds via chat endpoint (verified) |
| meta-llama/llama-prompt-guard-2-86m | Prompt guard | 512 | 10 | 15,000 | 100 | Same as above |
| whisper-large-v3 | STT | — | 10 | — | 100 | ASH 1.8K / ASD 7.2K |
| whisper-large-v3-turbo | STT | — | 10 | — | 100 | ASH 1.8K / ASD 7.2K, ping 200 verified |

## NVIDIA NIM (free developer, 12)

Input: text (VL = text+image) · Output: text

| Model | Context | Max output | RPM | TPM | RPD |
|---|---|---|---|---|---|
| nvidia/nemotron-3.5-lightning-30b-a3b | 262,144 (config) | 32,768 | 40 | — | 10,000 |
| nvidia/nemotron-3.5-super-vl-120b-a12b (VL) | 262,144 (config) | 32,768 | 40 | — | 10,000 |
| nvidia/nemotron-3-ultra-550b-a55b | 262,144 (config) | 32,768 | 40 | — | 10,000 |
| qwen/qwen4-35b-a3b (VL) | 1,048,576 | 32,768 | 40 | — | 10,000 |
| thinkingmachines/inkling-2-mini | 262,144 (config) | 32,768 | 40 | — | 10,000 |
| thinkingmachines/inkling-2-small | 262,144 (config) | 32,768 | 40 | — | 10,000 |
| google/gemma-3-12b-it (VL) | 131,072 | 32,768 | 40 | — | 10,000 |
| z-ai/glm-5.3-flash | 131,072 | 32,768 | 40 | — | 10,000 |
| minimaxai/minimax-m3.1-flash | 131,072 | 32,768 | 40 | — | 10,000 |
| stepfun-ai/step-5-preview | 131,072 | 32,768 | 40 | — | 10,000 |
| poolside/laguna-xs-2.1 | 262,144 (config) | 32,768 | 40 | — | 10,000 |
| nvidia/nemotron-3-nano-omni-30b-a3b-reasoning | 262,144 (config) | 32,768 | 40 | — | 10,000 |

(Embedding, guard, decision and translation models excluded. Prototyping only.)

Of all 33 `/models` entries: 12 chat-verified, 3 unresponsive (180s timeout ×2:
`moonshotai/kimi-k3.1-pro`, `nvidia/nemotron-3.5-bolt-e4b`,
`nvidia/riva-translate-4b-instruct-v2`), 3 dead (404/400), 15 non-chat
specialists. build.nvidia.com's "Free Endpoint" count (28) includes
site-only microservices (e.g. cosmos3-nano, rfd4-proteina, Studio Voice)
absent from `/models`.

## OpenRouter (:free, 14 + router)

Input/output, context and max output are live `/models` measurements.
All `:free` models share the same limits.

| Model | Input | Context | Max output | RPM | TPM | RPD |
|---|---|---|---|---|---|---|
| openrouter/free (router) | text+image | 200,000 | — | 20 | — | 50 (1,000 after $10+ bought) |
| google/gemma-4-31b-it:free | text+image+video | 262,144 | 32,768 | 20 | — | 50 |
| google/gemma-4-26b-a4b-it:free | text+image+video | 262,144 | 32,768 | 20 | — | 50 |
| nvidia/nemotron-3.5-lightning:free | text | 1,000,000 | 65,536 | 20 | — | 50 |
| nvidia/nemotron-3-ultra-550b-a55b:free | text | 1,000,000 | 65,536 | 20 | — | 50 |
| nvidia/nemotron-3.5-super-vl:free | text+image+video | 1,000,000 | 131,072 | 20 | — | 50 |
| nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free | text+image+audio+video | 256,000 | 65,536 | 20 | — | 50 |
| z-ai/glm-5.3:free | text | 1,048,576 | 943,718 | 20 | — | 50 |
| ~z-ai/glm-latest:free | text | 1,048,576 | 943,718 | 20 | — | 50 |
| recursive/flint-v1.1:free | text | 262,144 | 235,929 | 20 | — | 50 |
| ~recursive/flint-latest:free | text | 262,144 | 235,929 | 20 | — | 50 |
| prime-intellect/intellect-4:free | text | 1,048,576 | 131,072 | 20 | — | 50 |
| liquid/lfm-3-1.7b:free | text | 262,144 | 8,192 | 20 | — | 50 |
| particle-ai/particle-1:free | text+image | 1,048,576 | 943,718 | 20 | — | 50 |

(Tool-only `scaledown/toolcall:free` excluded. Free models may retain/train without ZDR.)

Decision models (non-chat, use `/api/v1/decisions` — ping 200 verified):
`perplexity/pplx-decider-v1.3:free`, `perplexity/pplx-decider-flash-v1.3:free`,
`respan/span-01-lite:free`. They are buttons in the dashboard worker decision column.

## Cloudflare Workers AI (free allocation, 2 registered)

Input: text+image · Output: text. Shared limit: **10,000 Neurons/day**
(00:00 UTC reset; RPM/TPM/RPD not published). Paid catalog models return 402.

| Model | Context | Max output | RPM | TPM | RPD |
|---|---|---|---|---|---|
| @cf/openai/gpt-oss-120b | 131,072 | 32,768 | — | — | Neurons 10,000/day (shared) |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | 131,072 | 32,768 | — | — | Neurons 10,000/day (shared) |

## EXAONE (free, 1)

| Model | Context | Max output | RPM | TPM | RPD |
|---|---|---|---|---|---|
| k-exaone_v2.5 | 131,072 (config) | 32,768 | — | — | — |

## Notes

- The gateway caps `max_tokens` on calls, so the max output above is a ceiling,
  not the usual request size.
- NVIDIA `/models` omits context for most models, so config values were used;
  only `qwen/qwen4-35b-a3b` reported 1,048,576 live.
- Limits change often. On persistent 429s, check the provider's official
  rate-limits page first.
