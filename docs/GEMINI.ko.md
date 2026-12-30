# 제미나이 (무료) — OpenCode 제공자

**[English](GEMINI.md)** | 한국어

Google의 **OpenAI 호환** 엔드포인트로 무료 등급 제미나이입니다.
2026-12-31 실측: `/v1/models` HTTP 200 (전체 75개); 작은 채팅 확인 요청
(`ok`, max_tokens 16)으로 빠른 응답 7개 + 느린 응답 1개 확인.

## 엔드포인트

| | |
|---|---|
| 베이스 URL | `https://generativelanguage.googleapis.com/v1beta/openai` |
| 키 | `~/.config/opencode/gemini.key` (`{file:~/.config/opencode/gemini.key}`로 참조) |
| 인증 | `Authorization: Bearer <key>` |

## 모델 (OpenCode에 16개 등록)

별칭 = 모델 ID: `gemini/<모델명>`. 기본값:
`gemini/gemini-flash-lite-latest`.

### 응답 확인된 모델 (2026-12-31 확인 요청)

| 모델 | 입력 | 출력 | 확인 결과 | 비고 |
|---|---|---|---|---|
| `gemini-flash-lite-latest` | text, image | text | 0.7초 OK | **기본값** |
| `gemini-3-flash-preview` | text, image | text | 1.0초 OK | 빠름 |
| `gemini-3.1-flash-lite` | text, image | text | 1.8초 OK | 빠름; 15 RPM / 500 RPD |
| `gemini-3.1-flash-lite-preview` | text, image | text | 1.7초 OK | 12.3초 측정값도 있음 |
| `gemini-2.5-flash` | text, image | text | 4.6초 OK | 1.4초 측정값도 있음 |
| `gemini-3.5-flash-lite` | text, image | text | 6.2초 OK | 15 RPM / 500 RPD |
| `gemma-4-31b-it` | text, image | text | 8.2초 OK | 오픈 웨이트 |
| `gemini-3.5-flash` | text, image | text | 느린 OK | 26.9초; 재확인 시 빈 응답/타임아웃 |

### 등록했지만 확인 요청 시 실패/미확인

무료 등급은 분 단위로 용량이 배정되므로 나중에 살아날 수 있습니다.

| 모델 | 입력 | 출력 | 확인 결과 |
|---|---|---|---|
| `gemini-3.6-flash` | text, image | text | HTTP 200이지만 느리고 빈 응답(25–31초), 이후 타임아웃 |
| `gemma-4-26b-a4b-it` | text, image | text | 503 과부하 (30 RPM / 16K TPM / 14,400 RPD) |
| `gemini-3.8-flash` | text, image | text | 503 과부하 (5 RPM / 250K TPM / 20 RPD) |
| `gemini-helium` | text, image | text | 503 과부하 (5 RPM / 250K TPM / 20 RPD) |
| `gemini-4-hydrogen` | text, image | text | 503 과부하 (5 RPM / 250K TPM / 20 RPD) |
| `gemini-decision-2` | text | text (판정/확률) | 채팅 확인 안 함 (200 RPM / 50K TPM / 10,000 RPD) |
| `gemini-decision-1` | text | text (판정/확률) | 채팅 확인 안 함 (200 RPM / 50K TPM / 10,000 RPD) |
| `gemini-transcribe-1` | audio | text (전사문) | STT 전용, 채팅 확인 안 함 (30 RPM / 100K TPM / 300 RPD) |

### 무료 티어에서 사용 불가로 확인된 모델 (2026-12-31)

- **404 신규 사용자 제공 종료**: `gemini-2.5-flash-lite`,
  `gemini-2.5-pro`, `gemini-4-argon`
- **429 쿼터 초과**: `gemini-3.1-pro-preview`,
  `gemini-3.1-pro-preview-customtools`, `gemini-4-carbon`, `gemini-4-neon`,
  `gemini-pro-latest`, `gemini-omni-1.1-flash`, `gemini-omni-1.2-flash`,
  `gemini-omni-flash-preview`
- **503 과부하**: `gemini-flash-latest`, `gemini-3.7-flash` (재확인 시
  타임아웃)

## 확인(프로브) 방식

모델별로 작은 채팅 요청을 보내고 응답하는 모델을 씁니다:

```
POST /chat/completions
{"model": "<id>", "messages": [{"role": "user", "content": "ok"}],
 "max_tokens": 16, "temperature": 0, "stream": false}
```

- 타임아웃 20–45초 (무료 티어는 느릴 수 있음: 어떤 모델은 12–27초).
- 응답이 비었거나 예외가 나면 그 시점에는 사용 불가.
- **429**면 `Please retry in <초>s` / `Retry-After`만큼 기다렸다가 한 번
  재시도.
- 모델은 **하나씩, 간격 두고** 확인 (설정 스크립트: 3초) — 한꺼번에
  호출하지 마세요.
- 확인 도우미: `tools/probe_gemini_models.py` (후보 채팅 목록,
  `gemini_probe_results.json` 저장).

## 복구 순서 (끊김 복구)

무료 등급은 용량을 수시로 배정하므로 방금 응답하던 모델이 다음 분에
429/503이 됩니다. 복구 = *기본 → 확인된 대체 → 전체 목록*:

1. `gemini-flash-lite-latest`(기본) 재시도.
2. 실패하면 확인된 모델을 순서대로 순회:
   `gemini-3-flash-preview` → `gemini-3.1-flash-lite` →
   `gemini-3.1-flash-lite-preview` → `gemini-2.5-flash` →
   `gemini-3.5-flash-lite` → `gemini-3.5-flash` → `gemma-4-31b-it`.
   처음 응답하는 모델로 전환.
3. 그래도 없으면 `/v1/models`를 받아 후보를 전수 확인하고 처음 응답하는
   모델로 전환.
4. 전부 실패하면 키·무료 용량을 확인하고 수동 확인 실행. 복구는
   백그라운드에서 돌리고 빈 응답은 실패로 처리.

## 설치

1. <https://aistudio.google.com/app/api-keys>에서 키 발급.
2. `~/.config/opencode/gemini.key`에 저장.
3. `tools/setup_gemini_provider.py --probe` 실행 — 16개 모델이 들어간
   제공자를 쓰고, 기본 모델을 `gemini/gemini-flash-lite-latest`로 지정하고,
   채팅 모델을 하나씩 확인합니다.
4. 또는 GUI: `tools/api_buttons.py` → 1 · 제미나이 → **연결 테스트** → **저장**.
5. OpenCode를 다시 시작하면 새 모델 목록이 보입니다.

## 무료 티어 쿼터 (429)

제한은 **모델별·분당·일일**입니다(비고 열 참고). 초과하면 **429**와
함께 `Please retry in <초>s`가 옵니다 — 그 시간 + 1초를 기다리고
재시도하세요. 연타하지 마세요.

- 한 프롬프트가 TPM을 넘으면 즉시 429 — 긴 컨텍스트 작업은 Kaggle/Colab로.
- 5 RPM 모델(`gemini-3.8-flash`, `gemini-3.6-flash`, `gemini-helium`,
  `gemini-4-hydrogen`)은 RPD가 20뿐 — 자동화가 아니라 테스트용.
- 자동화에 유리한 것은 `gemma-4-26b-a4b-it`(RPD 14,400)와
  `gemini-decision-2`(RPD 10,000).
- 사용량 확인: <https://aistudio.google.com/rate-limit> · <https://aistudio.google.com/docs/rate-limits>

## 참고

- 키 파일은 커밋하지 마세요. `opencode.json` 백업은 `*.bak-gemini-*`로
  타임스탬프가 붙습니다.
- `tools/api_buttons.py` → **모델 연결 체크**는 채팅 모델을 확인해 처음
  응답하는 모델을 고릅니다(느리고 무료 티어 호출량을 씁니다. 연결 실패 시에만).
