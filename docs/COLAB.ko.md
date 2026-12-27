# Colab (무료 GPU) — Strata 256K

**[English](COLAB.md)** | 한국어

공식 `google-colab-cli`로 Google Colab의 무료 T4를, Strata가
**Inkling-2-Mini `SQ-10`을 256K 컨텍스트**로 서빙합니다.

## 실측 (2026-12-27)

| | |
|---|---|
| 모델 | `inkling-2-mini` / `SQ-10` (10.47 GB, VRAM 100%, FP8 KV + 호스트 KV 오프로드 4.29 GiB) |
| 속도 | 256K에서 20.37–20.58 tok/s, TTFT 약 1초 |
| 긴 컨텍스트 | 프롬프트 43,265토큰, TTFT 113.49초, 패스프레이즈 회상 성공 |
| GPU | 12,999 MiB / 15,360 MiB |

Qwen4-35B-A3B는 Colab의 12 GiB RAM에 너무 빠듯해서 Colab은 Inkling을 씁니다.

## 설치

1. venv에 `google-colab-cli` 설치(`pip install google-colab-cli`). Windows는 공식 미지원이지만 venv로 동작합니다.
2. `colab login` — 원격 OAuth(코드 복사 붙여넣기). 토큰은 OS 키링에 저장됩니다.
3. `colab new -s strata-t4 --gpu T4`.
4. `colab/serve_strata_colab.py` 업로드·실행(포트 **8081** — 8080은 `node`가 점유). `PUBLIC_URL` / `API_KEY`를 폴링한 뒤 `colab/update_opencode_colab.py`로 OpenCode 갱신.
5. 또는 GUI: `tools/api_buttons.py` → 4 · Colab → **연결 신청**.

## 정직한 ToS 주의

무료 등급: 노트북 UI를 우회한 웹 UI 상호작용, SSH/원격 데스크톱, 대화형 컴퓨팅과 무관한 웹 서비스 제공 금지. 런타임은 예고 없이 종료될 수 있으니 단기 대화형 실행용으로, 24/7이 아니라면 Kaggle이 안정적입니다.

원격 Python 스크립트는 UTF-8 **무 BOM**이어야 합니다(PowerShell 5.1 `Set-Content -Encoding UTF8`은 BOM을 써서 `SyntaxError`가 납니다).
