# Gemini (free) — OpenCode provider

**English** | [한국어](GEMINI.ko.md)

Free-tier Gemini through Google's **OpenAI-compatible** endpoint.
Verified 2026-12-31: `/v1/models` HTTP 200 (75 models total); tiny chat
probe (`ok`, max_tokens 16) confirmed 7 models answering fast + 1 slow.

## Endpoint

| | |
|---|---|
| Base URL | `https://generativelanguage.googleapis.com/v1beta/openai` |
| Key | `~/.config/opencode/gemini.key` (referenced as `{file:~/.config/opencode/gemini.key}`) |
| Auth | `Authorization: Bearer <key>` |

## Models (16 registered in OpenCode)

Alias = model ID: `gemini/<model name>`. Default:
`gemini/gemini-flash-lite-latest`.

### Confirmed answering (probe 2026-12-31)

| Model | Input | Output | Probe | Notes |
|---|---|---|---|---|
| `gemini-flash-lite-latest` | text, image | text | 0.7 s OK | **default** |
| `gemini-3-flash-preview` | text, image | text | 1.0 s OK | fast |
| `gemini-3.1-flash-lite` | text, image | text | 1.8 s OK | fast; 15 RPM / 500 RPD |
| `gemini-3.1-flash-lite-preview` | text, image | text | 1.7 s OK | also measured 12.3 s |
| `gemini-2.5-flash` | text, image | text | 4.6 s OK | also measured 1.4 s |
| `gemini-3.5-flash-lite` | text, image | text | 6.2 s OK | 15 RPM / 500 RPD |
| `gemma-4-31b-it` | text, image | text | 8.2 s OK | open weights |
| `gemini-3.5-flash` | text, image | text | slow OK | 26.9 s; intermittent (empty/timeout on retest) |

### Registered but failed/not confirmed at probe time

Free-tier capacity is assigned per minute, so these can recover later.

| Model | Input | Output | Probe result |
|---|---|---|---|
| `gemini-3.6-flash` | text, image | text | HTTP 200 but slow/empty (25–31 s), later timeout |
| `gemma-4-26b-a4b-it` | text, image | text | 503 high demand (30 RPM / 16K TPM / 14,400 RPD) |
| `gemini-3.8-flash` | text, image | text | 503 high demand (5 RPM / 250K TPM / 20 RPD) |
| `gemini-helium` | text, image | text | 503 high demand (5 RPM / 250K TPM / 20 RPD) |
| `gemini-4-hydrogen` | text, image | text | 503 high demand (5 RPM / 250K TPM / 20 RPD) |
| `gemini-decision-2` | text | text (verdict/probability) | not chat-probed (200 RPM / 50K TPM / 10,000 RPD) |
| `gemini-decision-1` | text | text (verdict/probability) | not chat-probed (200 RPM / 50K TPM / 10,000 RPD) |
| `gemini-transcribe-1` | audio | text (transcript) | STT only, not chat-probed (30 RPM / 100K TPM / 300 RPD) |

### Not available on the free tier (probed 2026-12-31)

- **404 no longer available to new users**: `gemini-2.5-flash-lite`,
  `gemini-2.5-pro`, `gemini-4-argon`
- **429 quota exceeded**: `gemini-3.1-pro-preview`,
  `gemini-3.1-pro-preview-customtools`, `gemini-4-carbon`, `gemini-4-neon`,
  `gemini-pro-latest`, `gemini-omni-1.1-flash`, `gemini-omni-1.2-flash`,
  `gemini-omni-flash-preview`
- **503 high demand**: `gemini-flash-latest`, `gemini-3.7-flash` (timeout
  on retest)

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
- Probe one model at a time with spacing (the setup script: 3 s) — never
  fire all probes at once.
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
   model check. Do recovery in the background and ignore empty responses.

## Install

1. Get a key at <https://aistudio.google.com/app/api-keys>.
2. Save it to `~/.config/opencode/gemini.key`.
3. Run `tools/setup_gemini_provider.py --probe` — writes the provider with
   all 16 models, sets the default to `gemini/gemini-flash-lite-latest`,
   and probes chat models one at a time.
4. Or GUI: `tools/api_buttons.py` → 1 · 제미나이 → 연결 테스트 → 저장.
5. Restart OpenCode to pick up the model list.

## Free-tier quota (429)

Limits are **per-model, per-minute and per-day** (see the notes column).
On breach the API returns **429** with `Please retry in <s>s` — wait that
long (plus a second) and retry; do not hammer it.

- One prompt over TPM 429s immediately — long-context work belongs on
  Kaggle/Colab, not the free tier.
- 5-RPM models (`gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-helium`,
  `gemini-4-hydrogen`) have only 20 RPD — for testing, not automation.
- `gemma-4-26b-a4b-it` (14,400 RPD) and `gemini-decision-2` (10,000 RPD)
  are the automation-friendly ones.
- Monitor usage: <https://aistudio.google.com/rate-limit> ·
  <https://aistudio.google.com/docs/rate-limits>

## Notes

- Do not commit the key file. Backups of `opencode.json` are timestamped
  `*.bak-gemini-*`.
- `tools/api_buttons.py` → **모델 연결 체크** probes the chat models and
  picks the first live one (slow, uses free-tier quota — only when
  connection fails).
