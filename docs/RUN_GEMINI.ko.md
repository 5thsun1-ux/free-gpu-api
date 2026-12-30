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
.\.venv\Scripts\python.exe tools\setup_gemini_provider.py --probe
```

`gemini` 제공자(`baseURL` `https://generativelanguage.googleapis.com/v1beta/openai`,
키 `{file:~/.config/opencode/gemini.key}`)에 **무료 티어 10개 모델**을 쓰고,
기본 모델을 `gemini/gemini-3.5-flash-lite`로 지정한 뒤 채팅 모델을 하나씩
프로브합니다 (3초 간격, 429 재시도).

또는 GUI: `tools/api_buttons.py` → 1 · 제미나이 → **연결 테스트** → **저장**.

## 3. 검증

```powershell
$key = Get-Content "$env:USERPROFILE\.config\opencode\gemini.key" -Raw
curl.exe -s -m 30 "https://generativelanguage.googleapis.com/v1beta/openai/models" -H "Authorization: Bearer $($key.Trim())"
```

HTTP 200 + 10개 모델 이름이 모두 포함된 목록이 나와야 합니다.

## 4. OpenCode에서 사용

OpenCode를 다시 시작하고 `gemini` 제공자 아래 10개 모델 중 아무거나
고르세요 (예: `gemini/gemini-3.5-flash-lite`, `gemini/gemma-4-26b-a4b-it`,
`gemini/gemini-decision-2`, `gemini/gemini-transcribe-1`). 기본 모델이
429면 GUI의 **모델 연결 체크**가 채팅 모델을 순서대로 프로브해 처음
응답하는 모델을 고릅니다.

| 모델 | 입력 | 출력 | RPM | TPM | RPD |
|---|---|---|---|---|---|
| `gemma-4-26b-a4b-it` | text, image | text | 30 | 16,000 | 14,400 |
| `gemini-3.5-flash-lite` | text, image | text | 15 | 계정 연동 | 500 |
| `gemini-3.1-flash-lite` | text, image | text | 15 | 계정 연동 | 500 |
| `gemini-3.8-flash` | text, image | text | 5 | 250,000 | 20 |
| `gemini-3.6-flash` | text, image | text | 5 | 250,000 | 20 |
| `gemini-helium` | text, image | text | 5 | 250,000 | 20 |
| `gemini-4-hydrogen` | text, image | text | 5 | 250,000 | 20 |
| `gemini-decision-2` | text | text (판정/확률) | 200 | 50,000 | 10,000 |
| `gemini-decision-1` | text | text (판정/확률) | 200 | 50,000 | 10,000 |
| `gemini-transcribe-1` | audio | text (전사문) | 30 | 100,000 | 300 |

입력: 채팅 모델은 **text + image**, 판정 모델은 **text 전용**,
`gemini-transcribe-1`은 **audio 전용**. 출력은 전부 text입니다.

## 5. 쿼터 (429)

무료 등급 제한은 **모델별·분당·일일**입니다. 429면 API가 안내하는
`Please retry in <초>s`만큼 기다리고 재시도하세요. 프롬프트를 분당 예산
안에 넣고, 실패하면 모델을 바꿔 쓰세요.
사용량 확인: <https://aistudio.google.com/rate-limit>.
