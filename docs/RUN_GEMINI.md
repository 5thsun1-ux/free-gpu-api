# Run — Gemini (free)

**English** | [한국어](RUN_GEMINI.ko.md)

## 1. Get the key

Open <https://aistudio.google.com/app/api-keys> in a browser, create a
key, and save it (one line, no quotes) to:

```
~/.config/opencode/gemini.key
```

## 2. Connect (automated)

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe tools\setup_gemini_provider.py --probe
```

This writes the `gemini` provider (`baseURL`
`https://generativelanguage.googleapis.com/v1beta/openai`, key via
`{file:~/.config/opencode/gemini.key}`) with **19 models**, sets the
default model to `gemini/gemini-flash-lite-latest`, and probes the chat
models one at a time (minimum 3 s spacing and at least `60/RPM` of the
model just probed, 429 retry).

Or GUI: `tools/api_buttons.py` → 1 · 제미나이 → **연결 테스트** → **저장**.

## 3. Verify / probe models

```powershell
# list models
$key = Get-Content "$env:USERPROFILE\.config\opencode\gemini.key" -Raw
curl.exe -s -m 30 "https://generativelanguage.googleapis.com/v1beta/openai/models" -H "Authorization: Bearer $($key.Trim())"

# probe each candidate chat model ("ok", max_tokens 16, timeout 45 s)
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe tools\probe_gemini_models.py --timeout 45 --spacing 2
```

Probe result 2026-12-31 plus free-tier spec (RPM / input TPM / RPD; per
project, RPD resets at midnight Pacific; limits not guaranteed and
preview/experimental models are tighter):

| Model | Input | Output | Context | RPM | TPM (in/min) | RPD | Result |
|---|---|---|---|---|---|---|---|
| `gemini-flash-lite-latest` (**default**) | text, image | text | 1M | 15 | 250,000 | 500 | 0.7 s OK |
| `gemini-3-flash-preview` | text, image | text | 1M | 5 | 250,000 | 20 | 1.0 s OK |
| `gemini-3.1-flash-lite` | text, image | text | 1M | 15 | 250,000 | 500 | 1.8 s OK |
| `gemini-3.1-flash-lite-preview` | text, image | text | 1M | 15 | 250,000 | 500 | 1.7 s OK (also 12.3 s) |
| `gemini-2.5-flash` | text, image | text | 1M | 5 | 250,000 | 20 | 4.6 s OK (also 1.4 s) |
| `gemini-3.5-flash-lite` | text, image | text | 1M | 15 | 250,000 | 500 | 6.2 s OK |
| `gemini-3.5-flash` | text, image | text | 1M | 5 | 250,000 | 20 | slow OK (26.9 s; intermittent) |
| `gemma-4-31b-it` | text, image | text | 256K | 30 | 16,000 | 14,400 | 8.2 s OK |
| `gemini-3.6-flash` | text, image | text | 1M | 5 | 250,000 | 20 | 200 but slow/empty, later timeout |
| `gemma-4-26b-a4b-it` | text, image | text | 256K | 30 | 16,000 | 14,400 | 503 high demand |
| `gemini-3.8-flash` | text, image | text | 1M | 5 | 250,000 | 20 | 503 high demand |
| `gemini-helium` | text, image | text | 1M | 5 | 250,000 | 20 | 503 high demand |
| `gemini-4-hydrogen` | text, image | text | 1M | 5 | 250,000 | 20 | 503 high demand |
| `gemini-decision-2` | text | text (verdict/probability) | 262K | 200 | 50,000 | 10,000 | not chat-probed |
| `gemini-decision-1` | text | text (verdict/probability) | 262K | 200 | 50,000 | 10,000 | not chat-probed |
| `gemini-transcribe-1` | audio | text (transcript) | 1M | 30 | 100,000 | 300 | STT only |

Not on the free tier (2026-12-31): 404 `gemini-2.5-flash-lite`,
`gemini-2.5-pro`, `gemini-4-argon`; 429 `gemini-3.1-pro-preview`,
`gemini-3.1-pro-preview-customtools`, `gemini-4-carbon`, `gemini-4-neon`,
`gemini-pro-latest`, `gemini-omni-1.1-flash`, `gemini-omni-1.2-flash`,
`gemini-omni-flash-preview`; 503 `gemini-flash-latest`, `gemini-3.7-flash`.

## 4. Use in OpenCode

Restart OpenCode, then pick any of the 19 models under the `gemini`
provider (e.g. `gemini/gemini-flash-lite-latest`,
`gemini/gemini-3-flash-preview`, `gemini/gemini-3.1-flash-lite`,
`gemini/gemma-4-31b-it`). Input: chat models take **text + image**;
decision models **text only**; `gemini-transcribe-1` **audio only**;
output is text for all.

If the default fails (429/503/empty response), recover in order:
`gemini-flash-lite-latest` → `gemini-3-flash-preview` →
`gemini-3.1-flash-lite` → `gemini-3.1-flash-lite-preview` →
`gemini-2.5-flash` → `gemini-3.5-flash-lite` → `gemini-3.5-flash` →
`gemma-4-31b-it`, then `/v1/models` full sweep. Switch to the first model
that answers.

## 5. Request rule — ask within the model's spec

**Only call the API as far as the model's RPM / TPM / RPD allow** (see the
table; per project, not per key; RPD resets at midnight Pacific):

1. Check the model's RPM / TPM / RPD before sending; all three apply.
2. Count input tokens first. If one request exceeds TPM (250K Flash /
   Flash-Lite, 16K Gemma 4, 50K Decision, 100K Transcribe), split it,
   shorten the context, or move it to Kaggle / Colab / local.
3. Choose by job and budget: automation → `gemma-4-31b-it` (30 RPM /
   14,400 RPD, keep inputs small) or Flash-Lite (15 RPM / 500 RPD); the
   5 RPM / 20 RPD models are for tests and fallbacks only; Decision =
   classification, Transcribe = audio only.
4. Pace calls: one at a time, at least `60 / RPM` seconds apart (≈4.4 s at
   15 RPM, ≈13.2 s at 5 RPM, ≈2.2 s at 30 RPM). No parallel bursts.
5. On 429 wait `Please retry in <s>s` / `Retry-After` (+1 s), retry once,
   then switch model. Keep prompts short and `max_tokens` capped.
6. Helpers: `free_tier_fits()` and `free_tier_interval_s()` in
   `tools/setup_gemini_provider.py`; **모델 연결 체크** follows the same
   spacing and retry rule.

## 6. Quota (429)

Free tier limits are **per model, per minute and per day**; capacity is
assigned opportunistically so models come and go. On 429, wait the API's
`Please retry in <s>s` and retry; keep prompts under the per-minute
budget and switch models on failure. Monitor:
<https://aistudio.google.com/rate-limit>.
