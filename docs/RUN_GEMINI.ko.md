# 실행 — 제미나이 (무료)

**[English](RUN_GEMINI.md)** | 한국어

## 1. 키 발급

브라우저에서 <https://aistudio.google.com/app/api-keys>를 열어 키를 만들고, 한 줄로 저장:

```
~/.config/opencode/gemini.key
```

## 2. 연결 (자동)

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe tools\setup_gemini_provider.py
```

`gemini` 제공자(`baseURL` `https://generativelanguage.googleapis.com/v1beta/openai`,
키 `{file:~/.config/opencode/gemini.key}`)를 쓰고, 기본 모델을 `gemini/flash-lite`
(`gemini-flash-lite-latest`)로 지정한 뒤 프로브합니다.

또는 GUI: `tools/api_buttons.py` → 1 · 제미나이 → **연결 테스트** → **저장**.

## 3. 검증

```powershell
$key = Get-Content "$env:USERPROFILE\.config\opencode\gemini.key" -Raw
curl.exe -s -m 30 "https://generativelanguage.googleapis.com/v1beta/openai/models" -H "Authorization: Bearer $($key.Trim())"
```

HTTP 200 + 모델 목록이 나와야 합니다.

## 4. OpenCode에서 사용

OpenCode를 다시 시작하고 `gemini/flash-lite`를 고르세요. 실패하면 GUI의
**모델 연결 체크**가 5개 복구 모델(`gemini-flash-lite-latest` → `gemini-2.5-flash` →
`gemini-3.1-flash-lite` → `gemini-3.1-flash-lite-preview` → `gemini-3.5-flash-lite`)을
순서대로 프로브해 처음 응답하는 모델을 고릅니다.

## 5. 쿼터 (429)

무료 등급은 **`gemini-3.5-flash-lite` 분당 250,000 입력 토큰**(모델별)입니다.
429면 API가 안내하는 `Please retry in <초>s`만큼 기다리고 재시도하세요.
프롬프트를 분당 예산 안에 넣고, 실패하면 모델을 바꿔 쓰세요.
사용량 확인: <https://aistudio.google.com/rate-limit>.
