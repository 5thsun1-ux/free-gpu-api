# Gemini (free) — OpenCode provider

**English** | [한국어](GEMINI.ko.md)

Free-tier Gemini through Google's **OpenAI-compatible** endpoint.
Verified 2026-12-27: `/v1/models` HTTP 200, live chat HTTP 200 in 0.72 s
(`GEMINI_OPENCODE_OK`).

## Endpoint

| | |
|---|---|
| Base URL | `https://generativelanguage.googleapis.com/v1beta/openai` |
| Key | `~/.config/opencode/gemini.key` (referenced as `{file:~/.config/opencode/gemini.key}`) |
| Auth | `Authorization: Bearer <key>` |

## Models (recovery order)

The free tier assigns capacity opportunistically, so a model can answer
one minute and 429 the next. Probe in this order and use the first that
answers:

1. `gemini-flash-lite-latest` (alias `flash-lite`)
2. `gemini-2.5-flash`
3. `gemini-3.1-flash-lite`
4. `gemini-3.1-flash-lite-preview`
5. `gemini-3.5-flash-lite`

## Install

1. Get a key at <https://aistudio.google.com/app/api-keys>.
2. Save it to `~/.config/opencode/gemini.key`.
3. Run `tools/setup_gemini_provider.py` — it writes the provider, sets
   `model` to `gemini/flash-lite`, and probes the first model.
4. Or use the GUI: `tools/api_buttons.py` → 1 · 제미나이 → 연결 테스트 → 저장.

## Free-tier quota (429)

The free tier is **per-model, per-minute**:

| Model | Input-token limit |
|---|---|
| `gemini-3.5-flash-lite` | **250,000 input tokens/min** (`generate_content_free_tier_input_token_count`) |

On breach the API returns **429** with `Please retry in <s>s` — wait
that long (plus a second) and retry; do not hammer it. Rules of thumb:

- One prompt over the limit 429s immediately — long-context work belongs
  on Kaggle/Colab, not the free tier.
- Probe models **one at a time with spacing** (the setup script does
  this: 3 s between probes, 429 retry honoring the API's delay).
- Monitor usage: <https://aistudio.google.com/rate-limit> ·
  <https://aistudio.google.com/docs/rate-limits>

## Notes

- `tools/api_buttons.py` → **모델 연결 체크** probes all five models and
  picks the first live one (slow, uses free-tier quota — only when
  connection fails).
- Do not commit the key file. Backups of `opencode.json` are timestamped
  `*.bak-gemini-*`.
