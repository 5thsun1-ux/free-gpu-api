# 무료 API 모델 스펙 정리 (2027-01-02 라이브 확인)

각 제공자의 `/models`를 실제 키로 조회하고, 채팅 프로브로 응답을 확인한 모델만
적었다. 한도는 공식 문서/게이트웨이 설정 기준이며, 자주 바뀐다.

범례: `—` = 제공자가 공개하지 않음 · `*` = Flash 티어 패턴으로 적용한 추정치 ·
`설정값` = OpenCode `opencode.json` 등록값 (라이브 API가 컨텍스트를 안 줄 때).

## Google Gemini (무료 티어, 19개)

입력: 텍스트+이미지 · 출력: 텍스트 (decision은 판정 전용)

| 모델 | 컨텍스트 | 최대 출력 | RPM | TPM | RPD |
|---|---|---|---|---|---|
| gemini-flash-lite-latest | 1,048,576 | 65,536 | 15 | 250,000 | 500 |
| gemini-3.1-flash-lite | 1,048,576 | 65,536 | 15 | 250,000 | 500 |
| gemini-3.1-flash-lite-preview | 1,048,576 | 65,536 | 15 | 250,000 | 500 |
| gemini-3.5-flash-lite | 1,048,576 | 65,536 | 15 | 250,000 | 500 |
| gemini-3-flash-preview | 1,048,576 | 65,536 | 5 | 250,000 | 20 |
| gemini-2.5-flash | 1,048,576 | 65,536 | 5 | 250,000 | 20 |
| gemini-3.5-flash | 1,048,576 | 65,536 | 5 | 250,000 | 20 |
| gemini-3.6-flash | 1,048,576 | 65,536 | 5 | 250,000 | 20 |
| gemini-3.8-flash | 1,048,576 | 65,536 | 5 | 250,000 | 20 |
| gemini-helium | 1,048,576 | 65,536 | 5 | 250,000 | 20 |
| gemini-4-hydrogen | 1,048,576 | 65,536 | 5 | 250,000 | 20 |
| gemini-3.7-flash | 262,144 | 32,768 | 5* | 250,000* | 20* |
| gemini-4-helium | 262,144 | 32,768 | 5* | 250,000* | 20* |
| gemini-flash-latest | 262,144 | 32,768 | 5* | 250,000* | 20* |
| gemma-4-31b-it | 1,048,576 | 65,536 | 30 | 16,000 | 14,400 |
| gemma-4-26b-a4b-it | 1,048,576 | 65,536 | 30 | 16,000 | 14,400 |
| gemini-decision-1 / -2 | 1,048,576 | 8,192 | — | — | — (채팅 API 미지원, 404 확인됨) |
| gemini-transcribe-1 | 1,048,576 | 65,536 | — | — | — (오디오 전용, 툴 계층에서 호출) |

## Groq (무료, 5개)

입력: 텍스트 · 출력: 텍스트. **무료 플랜** 한도 (2027-01-02 핑으로 확인:
전 모델 HTTP 200, 응답 헤더 `x-ratelimit-limit-requests` = RPD 100).
가격표(`docs/models`)의 단가는 **유료 Developer Plan** 기준이다.

| 모델 | 컨텍스트 | 최대 출력 | RPM | TPM | RPD |
|---|---|---|---|---|---|
| openai/gpt-oss-120b | 131,072 | 32,768 | 10 | 8,000 | 100 |
| openai/gpt-oss-20b | 131,072 | 32,768 | 10 | 8,000 | 100 |
| qwen/qwen3.8-27b | 131,072 | 32,768 | 10 | 8,000 | 100 |
| openai/gpt-oss-safeguard-20b | 131,072 | 32,768 | 3 | 2,000 | 100 |
| allam-2-7b | 4,096 | 4,096 | 10* | 6,000 | 100 |

(Whisper·Orpheus·Prompt Guard는 아래 미디어/가드 표 참고.)

### Groq 무료 플랜 미디어·가드 (채팅 아님)

| 모델 | 종류 | 컨텍스트 | RPM | TPM | RPD | 비고 |
|---|---|---|---|---|---|---|
| canopylabs/orpheus-v1-english | TTS | 4,000 | 10 | 1,200 | 100 | 콘솔 플레이그라운드 약관 수락 후 사용 가능 (400 확인됨) |
| canopylabs/orpheus-arabic-saudi | TTS | 4,000 | 10 | 1,200 | 100 | 위와 동일 |
| meta-llama/llama-prompt-guard-2-22m | 프롬프트 가드 | 512 | 10 | 15,000 | 100 | 채팅 엔드포인트로 응답 확인됨 |
| meta-llama/llama-prompt-guard-2-86m | 프롬프트 가드 | 512 | 10 | 15,000 | 100 | 위와 동일 |
| whisper-large-v3 | STT | — | 10 | — | 100 | ASH 1.8K / ASD 7.2K |
| whisper-large-v3-turbo | STT | — | 10 | — | 100 | ASH 1.8K / ASD 7.2K, 핑 200 확인됨 |

## NVIDIA NIM (무료 개발자, 12개)

입력: 텍스트 (VL 표시 모델은 텍스트+이미지) · 출력: 텍스트

| 모델 | 컨텍스트 | 최대 출력 | RPM | TPM | RPD |
|---|---|---|---|---|---|
| nvidia/nemotron-3.5-lightning-30b-a3b | 262,144 (설정값) | 32,768 | 40 | — | 10,000 |
| nvidia/nemotron-3.5-super-vl-120b-a12b (VL) | 262,144 (설정값) | 32,768 | 40 | — | 10,000 |
| nvidia/nemotron-3-ultra-550b-a55b | 262,144 (설정값) | 32,768 | 40 | — | 10,000 |
| qwen/qwen4-35b-a3b (VL) | 1,048,576 | 32,768 | 40 | — | 10,000 |
| thinkingmachines/inkling-2-mini | 262,144 (설정값) | 32,768 | 40 | — | 10,000 |
| thinkingmachines/inkling-2-small | 262,144 (설정값) | 32,768 | 40 | — | 10,000 |
| google/gemma-3-12b-it (VL) | 131,072 | 32,768 | 40 | — | 10,000 |
| z-ai/glm-5.3-flash | 131,072 | 32,768 | 40 | — | 10,000 |
| minimaxai/minimax-m3.1-flash | 131,072 | 32,768 | 40 | — | 10,000 |
| stepfun-ai/step-5-preview | 131,072 | 32,768 | 40 | — | 10,000 |
| poolside/laguna-xs-2.1 | 262,144 (설정값) | 32,768 | 40 | — | 10,000 |
| nvidia/nemotron-3-nano-omni-30b-a3b-reasoning | 262,144 (설정값) | 32,768 | 40 | — | 10,000 |

(임베딩·가드·판정·번역 모델은 채팅 목록에서 제외. 프로토타이핑 전용.)

`/models` 전체 33개 중 채팅 확인 12개, 응답 없음(180초 타임아웃 ×2) 3개
(`moonshotai/kimi-k3.1-pro`, `nvidia/nemotron-3.5-bolt-e4b`,
`nvidia/riva-translate-4b-instruct-v2`), 죽음(404/400) 3개, 비채팅 전용 15개.
build.nvidia.com의 "Free Endpoint" 28개는 사이트 전용 마이크로서비스
(예: cosmos3-nano, rfd4-proteina, Studio Voice)를 포함해 `/models`와
수는 다르다.

## OpenRouter (:free, 14개 + 라우터 1개)

입력/출력·컨텍스트·최대 출력은 라이브 `/models` 실측값. 한도는 전 `:free` 동일.

| 모델 | 입력 | 컨텍스트 | 최대 출력 | RPM | TPM | RPD |
|---|---|---|---|---|---|---|
| openrouter/free (라우터) | 텍스트+이미지 | 200,000 | — | 20 | — | 50 ($10+ 구매 후 1,000) |
| google/gemma-4-31b-it:free | 텍스트+이미지+영상 | 262,144 | 32,768 | 20 | — | 50 |
| google/gemma-4-26b-a4b-it:free | 텍스트+이미지+영상 | 262,144 | 32,768 | 20 | — | 50 |
| nvidia/nemotron-3.5-lightning:free | 텍스트 | 1,000,000 | 65,536 | 20 | — | 50 |
| nvidia/nemotron-3-ultra-550b-a55b:free | 텍스트 | 1,000,000 | 65,536 | 20 | — | 50 |
| nvidia/nemotron-3.5-super-vl:free | 텍스트+이미지+영상 | 1,000,000 | 131,072 | 20 | — | 50 |
| nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free | 텍스트+이미지+오디오+영상 | 256,000 | 65,536 | 20 | — | 50 |
| z-ai/glm-5.3:free | 텍스트 | 1,048,576 | 943,718 | 20 | — | 50 |
| ~z-ai/glm-latest:free | 텍스트 | 1,048,576 | 943,718 | 20 | — | 50 |
| recursive/flint-v1.1:free | 텍스트 | 262,144 | 235,929 | 20 | — | 50 |
| ~recursive/flint-latest:free | 텍스트 | 262,144 | 235,929 | 20 | — | 50 |
| prime-intellect/intellect-4:free | 텍스트 | 1,048,576 | 131,072 | 20 | — | 50 |
| liquid/lfm-3-1.7b:free | 텍스트 | 262,144 | 8,192 | 20 | — | 50 |
| particle-ai/particle-1:free | 텍스트+이미지 | 1,048,576 | 943,718 | 20 | — | 50 |

(도구 전용 `scaledown/toolcall:free`는 채팅 목록에서 제외. 무료 모델은 ZDR 미설정 시 보존·학습 가능.)

판정 모델(채팅 아님, `/api/v1/decisions` 사용 — 핑 200 확인): `perplexity/pplx-decider-v1.3:free`,
`perplexity/pplx-decider-flash-v1.3:free`, `respan/span-01-lite:free`. 대시보드 워커 판정 칸에 버튼으로 들어 있다.

## Cloudflare Workers AI (무료 할당, 등록 2개)

입력: 텍스트+이미지 · 출력: 텍스트. 한도는 전 모델 합산 **10,000 Neurons/일**
(00:00 UTC 리셋, RPM/TPM/RPD 미공개). 카탈로그의 유료 모델은 402.

| 모델 | 컨텍스트 | 최대 출력 | RPM | TPM | RPD |
|---|---|---|---|---|---|
| @cf/openai/gpt-oss-120b | 131,072 | 32,768 | — | — | Neurons 10,000/일 (공유) |
| @cf/meta/llama-3.3-70b-instruct-fp8-fast | 131,072 | 32,768 | — | — | Neurons 10,000/일 (공유) |

## EXAONE (무료, 1개)

| 모델 | 컨텍스트 | 최대 출력 | RPM | TPM | RPD |
|---|---|---|---|---|---|
| k-exaone_v2.5 | 131,072 (설정값) | 32,768 | — | — | — |

## 참고

- 컨텍스트·출력 상한은 게이트웨이가 `max_tokens`로 제한하므로, 표의 최대 출력보다
  낮게 호출해도 된다.
- NVIDIA는 `/models`가 대부분의 모델에 컨텍스트를 안 주므로 설정값을 썼다.
  `qwen/qwen4-35b-a3b`만 라이브에서 1,048,576을 확인했다.
- 한도는 자주 바뀐다. 429가 계속되면 각 제공자 공식 rate-limits 페이지를 먼저 확인한다.
