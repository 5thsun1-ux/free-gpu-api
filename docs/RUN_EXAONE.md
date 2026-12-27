# Run — EXAONE (free)

**English** | [한국어](RUN_EXAONE.ko.md)

## 1. Get the key

Get a free key from the EXAONE docs / console:
<https://docs.exaone.ai/ko/docs/overview>.

## 2. Save the key

One line, no quotes:

```
~/.config/opencode/exaone.key
```

## 3. Connect

GUI: `tools/api_buttons.py` → 2 · 엑사원 → **연결 테스트** → **저장**.

The provider is `exaone`, base URL `https://api.exaone.ai/v1`, model
`k-exaone_v2.5` (the only model offered), key via
`{file:~/.config/opencode/exaone.key}`.

## 4. Verify

```powershell
$key = Get-Content "$env:USERPROFILE\.config\opencode\exaone.key" -Raw
curl.exe -s -m 30 "https://api.exaone.ai/v1/chat/completions" `
  -H "Authorization: Bearer $($key.Trim())" -H "Content-Type: application/json" `
  -d '{"model":"k-exaone_v2.5","messages":[{"role":"user","content":"Reply with exactly: EXAONE_OK"}],"max_tokens":16}'
```

Expect a JSON reply containing `EXAONE_OK`.

## Current status

The key previously stored returned **HTTP 401 `invalid api key`**
(2026-12-27). A fresh key is required; the GUI reports this as `FAIL`.
