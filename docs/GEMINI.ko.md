# 제미나이 (무료) — OpenCode 제공자

**[English](GEMINI.md)** | 한국어

Google의 **OpenAI 호환** 엔드포인트로 무료 등급 제미나이입니다.
2026-12-31 실측: `/v1/models` HTTP 200 (전체 75개); 작은 채팅 확인 요청
(`ok`, max_tokens 16)으로 응답 확인된 모델 8개.

## 엔드포인트

| | |
|---|---|
| 베이스 URL | `https://generativelanguage.googleapis.com/v1beta/openai` |
| 키 | `~/.config/opencode/gemini.key` (`{file:~/.config/opencode/gemini.key}`로 참조) |
| 인증 | `Authorization: Bearer <key>` |

## 모델 (OpenCode에 19개 등록)

별칭 = 모델 ID: `gemini/<모델명>`. 기본값:
`gemini/gemini-flash-lite-latest`.

한도: **RPM** = 분당 요청 수, **TPM** = 분당 입력 토큰 수, **RPD** = 일일
요청 수. 한도는 **프로젝트 단위**로 적용되며(키를 하나 더 만들어도 같은
쿼터를 공유), **RPD는 태평양 자정에 초기화**됩니다. 출처: Decision/Transcribe
행은 공식 rate-limits 문서, 나머지는 AI Studio 속도 제한 페이지
(`https://aistudio.google.com/app/rate-limit`, 로그인 필요) 실측값입니다.
지정된 한도는 보장되지 않고, 미리보기·실험 모델은 더 제한적이며, 최종
기준은 내 프로젝트의 AI Studio 페이지입니다.

### 응답 확인된 모델 (2026-12-31 확인 요청)

| 모델 | 입력 | 출력 | 컨텍스트 | RPM | TPM(입력/분) | RPD | 확인 결과 | 비고 |
|---|---|---|---|---|---|---|---|---|
| `gemini-flash-lite-latest` | text, image | text | 1M | 15 | 250,000 | 500 | 0.7초 OK | **기본값** |
| `gemini-3-flash-preview` | text, image | text | 1M | 5 | 250,000 | 20 | 1.0초 OK | 빠름; 20 RPD → 테스트/대체용 |
| `gemini-3.1-flash-lite` | text, image | text | 1M | 15 | 250,000 | 500 | 1.8초 OK | 빠름; 기본 대체로 좋음 |
| `gemini-3.1-flash-lite-preview` | text, image | text | 1M | 15 | 250,000 | 500 | 1.7초 OK | 12.3초 측정값도 있음 |
| `gemini-2.5-flash` | text, image | text | 1M | 5 | 250,000 | 20 | 4.6초 OK | 1.4초 측정값도 있음 |
| `gemini-3.5-flash-lite` | text, image | text | 1M | 15 | 250,000 | 500 | 6.2초 OK | 500 RPD |
| `gemini-3.5-flash` | text, image | text | 1M | 5 | 250,000 | 20 | 느린 OK | 26.9초; 재확인 시 빈 응답/타임아웃 |
| `gemma-4-31b-it` | text, image | text | 256K | 30 | 16,000 | 14,400 | 8.2초 OK | 오픈 웨이트; RPD 14,400으로 자동화에 유리하지만 TPM은 16K뿐 |
| `gemini-3.7-flash` | text, image | text | 1M | 5* | 250,000* | 20* | 200 OK (2027-01-02) | * Flash 티어 한도 추정치 |
| `gemini-4-helium` | text, image | text | 1M | 5* | 250,000* | 20* | 200 OK (2027-01-02) | * Flash 티어 한도 추정치; `gemini-helium`과 별개 모델 |
| `gemini-flash-latest` | text, image | text | 1M | 5* | 250,000* | 20* | 200 OK (2027-01-02) | * Flash 티어 한도 추정치; 2026-12-31엔 503이었음 |

### 등록했지만 확인 요청 시 실패/미확인

무료 등급은 분 단위로 용량이 배정되므로 나중에 살아날 수 있습니다.

| 모델 | 입력 | 출력 | 컨텍스트 | RPM | TPM(입력/분) | RPD | 확인 결과 |
|---|---|---|---|---|---|---|---|
| `gemini-3.6-flash` | text, image | text | 1M | 5 | 250,000 | 20 | HTTP 200이지만 느리고 빈 응답(25–31초), 이후 타임아웃 |
| `gemma-4-26b-a4b-it` | text, image | text | 256K | 30 | 16,000 | 14,400 | 503 과부하 |
| `gemini-3.8-flash` | text, image | text | 1M | 5 | 250,000 | 20 | 503 과부하 |
| `gemini-helium` | text, image | text | 1M | 5 | 250,000 | 20 | 503 과부하 |
| `gemini-4-hydrogen` | text, image | text | 1M | 5 | 250,000 | 20 | 503 과부하 |
| `gemini-decision-2` | text | text (판정/확률) | 262K | 200 | 50,000 | 10,000 | 채팅 확인 안 함 (분류 API) |
| `gemini-decision-1` | text | text (판정/확률) | 262K | 200 | 50,000 | 10,000 | 채팅 확인 안 함 (분류 API) |
| `gemini-transcribe-1` | audio | text (전사문) | 1M | 30 | 100,000 | 300 | STT 전용, 채팅 확인 안 함 |

### 무료 티어에서 사용 불가로 확인된 모델 (2026-12-31)

- **404 신규 사용자 제공 종료**: `gemini-2.5-flash-lite`,
  `gemini-2.5-pro`, `gemini-4-argon`
- **429 쿼터 초과**: `gemini-3.1-pro-preview`,
  `gemini-3.1-pro-preview-customtools`, `gemini-4-carbon`, `gemini-4-neon`,
  `gemini-pro-latest`, `gemini-omni-1.1-flash`, `gemini-omni-1.2-flash`,
  `gemini-omni-flash-preview`
- **503 과부하 (2026-12-31)**: `gemini-flash-latest`, `gemini-3.7-flash`
  (2027-01-02 확인 요청으로 복구됨)

## 요청 원칙 — 모델 스펙에 맞춰 API를 요구한다

**그 모델의 RPM·TPM·RPD가 허용하는 만큼만 API를 호출합니다.** 무료 키를
무제한처럼 쓰지 말고, 실험 한 번에 모델의 하루치 쿼터를 써 버리지 마세요.

1. **먼저 스펙을 확인.** 요청을 보내기 전에 위 표(또는 내 프로젝트의 AI
   Studio 속도 제한 페이지)에서 그 모델의 RPM·TPM·RPD를 확인합니다.
   한 요청은 세 한도를 동시에 만족해야 하며, 하나라도 넘으면 429입니다.
2. **보내기 전에 입력 토큰을 센다.** 한 요청의 입력이 TPM(Flash/Flash-Lite
   250K, Gemma 4 16K, Decision 50K, Transcribe 100K)을 넘으면 쪼개거나
   문맥을 줄이거나 Kaggle/Colab/로컬로 옮깁니다. 한 번에 TPM을 넘는 큰
   프롬프트는 즉시 429가 납니다.
3. **작업과 예산에 맞는 모델을 고른다.**
   - 자동화·많은 소형 호출 → `gemma-4-31b-it`(30 RPM / 14,400 RPD, 단
     요청당 입력은 분당 16K 이내로) 또는 Flash-Lite 계열(15 RPM / 500 RPD /
     250K TPM).
   - 5 RPM / 20 RPD 모델(`gemini-3-flash-preview`, `gemini-2.5-flash`,
     `gemini-3.5-flash`, `gemini-3.6-flash`, `gemini-3.8-flash`,
     `gemini-helium`, `gemini-4-hydrogen`) → 대체·단발 테스트·어려운 요청
     몇 번만. 백그라운드 반복 호출 금지.
   - `gemini-decision-1/2` → 분류 전용, `gemini-transcribe-1` → 오디오
     전사 전용 (에이전트 채팅 모델로 쓸 수 없음).
4. **호출 간격을 지킨다.** 한 번에 하나씩, 호출 사이에 최소 `60 / RPM`초
   (15 RPM ≈ 4.4초, 5 RPM ≈ 13.2초, 30 RPM ≈ 2.2초). 병렬 연타·빠른 재시도
   루프 금지.
5. **429를 존중한다.** API가 안내하는 `Please retry in <초>s` /
   `Retry-After`(+약 1초)만큼 기다렸다가 한 번 재시도하고, 다시 429면 복구
   순서의 다음 모델로 전환합니다. 429가 반복되면 대기하거나 낮은 모델로
   내려야 한다는 신호입니다.
6. **요청을 작게 유지한다.** 짧은 프롬프트, `max_tokens` 제한, 연결이 잘
   되면 확인 호출 금지(모델 확인은 실패했을 때만).
7. **코드 도우미.** `tools/setup_gemini_provider.py`에
   `FREE_TIER_LIMITS`, `free_tier_fits(model, input_tokens, per_minute,
   per_day)`, `free_tier_interval_s(model)`이 있고, 확인 도우미와
   **모델 연결 체크**는 이 한도에 맞춰 간격과 429 재시도를 적용합니다.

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
- 모델은 **하나씩, 간격 두고** 확인 (설정 스크립트: 최소 3초, 그리고 직전
  모델의 `60/RPM` 이상) — 한꺼번에 호출하지 마세요.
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

제한은 **모델별·분당·일일**입니다(표 참고). 초과하면 **429**와 함께
`Please retry in <초>s`가 옵니다 — 그 시간 + 1초를 기다리고 재시도하세요.
연타하지 마세요.

- 한 프롬프트가 TPM을 넘으면 즉시 429 — 긴 컨텍스트 작업은 Kaggle/Colab로.
- 5 RPM / 20 RPD 모델은 자동화가 아니라 테스트·대체용.
- 자동화에 유리한 것은 `gemma-4-31b-it`(RPD 14,400, 30 RPM). 단 분당 입력
  16K 제한을 지켜 요청을 작게 유지.
- 사용량 확인: <https://aistudio.google.com/rate-limit> ·
  <https://ai.google.dev/gemini-api/docs/rate-limits>

## 참고

- 키 파일은 커밋하지 마세요. `opencode.json` 백업은 `*.bak-gemini-*`로
  타임스탬프가 붙습니다.
- `tools/api_buttons.py` → **모델 연결 체크**는 응답 확인된 채팅 모델을
  하나씩(모델별 RPM 간격으로) 확인해 처음 응답하는 모델을 고릅니다(느리고
  무료 티어 호출량을 씁니다. 연결 실패 시에만).
