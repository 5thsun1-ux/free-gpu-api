# 멀티 에이전트 자원 운용 계획 (v2)

구현: `tools/pool_gateway.py` · `tools/pool_dashboard.py` · `tools/pool_config.json`
설명: `docs/POOL_GATEWAY.ko.md`

## 1. 오케스트레이션 / 기획 — 폴백 체인

| 순위 | 계열 | 한도 | 비고 |
|---|---|---|---|
| **1** | **Gemini Flash-Lite 4종** | 500 RPD × 4 = 2,000/일, 15 RPM / 250K TPM | 평시 주력. 1M 문맥 |
| **2** | **무료 API 10종** | Groq 10 RPM/100 RPD · NVIDIA 40 RPM/10,000 RPD · OpenRouter 20 RPM/50 RPD · Cloudflare 10,000 Neurons/일 | Flash-Lite 소진 후, Flash보다 먼저 쓴다 |
| **3** | **Gemini Flash 10종** | 20 RPD × 10 = 200/일, 5 RPM / 250K TPM | 어려운 계획 폴백. 프리뷰 모델이라 느리고 가끔 503 |
| **4** | **로컬** | 무제한 | `pool_config.json` 체인에 기기별로 추가 |
| **5** | **OpenCode DeepSeek 1214** | 벤더 쿼터 | 게이트웨이 밖, 고급 계획 한정 수동 전환 |

- RPD 리셋: **태평양 자정 = 한국시간 17:00**.
- Flash 계열 140회뿐이므로 대화형으로 소모하지 않는다. 게이트웨이가 Lite
  소진/장애 시 자동으로 Flash로 내려간다.
- 단발 질의응답은 `pool/quick`(Flash-Lite만)로 푼다. 호출 1회, 서브에이전트 왕복 없음.

## 2. 하위 에이전트 — 역할별 기본 세팅

### 2-1. Google 대용량 한도 기본 워커
| 역할 | 모델 | 한도 | 주의 |
|---|---|---|---|
| **판정** | `gemini-decision-1/2` | 200 RPM / 50K TPM / 10,000 RPD × 2 | 모델 목록에만 있고 `generateContent`·OpenAI 채팅 모두 **404** → 채팅 라우트 제외, 별도 엔드포인트 필요 |
| **전사(STT)** | `gemini-transcribe-1` | 30 RPM / 100K TPM / 300 RPD | 오디오 전용, 툴로 노출 |
| **언어 워커** | Flash-Lite 4종 → Gemma 31B → 26B → 무료 API(Groq/NVIDIA/OpenRouter/Cloudflare) | 2,000 + 28,800/일 + 무료 API 한도 | Gemma는 16K TPM + 503 잦음 → Flash-Lite 우선 |
| **판정 (OpenRouter)** | pplx-decider v1.3 / flash, span-01-lite | `:free`, cost 0 | `/api/v1/decisions` 전용 (채팅 아님). 대시보드 워커 판정 칸 |
| **미디어 (OpenRouter)** | Nemotron 3 Nano Omni, Super VL | `:free` | 음성/이미지/영상 → 텍스트. 대시보드 워커 미디어 칸 |
| **미디어/가드 (Groq)** | Orpheus TTS, Whisper STT, Prompt Guard | 10 RPM / 100 RPD | Orpheus는 콘솔 약관 수락 후. 런처 Groq 패널에 테스트 버튼 |

### 2-2. 로컬 — Google 모델이 맞지 않는 분야 전담
| 분야 | 자원 | 용도 |
|---|---|---|
| 언어모델 | Amperite, Basalt, Muse 로컬 | 한국어 특화·비공개 데이터·툴 호출 |
| 이미지 | ComfyUI (Anima / MOSS) | 이미지 생성 |
| 영상 | Wan2.1-T2V-1.3B | 영상 생성 |
| 음성(TTS) | Qwen3-TTS | 음성 합성 |
| 음악 | ACE Music | 작곡 |

### 2-3. 버스트 확장
| 순서 | 자원 | 한도 | 비고 |
|---|---|---|---|
| 1 | **Kaggle GPU (T4)** Qwen4-35B | 30h/주, 동시 2세션, 12h/세션 | 68 tok/s, 큐 30~60분+ |
| 2 | **Kaggle TPU v5e-8** Muse Glimmer 30B | 20h/주 별도, 9h/세션 | Persona 인증, 라이브 검증 필요 |
| 3 | **Colab T4** Inkling-2-Mini | 무료 T4, 선점 종료 가능 | 20 tok/s, 단기 대화형만 |

세 임대를 **동시 신청 → 첫 성공만 유지, 나머지 종료**하는 `3중 동시 큐` 기능이
GUI에 있다. 각 임대 카드는 **언어 모델 / 미디어 모델** 모드를 고른다. 미디어
모드는 `universal-guides` 방식(ComfyUI + 모델 가중치 + 터널)으로 세팅한다.

### 2-4. 최후순위
1. `opencode/deepseek-v4.1-flash-free` (호스티드)
2. DeepSeek 웹 우회 (`deepseek-web`, 18081) — 전용 계정만

## 3. 독립 검증 / 심판 체인

```
Flash-Lite 4종 → Gemma 31B → Gemma 26B → 무료 API(Groq→NVIDIA→OpenRouter→Cloudflare)
→ 임대(Kaggle→TPU→Colab) → 로컬 → DeepSeek 웹
(게이트웨이 밖: OpenCode DeepSeek 1214는 고급 계획 한정 수동 전환)
```

- 검증자는 오케스트레이터와 쿼터 풀을 공유하므로 게이트웨이 카운터가
  전역으로 합산된다. 같은 질문을 여러 워커에게 중복 발사하지 않는다.
- 검증 결과는 "판정 + 근거 + 수정 제안"만 회수한다.

## 4. 쿼터 페이싱 규칙

- Gemini: `60/RPM` 간격 — Flash-Lite 4.4초, Flash 13.2초, Gemma 2.2초.
  **병렬 연타 금지.** 429 시 `retry in` 만큼 대기 후 1회 재시도, 실패 시 다음 모델.
- Gemini 1M 모델도 입력 TPM 250K/분이므로 큰 입력은 Kaggle/Colab/로컬로.
- Kaggle Qwen4는 thinking 모드 기본 ON → 워커에선 thinking off 권장.
- Kaggle 30h/주는 버스트 창으로 나눈다. 예: 주 5일 × 4~5시간.

## 5. 함정

- 기본 모델 하이재킹 금지: `update_opencode_provider.py`는 전역 기본 모델을
  바꾸므로 멀티 에이전트에서는 `pool` 프로바이더 항목만 갱신한다.
- 터널 로테이션: `fromProvider`로 `opencode.json`에서 실시간 조회한다.
- Kaggle 큐: QUEUED는 쿼터를 안 쓰지만 30~60분+. 커널 삭제 시 터널 530.
- Colab ToS: 무료 티어는 단기 대화형만. 24/7 금지.
- TPU: Persona 인증, CUDA 계열 안 됨. 커널 첫 실행은 프로브 성격.
- DeepSeek 웹 우회: 전용 계정만, 차단 위험.
- 비밀정보: `kaggle.json`, API 키, 터널 키는 로그·깃에 남기지 않는다.

## 6. 측정 (2027-01-02)

- 오케스트레이션 → 워커 → 검증 (17 × 24): Flash 우선 98.2s → Flash-Lite 우선
  **3.1s**, 비용 0원. 워커·검증자는 Flash-Lite 기준 3~6초.
