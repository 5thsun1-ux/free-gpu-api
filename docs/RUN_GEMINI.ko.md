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
키 `{file:~/.config/opencode/gemini.key}`)에 **19개 모델**을 쓰고, 기본
모델을 `gemini/gemini-flash-lite-latest`로 지정한 뒤 채팅 모델을 하나씩
확인합니다 (최소 3초 간격 + 직전 모델의 `60/RPM` 이상, 429 재시도).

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

2026-12-31 확인 요청 결과 + 무료 티어 스펙 (RPM / 입력 TPM / RPD; 프로젝트
단위, RPD는 태평양 자정 초기화, 한도는 보장되지 않으며 미리보기·실험
모델은 더 제한적):

| 모델 | 입력 | 출력 | 컨텍스트 | RPM | TPM(입력/분) | RPD | 결과 |
|---|---|---|---|---|---|---|---|
| `gemini-flash-lite-latest` (**기본**) | text, image | text | 1M | 15 | 250,000 | 500 | 0.7초 OK |
| `gemini-3-flash-preview` | text, image | text | 1M | 5 | 250,000 | 20 | 1.0초 OK |
| `gemini-3.1-flash-lite` | text, image | text | 1M | 15 | 250,000 | 500 | 1.8초 OK |
| `gemini-3.1-flash-lite-preview` | text, image | text | 1M | 15 | 250,000 | 500 | 1.7초 OK (12.3초 측정값도) |
| `gemini-2.5-flash` | text, image | text | 1M | 5 | 250,000 | 20 | 4.6초 OK (1.4초 측정값도) |
| `gemini-3.5-flash-lite` | text, image | text | 1M | 15 | 250,000 | 500 | 6.2초 OK |
| `gemini-3.5-flash` | text, image | text | 1M | 5 | 250,000 | 20 | 느린 OK (26.9초; 간헐적) |
| `gemma-4-31b-it` | text, image | text | 256K | 30 | 16,000 | 14,400 | 8.2초 OK |
| `gemini-3.7-flash` | text, image | text | 1M | 5* | 250,000* | 20* | 200 OK (2027-01-02) |
| `gemini-4-helium` | text, image | text | 1M | 5* | 250,000* | 20* | 200 OK (2027-01-02) |
| `gemini-flash-latest` | text, image | text | 1M | 5* | 250,000* | 20* | 200 OK (2027-01-02) |
| `gemini-3.6-flash` | text, image | text | 1M | 5 | 250,000 | 20 | 200이지만 느리고 빈 응답, 이후 타임아웃 |
| `gemma-4-26b-a4b-it` | text, image | text | 256K | 30 | 16,000 | 14,400 | 503 과부하 |
| `gemini-3.8-flash` | text, image | text | 1M | 5 | 250,000 | 20 | 503 과부하 |
| `gemini-helium` | text, image | text | 1M | 5 | 250,000 | 20 | 503 과부하 |
| `gemini-4-hydrogen` | text, image | text | 1M | 5 | 250,000 | 20 | 503 과부하 |
| `gemini-decision-2` | text | text (판정/확률) | 262K | 200 | 50,000 | 10,000 | 채팅 확인 안 함 |
| `gemini-decision-1` | text | text (판정/확률) | 262K | 200 | 50,000 | 10,000 | 채팅 확인 안 함 |
| `gemini-transcribe-1` | audio | text (전사문) | 1M | 30 | 100,000 | 300 | STT 전용 |

무료 티어에서 사용 불가(2026-12-31): 404 `gemini-2.5-flash-lite`,
`gemini-2.5-pro`, `gemini-4-argon`; 429 `gemini-3.1-pro-preview`,
`gemini-3.1-pro-preview-customtools`, `gemini-4-carbon`, `gemini-4-neon`,
`gemini-pro-latest`, `gemini-omni-1.1-flash`, `gemini-omni-1.2-flash`,
`gemini-omni-flash-preview`. (`gemini-flash-latest`, `gemini-3.7-flash`는
2026-12-31에 503이었으나 2027-01-02 확인 요청으로 복구됨.)

## 4. OpenCode에서 사용

OpenCode를 다시 시작하고 `gemini` 제공자 아래 19개 모델 중 아무거나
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

## 5. 요청 원칙 — 모델 스펙에 맞춰 API를 요구한다

**모델의 RPM·TPM·RPD가 허용하는 만큼만 API를 호출합니다** (표 참고; 키가
아니라 프로젝트 단위, RPD는 태평양 자정 초기화):

1. 보내기 전에 그 모델의 RPM / TPM / RPD를 확인하고 세 한도를 모두
   지킵니다.
2. 입력 토큰을 먼저 셉니다. 한 요청이 TPM(Flash/Flash-Lite 250K,
   Gemma 4 16K, Decision 50K, Transcribe 100K)을 넘으면 쪼개거나 문맥을
   줄이거나 Kaggle/Colab/로컬로 옮깁니다.
3. 작업과 예산에 맞게 고릅니다: 자동화 → `gemma-4-31b-it`(30 RPM /
   14,400 RPD, 입력은 작게) 또는 Flash-Lite(15 RPM / 500 RPD); 5 RPM /
   20 RPD 모델은 테스트·대체용만; Decision = 분류, Transcribe = 오디오 전용.
4. 호출 간격: 한 번에 하나씩, 최소 `60/RPM`초 간격(15 RPM ≈ 4.4초,
   5 RPM ≈ 13.2초, 30 RPM ≈ 2.2초). 병렬 연타 금지.
5. 429면 `Please retry in <초>s` / `Retry-After`(+1초)만큼 기다려 한 번
   재시도하고, 또 429면 모델을 바꿉니다. 프롬프트는 짧게, `max_tokens`는
   제한.
6. 도우미: `tools/setup_gemini_provider.py`의 `free_tier_fits()`,
   `free_tier_interval_s()`. **모델 연결 체크**도 같은 간격·재시도 규칙을
   따릅니다.

## 6. 쿼터 (429)

무료 등급 제한은 **모델별·분당·일일**이며 용량이 수시로 배정되어
모델이 들락날락합니다. 429면 API가 안내하는 `Please retry in <초>s`만큼
기다리고 재시도하세요. 프롬프트를 분당 예산 안에 넣고, 실패하면 모델을
바꿔 쓰세요.
사용량 확인: <https://aistudio.google.com/rate-limit>.
