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
키 `{file:~/.config/opencode/gemini.key}`)에 **16개 모델**을 쓰고, 기본
모델을 `gemini/gemini-flash-lite-latest`로 지정한 뒤 채팅 모델을 하나씩
확인합니다 (3초 간격, 429 재시도).

또는 GUI: `tools/api_buttons.py` → 1 · 제미나이 → **연결 테스트** → **저장**.

## 3. 검증 / 모델 확인

```powershell
# 모델 목록
$key = Get-Content "$env:USERPROFILE\.config\opencode\gemini.key" -Raw
curl.exe -s -m 30 "https://generativelanguage.googleapis.com/v1beta/openai/models" -H "Authorization: Bearer $($key.Trim())"

# 후보 채팅 모델별 확인 요청 ("ok", max_tokens 16, 타임아웃 45초)
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe tools\probe_gemini_models.py --timeout 45 --spacing 2
```

2026-12-31 확인 요청 결과:

| 모델 | 입력 | 출력 | 결과 |
|---|---|---|---|
| `gemini-flash-lite-latest` (**기본**) | text, image | text | 0.7초 OK |
| `gemini-3-flash-preview` | text, image | text | 1.0초 OK |
| `gemini-3.1-flash-lite` | text, image | text | 1.8초 OK |
| `gemini-3.1-flash-lite-preview` | text, image | text | 1.7초 OK (12.3초 측정값도) |
| `gemini-2.5-flash` | text, image | text | 4.6초 OK (1.4초 측정값도) |
| `gemini-3.5-flash-lite` | text, image | text | 6.2초 OK |
| `gemma-4-31b-it` | text, image | text | 8.2초 OK |
| `gemini-3.5-flash` | text, image | text | 느린 OK (26.9초; 간헐적) |
| `gemini-3.6-flash` | text, image | text | 200이지만 느리고 빈 응답, 이후 타임아웃 |
| `gemma-4-26b-a4b-it` | text, image | text | 503 과부하 |
| `gemini-3.8-flash` | text, image | text | 503 과부하 |
| `gemini-helium` | text, image | text | 503 과부하 |
| `gemini-4-hydrogen` | text, image | text | 503 과부하 |
| `gemini-decision-2` | text | text (판정/확률) | 채팅 확인 안 함 |
| `gemini-decision-1` | text | text (판정/확률) | 채팅 확인 안 함 |
| `gemini-transcribe-1` | audio | text (전사문) | STT 전용 |

무료 티어에서 사용 불가(2026-12-31): 404 `gemini-2.5-flash-lite`,
`gemini-2.5-pro`, `gemini-4-argon`; 429 `gemini-3.1-pro-preview`,
`gemini-3.1-pro-preview-customtools`, `gemini-4-carbon`, `gemini-4-neon`,
`gemini-pro-latest`, `gemini-omni-1.1-flash`, `gemini-omni-1.2-flash`,
`gemini-omni-flash-preview`; 503 `gemini-flash-latest`, `gemini-3.7-flash`.

## 4. OpenCode에서 사용

OpenCode를 다시 시작하고 `gemini` 제공자 아래 16개 모델 중 아무거나
고르세요 (예: `gemini/gemini-flash-lite-latest`,
`gemini/gemini-3-flash-preview`, `gemini/gemini-3.1-flash-lite`,
`gemini/gemma-4-31b-it`). 입력: 채팅 모델은 **text + image**, 판정 모델은
**text 전용**, `gemini-transcribe-1`은 **audio 전용**. 출력은 전부 text.

기본 모델이 실패하면(429/503/빈 응답) 순서대로 복구:
`gemini-flash-lite-latest` → `gemini-3-flash-preview` →
`gemini-3.1-flash-lite` → `gemini-3.1-flash-lite-preview` →
`gemini-2.5-flash` → `gemini-3.5-flash-lite` → `gemini-3.5-flash` →
`gemma-4-31b-it`, 그다음 `/v1/models` 전수 확인. 처음 응답하는 모델로
전환합니다.

## 5. 쿼터 (429)

무료 등급 제한은 **모델별·분당·일일**이며 용량이 수시로 배정되어
모델이 들락날락합니다. 429면 API가 안내하는 `Please retry in <초>s`만큼
기다리고 재시도하세요. 프롬프트를 분당 예산 안에 넣고, 실패하면 모델을
바꿔 쓰세요.
사용량 확인: <https://aistudio.google.com/rate-limit>.
