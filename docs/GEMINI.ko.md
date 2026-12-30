# 제미나이 (무료) — OpenCode 제공자

**[English](GEMINI.md)** | 한국어

Google의 **OpenAI 호환** 엔드포인트로 무료 등급 제미나이입니다.
2026-12-30 실측: 무료 티어 모델 **10개** 등록, `/v1/models` HTTP 200
(전체 75개, 10개 모두 존재), `gemini-3.5-flash-lite` 라이브 프로브 HTTP 200.

## 엔드포인트

| | |
|---|---|
| 베이스 URL | `https://generativelanguage.googleapis.com/v1beta/openai` |
| 키 | `~/.config/opencode/gemini.key` (`{file:~/.config/opencode/gemini.key}`로 참조) |
| 인증 | `Authorization: Bearer <key>` |

## 모델 (무료 티어 10개)

`opencode.json` 별칭 = 모델 ID: `gemini/<모델명>`.

| 모델 | 입력 | 출력 | RPM | TPM (입력) | RPD | 종류 / 용도 |
|---|---|---|---|---|---|---|
| `gemma-4-26b-a4b-it` | text, image | text | 30 | 16,000 | 14,400 | 오픈 웨이트 채팅 (자동화 유리) |
| `gemini-3.5-flash-lite` | text, image | text | 15 | 계정 연동 | 500 | 고속 경량 라이트 (기본값) |
| `gemini-3.1-flash-lite` | text, image | text | 15 | 계정 연동 | 500 | 이전 세대 경량 라이트 |
| `gemini-3.8-flash` | text, image | text | 5 | 250,000 | 20 | 최신 고성능 플래시 (체험용) |
| `gemini-3.6-flash` | text, image | text | 5 | 250,000 | 20 | 고성능 플래시 (체험용) |
| `gemini-helium` | text, image | text | 5 | 250,000 | 20 | 실험적 경량 플래시 |
| `gemini-4-hydrogen` | text, image | text | 5 | 250,000 | 20 | 차세대 경량 플래시 |
| `gemini-decision-2` | text | text (판정/확률) | 200 | 50,000 | 10,000 | 고속 판정·확률 (Decisions API) |
| `gemini-decision-1` | text | text (판정/확률) | 200 | 50,000 | 10,000 | 구형 판정·확률 |
| `gemini-transcribe-1` | audio | text (전사문) | 30 | 100,000 | 300 | 음성 인식 STT |

**입력 요약:** 채팅 모델 7개는 **text + image** 입력 (채팅 메시지에
`image_url` data URI로 이미지 전달), 판정 모델 2개는 **text 전용**
(도구·추론 없음), `gemini-transcribe-1`은 **audio 전용** (wav/mp3/ogg
업로드)으로 text를 돌려줍니다. 출력은 전부 text입니다.

RPM/TPM/RPD는 무료 티어 표준값이며 계정·프로젝트·지역에 따라 달라질 수
있습니다. 정확한 실시간 수치는 AI Studio Rate Limit 페이지에서 **All
models**를 켜고 확인하세요.

`opencode.json`에 기록되는 능력:
- 채팅 모델 (`gemma-4-26b-a4b-it`, flash-lite, flash, helium, hydrogen):
  `text` + `image` 입력, 도구, 추론.
- `gemini-decision-1/2`: `text` 입력, 도구 없음, 추론 없음.
- `gemini-transcribe-1`: `audio` 입력, `text` 출력, 도구 없음.

## 복구 / 프로브 순서

채팅 모델을 위 표 순서로 프로브해 처음 응답하는 것을 씁니다. 기본은
`gemini-3.5-flash-lite`이고, 429면 `gemini-3.1-flash-lite` →
`gemma-4-26b-a4b-it` → `gemini-3.8-flash` → `gemini-3.6-flash` →
`gemini-helium` → `gemini-4-hydrogen` 순으로 내려갑니다.
decision/transcribe 모델은 등록만 하고 채팅 프로브는 하지 않습니다.

## 설치

1. <https://aistudio.google.com/app/api-keys>에서 키 발급.
2. `~/.config/opencode/gemini.key`에 저장.
3. `tools/setup_gemini_provider.py --probe` 실행 — 10개 모델이 들어간
   제공자를 쓰고, 기본 모델을 `gemini/gemini-3.5-flash-lite`로 지정하고,
   채팅 모델을 하나씩 프로브합니다 (3초 간격, 429 시 `Please retry in <초>s`
   / `Retry-After`만큼 대기 후 재시도).
4. 또는 GUI: `tools/api_buttons.py` → 1 · 제미나이 → **연결 테스트** → **저장**.
5. OpenCode를 다시 시작하면 새 모델 목록이 보입니다.

## 무료 티어 쿼터 (429)

제한은 **모델별·분당·일일**입니다(위 표). 초과하면 **429**와 함께
`Please retry in <초>s`가 옵니다 — 그 시간 + 1초를 기다리고 재시도하세요.
연타하지 마세요.

- 한 프롬프트가 TPM을 넘으면 즉시 429 — 긴 컨텍스트 작업은 Kaggle/Colab로.
- 5 RPM 모델(`gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-helium`,
  `gemini-4-hydrogen`)은 RPD가 20뿐 — 자동화가 아니라 테스트용.
- 자동화에 유리한 것은 `gemma-4-26b-a4b-it`(RPD 14,400)와
  `gemini-decision-2`(RPD 10,000).
- 모델은 **하나씩, 간격 두고** 프로브.
- 사용량 확인: <https://aistudio.google.com/rate-limit> · <https://aistudio.google.com/docs/rate-limits>

## 참고

- 키 파일은 커밋하지 마세요. `opencode.json` 백업은 `*.bak-gemini-*`로
  타임스탬프가 붙습니다.
- `tools/api_buttons.py` → **모델 연결 체크**는 채팅 모델을 프로브해 처음
  응답하는 모델을 고릅니다(느리고 무료 티어 호출량을 씁니다. 연결 실패 시에만).
