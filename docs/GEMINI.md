# Gemini (free) — OpenCode provider

**English** | [한국어](GEMINI.ko.md)

Free-tier Gemini through Google's **OpenAI-compatible** endpoint.
Verified 2026-12-30: Google now lists **10 free-tier models** for this
provider; `/v1/models` HTTP 200 (75 models total, all 10 present), live
probe of `gemini-3.5-flash-lite` HTTP 200.

## Endpoint

| | |
|---|---|
| Base URL | `https://generativelanguage.googleapis.com/v1beta/openai` |
| Key | `~/.config/opencode/gemini.key` (referenced as `{file:~/.config/opencode/gemini.key}`) |
| Auth | `Authorization: Bearer <key>` |

## Models (10 free-tier models)

Aliases in `opencode.json` equal the model IDs: `gemini/<model name>`.

| Model | Input | Output | RPM | TPM (input) | RPD | Kind / use |
|---|---|---|---|---|---|---|
| `gemma-4-26b-a4b-it` | text, image | text | 30 | 16,000 | 14,400 | open-weights chat (good for automation) |
| `gemini-3.5-flash-lite` | text, image | text | 15 | account-linked | 500 | fast light flash (default) |
| `gemini-3.1-flash-lite` | text, image | text | 15 | account-linked | 500 | previous-gen light flash |
| `gemini-3.8-flash` | text, image | text | 5 | 250,000 | 20 | latest high-performance flash (testing) |
| `gemini-3.6-flash` | text, image | text | 5 | 250,000 | 20 | high-performance flash (testing) |
| `gemini-helium` | text, image | text | 5 | 250,000 | 20 | experimental light flash |
| `gemini-4-hydrogen` | text, image | text | 5 | 250,000 | 20 | next-gen light flash |
| `gemini-decision-2` | text | text (verdict/probability) | 200 | 50,000 | 10,000 | fast classifier / probability (Decisions API) |
| `gemini-decision-1` | text | text (verdict/probability) | 200 | 50,000 | 10,000 | previous-gen classifier / probability |
| `gemini-transcribe-1` | audio | text (transcript) | 30 | 100,000 | 300 | speech-to-text (STT) |

**Input summary:** 7 chat models take **text + image** (send an image as
an `image_url` data URI in the chat message); the 2 decision models take
**text only** (no tools, no reasoning); `gemini-transcribe-1` takes
**audio only** (wav/mp3/ogg upload) and returns text. All output is text.

The per-minute/per-day numbers are free-tier defaults; actual values can
vary by account/project/region. Exact live limits: AI Studio → Rate Limit
page with **All models** enabled.

Capability shape written to `opencode.json`:
- chat models (`gemma-4-26b-a4b-it`, flash-lite, flash, helium, hydrogen):
  `text` + `image` input, tools, reasoning.
- `gemini-decision-1/2`: `text` input, no tools, no reasoning.
- `gemini-transcribe-1`: `audio` input, `text` output, no tools.

## Recovery / probe order

Probe chat models in the order above and use the first that answers.
`gemini-3.5-flash-lite` is the default; if it 429s, the script steps down
to `gemini-3.1-flash-lite` → `gemma-4-26b-a4b-it` → `gemini-3.8-flash`
→ `gemini-3.6-flash` → `gemini-helium` → `gemini-4-hydrogen`.
Decision/transcribe models are registered but not probed as chat.

## Install

1. Get a key at <https://aistudio.google.com/app/api-keys>.
2. Save it to `~/.config/opencode/gemini.key`.
3. Run `tools/setup_gemini_provider.py --probe` — it writes the provider
   with all 10 models, sets the default to `gemini/gemini-3.5-flash-lite`,
   and probes chat models one at a time (3 s spacing, 429 retry honoring
   `Please retry in <s>s` / `Retry-After`).
4. Or use the GUI: `tools/api_buttons.py` → 1 · 제미나이 → 연결 테스트 → 저장.
5. Restart OpenCode to pick up the new model list.

## Free-tier quota (429)

Limits are **per-model, per-minute and per-day** (see table above). On
breach the API returns **429** with `Please retry in <s>s` — wait that
long (plus a second) and retry; do not hammer it. Rules of thumb:

- One prompt over TPM 429s immediately — long-context work belongs on
  Kaggle/Colab, not the free tier.
- 5-RPM models (`gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-helium`,
  `gemini-4-hydrogen`) have only 20 RPD — for testing, not automation.
- `gemma-4-26b-a4b-it` (14,400 RPD) and `gemini-decision-2` (10,000 RPD)
  are the automation-friendly ones.
- Probe models **one at a time with spacing**.
- Monitor usage: <https://aistudio.google.com/rate-limit> ·
  <https://aistudio.google.com/docs/rate-limits>

## Notes

- Do not commit the key file. Backups of `opencode.json` are timestamped
  `*.bak-gemini-*`.
- `tools/api_buttons.py` → **모델 연결 체크** probes the chat models and
  picks the first live one (slow, uses free-tier quota — only when
  connection fails).
