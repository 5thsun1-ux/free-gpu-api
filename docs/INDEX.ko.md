# 문서 목차

**한국어** | [English](INDEX.md)

2027-01-02 정리. `RUN_*` 파일이 정식 안내서, `GEMINI.md`는 제미나이 상세
참고서다. 중복 삭제: `COLAB.*`(→ `RUN_COLAB.*`로 병합), `EXAONE.*`
(→ `RUN_EXAONE.*`로 병합).

## 먼저 보기

| 문서 | 내용 |
|---|---|
| [USAGE.ko.md](USAGE.ko.md) | API와 로컬의 교차 활용: 오케스트레이션, 상태 정리 후 복귀, RAM 내리기, 미디어 컨트롤, API 판정 |
| [MODEL_SPECS.ko.md](MODEL_SPECS.ko.md) | 공급자별 모델 표: 입력 / 출력 / 컨텍스트 / RPM / TPM / RPD (라이브 확인) |
| [POOL_GATEWAY.ko.md](POOL_GATEWAY.ko.md) | Pool Gateway + 대시보드 GUI: 라우트, 쿼터, 측정 결과 |
| [MULTI_AGENT_PLAN.ko.md](MULTI_AGENT_PLAN.ko.md) | 멀티 에이전트 자원 운용 계획 (한국어 전용) |
| [LAUNCHER.ko.md](LAUNCHER.ko.md) | 버튼 런처(`tools/api_buttons.py`): 11개 섹션, 5개 언어 |

## 무료 API 계열

| 문서 | 내용 |
|---|---|
| [RUN_GEMINI.ko.md](RUN_GEMINI.ko.md) | 제미나이: 키, 자동 설정, 확인 |
| [GEMINI.ko.md](GEMINI.ko.md) | 제미나이 상세 참고: 모델 목록, 복구 순서, 확인 방법 |
| [RUN_NVIDIA.ko.md](RUN_NVIDIA.ko.md) | NVIDIA NIM: 무료 개발자, 채팅 모델 12개 |
| [RUN_GROQ.ko.md](RUN_GROQ.ko.md) | Groq: 무료 플랜 한도, signup_blocked 대처, TTS/STT/가드 |
| [RUN_OPENROUTER.ko.md](RUN_OPENROUTER.ko.md) | OpenRouter: `:free` 모델, ZDR, 판정 엔드포인트 |
| [RUN_CLOUDFLARE.ko.md](RUN_CLOUDFLARE.ko.md) | Cloudflare Workers AI: 계정 ID, 무료 할당 |
| [RUN_EXAONE.ko.md](RUN_EXAONE.ko.md) | 엑사원: 무료 키, 공급자 |

## 임대 계열 (무료 임대 GPU/TPU)

| 문서 | 내용 |
|---|---|
| [INSTALL_AND_USE_256K.ko.md](INSTALL_AND_USE_256K.ko.md) | Kaggle(Qwen4) + Colab(Inkling) Strata 256K, 5개 언어 |
| [SETUP_256K.ko.md](SETUP_256K.ko.md) | 256K 런북: 메모리 계획, Kaggle + Colab 절차 |
| [KAGGLE_SPECS.ko.md](KAGGLE_SPECS.ko.md) | Kaggle 무료 GPU 실측 사양 |
| [KAGGLE_TPU.ko.md](KAGGLE_TPU.ko.md) | Kaggle TPU v5e-8: 사양, Persona, 커널 |
| [RUN_COLAB.ko.md](RUN_COLAB.ko.md) | Colab CLI 설정 + 실측 |

## 로컬 / 런처 계열

- 로컬 모델 설정은 `local-ai/`와 `universal-guides/`에 있다
  (언어 / 이미지 / 동영상 / 음성 / 음악).
- `tools/launch_all.py`는 구버전(원래 여섯 출처만). 버튼 런처가 11개
  섹션을 모두 커버한다.

## 규칙

- 모든 `RUN_*` 안내서는 맨 앞에 데이터 조건(프롬프트 학습 / 보존)과
  OpenCode 데이터 조건이 들어 있다.
- 한국어 쌍은 `.ko.md` 접미사. README는 English / 한국어 / 日本語 /
  简体中文 / 繁體中文로 있다.
- 문서의 수치는 표기된 날짜에 핑으로 확인한 값이다. 한도가 바뀌었으면
  다시 확인하고 쓴다.
