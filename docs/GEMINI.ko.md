# 제미나이 (무료) — OpenCode 제공자

**[English](GEMINI.md)** | 한국어

Google의 **OpenAI 호환** 엔드포인트로 무료 등급 제미나이입니다.
2026-12-27 실측: `/v1/models` HTTP 200, 실채팅 HTTP 200 (0.72초, `GEMINI_OPENCODE_OK`).

## 엔드포인트

| | |
|---|---|
| 베이스 URL | `https://generativelanguage.googleapis.com/v1beta/openai` |
| 키 | `~/.config/opencode/gemini.key` (`{file:~/.config/opencode/gemini.key}`로 참조) |
| 인증 | `Authorization: Bearer <key>` |

## 모델 (복구 순서)

무료 등급은 용량 배정 방식이라 방금 응답하던 모델이 다음 순간 429가 됩니다.
아래 순서로 프로브하고, 처음 응답하는 모델을 쓰세요.

1. `gemini-flash-lite-latest` (별칭 `flash-lite`)
2. `gemini-2.5-flash`
3. `gemini-3.1-flash-lite`
4. `gemini-3.1-flash-lite-preview`
5. `gemini-3.5-flash-lite`

## 설치

1. <https://aistudio.google.com/app/api-keys>에서 키 발급.
2. `~/.config/opencode/gemini.key`에 저장.
3. `tools/setup_gemini_provider.py` 실행 — 제공자 작성 + 기본 모델 `gemini/flash-lite` 지정 + 첫 모델 프로브.
4. 또는 GUI: `tools/api_buttons.py` → 1 · 제미나이 → **연결 테스트** → **저장**.

## 무료 티어 쿼터 (429)

무료 등급은 **모델별·분당** 제한입니다.

| 모델 | 입력 토큰 제한 |
|---|---|
| `gemini-3.5-flash-lite` | **분당 250,000 입력 토큰** (`generate_content_free_tier_input_token_count`) |

초과하면 **429**와 함께 `Please retry in <초>s`가 옵니다 — 그 시간 + 1초를
기다리고 재시도하세요. 연타하지 마세요.

- 한 프롬프트가 제한을 넘으면 즉시 429 — 긴 컨텍스트 작업은 Kaggle/Colab로.
- 모델은 **하나씩, 간격 두고** 프로브 (설정 스크립트: 프로브 사이 3초, 429 시 API 안내 시간만큼 재시도).
- 사용량 확인: <https://aistudio.google.com/rate-limit> · <https://aistudio.google.com/docs/rate-limits>

## 참고

- **모델 연결 체크**는 5개 모델을 전부 프로브해 처음 응답하는 모델을 고릅니다(느리고 무료 티어 호출량을 씁니다. 연결 실패 시에만).
- 키 파일은 커밋하지 마세요. `opencode.json` 백업은 `*.bak-gemini-*`로 타임스탬프가 붙습니다.
