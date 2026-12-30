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
`{file:~/.config/opencode/gemini.key}`) with the **10 free-tier models**,
sets the default model to `gemini/gemini-3.5-flash-lite`, and probes the
chat models one at a time (3 s spacing, 429 retry).

Or GUI: `tools/api_buttons.py` → 1 · 제미나이 → **연결 테스트** → **저장**.

## 3. Verify

```powershell
$key = Get-Content "$env:USERPROFILE\.config\opencode\gemini.key" -Raw
curl.exe -s -m 30 "https://generativelanguage.googleapis.com/v1beta/openai/models" -H "Authorization: Bearer $($key.Trim())"
```

Expect HTTP 200 with a model list containing all 10 names.

## 4. Use in OpenCode

Restart OpenCode, then pick any of the 10 models under the `gemini`
provider (e.g. `gemini/gemini-3.5-flash-lite`, `gemini/gemma-4-26b-a4b-it`,
`gemini/gemini-decision-2`, `gemini/gemini-transcribe-1`). If the default
429s, use the GUI's **모델 연결 체크** — it probes the chat models in
order and picks the first live one.

| Model | Input | Output | RPM | TPM | RPD |
|---|---|---|---|---|---|
| `gemma-4-26b-a4b-it` | text, image | text | 30 | 16,000 | 14,400 |
| `gemini-3.5-flash-lite` | text, image | text | 15 | account-linked | 500 |
| `gemini-3.1-flash-lite` | text, image | text | 15 | account-linked | 500 |
| `gemini-3.8-flash` | text, image | text | 5 | 250,000 | 20 |
| `gemini-3.6-flash` | text, image | text | 5 | 250,000 | 20 |
| `gemini-helium` | text, image | text | 5 | 250,000 | 20 |
| `gemini-4-hydrogen` | text, image | text | 5 | 250,000 | 20 |
| `gemini-decision-2` | text | text (verdict/probability) | 200 | 50,000 | 10,000 |
| `gemini-decision-1` | text | text (verdict/probability) | 200 | 50,000 | 10,000 |
| `gemini-transcribe-1` | audio | text (transcript) | 30 | 100,000 | 300 |

Input: chat models take **text + image**; decision models **text only**;
`gemini-transcribe-1` **audio only**. Output is text for all.

## 5. Quota (429)

Free tier limits are **per model, per minute and per day**. On 429, wait
the API's `Please retry in <s>s` and retry; keep prompts under the
per-minute budget and switch models on failure. Monitor:
<https://aistudio.google.com/rate-limit>.
