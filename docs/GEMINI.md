# Gemini (free) — OpenCode provider

**English** | [한국어](GEMINI.ko.md)

Free-tier Gemini through Google's **OpenAI-compatible** endpoint.
Verified 2026-12-31: `/v1/models` HTTP 200 (75 models total); tiny chat
probe (`ok`, max_tokens 16) confirmed 8 models answering.

## Endpoint

| | |
|---|---|
| Base URL | `https://generativelanguage.googleapis.com/v1beta/openai` |
| Key | `~/.config/opencode/gemini.key` (referenced as `{file:~/.config/opencode/gemini.key}`) |
| Auth | `Authorization: Bearer <key>` |

## Models (19 registered in OpenCode)

Alias = model ID: `gemini/<model name>`. Default:
`gemini/gemini-flash-lite-latest`.

Limits: **RPM** = requests/min, **TPM** = input tokens/min, **RPD** =
requests/day. They apply **per project** (a second API key shares the same
quota); **RPD resets at midnight Pacific**. Source: Decision/Transcribe rows
are from the official rate-limits page; the other rows are AI Studio
rate-limit readings (`https://aistudio.google.com/app/rate-limit`,
login-only). Specified limits are not guaranteed, preview/experimental models
are more restricted, and your own project page is the final word.

### Confirmed answering (probe 2026-12-31)

| Model | Input | Output | Context | RPM | TPM (in/min) | RPD | Probe | Notes |
|---|---|---|---|---|---|---|---|---|
| `gemini-flash-lite-latest` | text, image | text | 1M | 15 | 250,000 | 500 | 0.7 s OK | **default** |
| `gemini-3-flash-preview` | text, image | text | 1M | 5 | 250,000 | 20 | 1.0 s OK | fast; 20 RPD → test/fallback |
| `gemini-3.1-flash-lite` | text, image | text | 1M | 15 | 250,000 | 500 | 1.8 s OK | fast; good default alternate |
| `gemini-3.1-flash-lite-preview` | text, image | text | 1M | 15 | 250,000 | 500 | 1.7 s OK | also measured 12.3 s |
| `gemini-2.5-flash` | text, image | text | 1M | 5 | 250,000 | 20 | 4.6 s OK | also measured 1.4 s |
| `gemini-3.5-flash-lite` | text, image | text | 1M | 15 | 250,000 | 500 | 6.2 s OK | 500 RPD |
| `gemini-3.5-flash` | text, image | text | 1M | 5 | 250,000 | 20 | slow OK | 26.9 s; intermittent (empty/timeout on retest) |
| `gemma-4-31b-it` | text, image | text | 256K | 30 | 16,000 | 14,400 | 8.2 s OK | open weights; 14,400 RPD automation-friendly, but only 16K TPM |
| `gemini-3.7-flash` | text, image | text | 1M | 5* | 250,000* | 20* | 200 OK (2027-01-02) | * Flash-tier limits assumed |
| `gemini-4-helium` | text, image | text | 1M | 5* | 250,000* | 20* | 200 OK (2027-01-02) | * Flash-tier limits assumed; distinct from `gemini-helium` |
| `gemini-flash-latest` | text, image | text | 1M | 5* | 250,000* | 20* | 200 OK (2027-01-02) | * Flash-tier limits assumed; was 503 on 2026-12-31 |

### Registered but failed/not confirmed at probe time

Free-tier capacity is assigned per minute, so these can recover later.

| Model | Input | Output | Context | RPM | TPM (in/min) | RPD | Probe result |
|---|---|---|---|---|---|---|---|
| `gemini-3.6-flash` | text, image | text | 1M | 5 | 250,000 | 20 | HTTP 200 but slow/empty (25–31 s), later timeout |
| `gemma-4-26b-a4b-it` | text, image | text | 256K | 30 | 16,000 | 14,400 | 503 high demand |
| `gemini-3.8-flash` | text, image | text | 1M | 5 | 250,000 | 20 | 503 high demand |
| `gemini-helium` | text, image | text | 1M | 5 | 250,000 | 20 | 503 high demand |
| `gemini-4-hydrogen` | text, image | text | 1M | 5 | 250,000 | 20 | 503 high demand |
| `gemini-decision-2` | text | text (verdict/probability) | 262K | 200 | 50,000 | 10,000 | not chat-probed (classifier API) |
| `gemini-decision-1` | text | text (verdict/probability) | 262K | 200 | 50,000 | 10,000 | not chat-probed (classifier API) |
| `gemini-transcribe-1` | audio | text (transcript) | 1M | 30 | 100,000 | 300 | STT only, not chat-probed |

### Not available on the free tier (probed 2026-12-31)

- **404 no longer available to new users**: `gemini-2.5-flash-lite`,
  `gemini-2.5-pro`, `gemini-4-argon`
- **429 quota exceeded**: `gemini-3.1-pro-preview`,
  `gemini-3.1-pro-preview-customtools`, `gemini-4-carbon`, `gemini-4-neon`,
  `gemini-pro-latest`, `gemini-omni-1.1-flash`, `gemini-omni-1.2-flash`,
  `gemini-omni-flash-preview`
- **503 high demand on 2026-12-31** (recovered and probe-OK on 2027-01-02):
  `gemini-flash-latest`, `gemini-3.7-flash`

## Request rule — ask within the model's spec

**Call the API only as far as that model's RPM / TPM / RPD allow.** Do not
treat the free key as unlimited, and do not "spend" a model's daytime quota
on one experiment.

1. **Check the spec first.** Look up the model's RPM, TPM and RPD in the
   table above (or your project's AI Studio rate-limit page) before sending.
   One request must satisfy all three at once; exceeding any one returns 429.
2. **Count input tokens before sending.** If one request's input is larger
   than TPM (250K for Flash/Flash-Lite, 16K for Gemma 4, 50K for Decision,
   100K for Transcribe), split it, shorten the context, or move it to
   Kaggle/Colab/local. A single oversized prompt 429s immediately.
3. **Pick the model that fits the job and the budget.**
   - Automation / batch of many small calls → `gemma-4-31b-it` (30 RPM /
     14,400 RPD, but keep each request well under 16K TPM) or the Flash-Lite
     models (15 RPM / 500 RPD / 250K TPM).
   - 5 RPM / 20 RPD models (`gemini-3-flash-preview`, `gemini-2.5-flash`,
     `gemini-3.5-flash`, `gemini-3.6-flash`, `gemini-3.8-flash`,
     `gemini-helium`, `gemini-4-hydrogen`) → fallback, one-off tests, or a
     few hard requests; never background loops.
   - `gemini-decision-1/2` → classifications only; `gemini-transcribe-1` →
     audio transcripts only (they cannot be agent chat models).
4. **Pace requests.** Send one at a time with at least `60 / RPM` seconds
   between calls (≈4.4 s at 15 RPM, ≈13.2 s at 5 RPM, ≈2.2 s at 30 RPM).
   No parallel bursts, no tight retry loops.
5. **Respect 429.** Wait the API's `Please retry in <s>s` / `Retry-After`
   (plus ~1 s), retry once; if it 429s again, switch to the next model in
   the recovery order. Repeated 429s are a signal to queue or downshift,
   not to hammer.
6. **Keep requests small.** Short prompts, capped `max_tokens`, no probing
   when the connection works; do model checks only on failure.
7. **Code helpers.** `tools/setup_gemini_provider.py` exposes
   `FREE_TIER_LIMITS`, `free_tier_fits(model, input_tokens, per_minute,
   per_day)` and `free_tier_interval_s(model)`; the probe helpers and
   **모델 연결 체크** pace and retry using these limits.

## Probe method (모델 연결 체크)

Send a tiny chat request per model and use the ones that answer:

```
POST /chat/completions
{"model": "<id>", "messages": [{"role": "user", "content": "ok"}],
 "max_tokens": 16, "temperature": 0, "stream": false}
```

- Timeout 20–45 s (free tier can be slow: some models take 12–27 s).
- Response empty or exception → model unavailable at that moment.
- On **429** read `Please retry in <s>s` / `Retry-After`, wait that long,
  retry once.
- Probe one model at a time with spacing (the setup script: 3 s minimum,
  and at least `60/RPM` of the model just probed) — never fire all probes
  at once.
- Probe helper: `tools/probe_gemini_models.py` (candidate chat list,
  writes `gemini_probe_results.json`).

## Recovery order (끊김 복구)

Free-tier capacity is opportunistic, so a model can answer one minute and
429/503 the next. Recovery = *default → confirmed alternates → full list*:

1. Retry `gemini-flash-lite-latest` (default).
2. If it fails, walk the confirmed models in order:
   `gemini-3-flash-preview` → `gemini-3.1-flash-lite` →
   `gemini-3.1-flash-lite-preview` → `gemini-2.5-flash` →
   `gemini-3.5-flash-lite` → `gemini-3.5-flash` → `gemma-4-31b-it`.
   Switch to the first that answers.
3. Still nothing → fetch `/v1/models` and probe all candidates, switch to
   the first that answers.
4. All failed → check the key / free-tier capacity and run the manual
   model check. Do recovery in the background and treat empty responses as
   failures.

## Install

1. Get a key at <https://aistudio.google.com/app/api-keys>.
2. Save it to `~/.config/opencode/gemini.key`.
3. Run `tools/setup_gemini_provider.py --probe` — writes the provider with
   all 16 models, sets the default to `gemini/gemini-flash-lite-latest`,
   and probes chat models one at a time.
4. Or GUI: `tools/api_buttons.py` → 1 · 제미나이 → **연결 테스트** → **저장**.
5. Restart OpenCode to pick up the model list.

## Free-tier quota (429)

Limits are **per-model, per-minute and per-day** (see the table). On breach
the API returns **429** with `Please retry in <s>s` — wait that long (plus
a second) and retry; do not hammer it.

- One prompt over TPM 429s immediately — long-context work belongs on
  Kaggle/Colab, not the free tier.
- 5-RPM / 20-RPD models are for tests and fallbacks, not automation.
- `gemma-4-31b-it` (14,400 RPD, 30 RPM) is the automation-friendly one,
  but keep each request under 16K input tokens per minute.
- Monitor usage: <https://aistudio.google.com/rate-limit> ·
  <https://ai.google.dev/gemini-api/docs/rate-limits>

## Notes

- Do not commit the key file. Backups of `opencode.json` are timestamped
  `*.bak-gemini-*`.
- `tools/api_buttons.py` → **모델 연결 체크** probes the confirmed chat
  models one at a time and picks the first live one (slow, uses free-tier
  quota — only when connection fails).
