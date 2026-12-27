# 실행 — 엑사원 (무료)

**[English](RUN_EXAONE.md)** | 한국어

## 1. 키 발급

<https://docs.exaone.ai/ko/docs/overview>에서 무료 키 발급.

## 2. 키 저장

한 줄, 따옴표 없이:

```
~/.config/opencode/exaone.key
```

## 3. 연결

GUI: `tools/api_buttons.py` → 2 · 엑사원 → **연결 테스트** → **저장**.

제공자는 `exaone`, 베이스 URL `https://api.exaone.ai/v1`, 모델 `k-exaone_v2.5`
(제공 모델은 딱 하나), 키는 `{file:~/.config/opencode/exaone.key}`.

## 4. 검증

```powershell
$key = Get-Content "$env:USERPROFILE\.config\opencode\exaone.key" -Raw
curl.exe -s -m 30 "https://api.exaone.ai/v1/chat/completions" `
  -H "Authorization: Bearer $($key.Trim())" -H "Content-Type: application/json" `
  -d '{"model":"k-exaone_v2.5","messages":[{"role":"user","content":"Reply with exactly: EXAONE_OK"}],"max_tokens":16}'
```

`EXAONE_OK`가 든 JSON 응답이 나와야 합니다.

## 현재 상태

저장된 키는 **HTTP 401 `invalid api key`**를 반환합니다(2026-12-27). 새 키가 필요합니다.
