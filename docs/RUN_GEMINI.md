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
.\.venv\Scripts\python.exe tools\setup_gemini_provider.py
```

This writes the `gemini` provider (`baseURL`
`https://generativelanguage.googleapis.com/v1beta/openai`, key via
`{file:~/.config/opencode/gemini.key}`), sets the default model to
`gemini/flash-lite` (`gemini-flash-lite-latest`), and probes it.

Or GUI: `tools/api_buttons.py` → 1 · 제미나이 → **연결 테스트** → **저장**.

## 3. Verify

```powershell
$key = Get-Content "$env:USERPROFILE\.config\opencode\gemini.key" -Raw
curl.exe -s -m 30 "https://generativelanguage.googleapis.com/v1beta/openai/models" -H "Authorization: Bearer $($key.Trim())"
```

Expect HTTP 200 with a model list.

## 4. Use in OpenCode

Restart OpenCode and pick `gemini/flash-lite`. If it fails, use the
GUI's **모델 연결 체크** — it probes the five recovery models in order
(`gemini-flash-lite-latest` → `gemini-2.5-flash` →
`gemini-3.1-flash-lite` → `gemini-3.1-flash-lite-preview` →
`gemini-3.5-flash-lite`) and picks the first live one.

## 5. Quota (429)

Free tier is **250,000 input tokens/min for `gemini-3.5-flash-lite`**
(per model). On 429, wait the API's `Please retry in <s>s` and retry;
keep prompts under the per-minute budget and switch models on failure.
Monitor: <https://aistudio.google.com/rate-limit>.
