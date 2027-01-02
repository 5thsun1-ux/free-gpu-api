# 실행 — Colab (무료 GPU, Strata 256K)

**[English](RUN_COLAB.md)** | 한국어

Colab 무료 T4, **Inkling-2-Mini `SQ-10`을 256K 컨텍스트**로 서빙합니다(실측
20.37–20.58 tok/s, TTFT 약 1초). Qwen4는 Colab의 12 GiB RAM에 너무 빠듯합니다.

## 실측 (2026-12-27)

| | |
|---|---|
| 모델 | `inkling-2-mini` / `SQ-10` (10.47 GB, VRAM 100%, FP8 KV + 호스트 KV 오프로드 4.29 GiB) |
| 속도 | 256K에서 20.37–20.58 tok/s, TTFT 약 1초 |
| 장문 컨텍스트 | 43,265 토큰 프롬프트, TTFT 113.49초, 암호문 회상 성공 |
| GPU | 12,999 MiB / 15,360 MiB |

## 1. CLI 설치 (한 번)

```powershell
python -m venv .venv-colab
.\.venv-colab\Scripts\python.exe -m pip install --upgrade pip google-colab-cli
.\.venv-colab\Scripts\colab.exe login
```

`login`은 원격 OAuth(코드 복사 붙여넣기)입니다. Windows는 공식 미지원이지만
venv로 동작하고, 토큰은 OS 키링에 저장됩니다.

## 2. T4 세션 시작

```powershell
.\.venv-colab\Scripts\colab.exe new -s strata-t4 --gpu T4
.\.venv-colab\Scripts\colab.exe sessions
```

## 3. 런너 업로드·실행

```powershell
.\.venv-colab\Scripts\colab.exe upload -s strata-t4 colab\serve_strata_colab.py /content/serve_strata_colab.py
.\.venv-colab\Scripts\colab.exe exec -s strata-t4 -f colab\colab_launch_server.py
```

포트는 **8081**입니다(Colab VM에서 8080은 `node`가 점유).

## 4. 엔드포인트 폴링 후 OpenCode 연결

```powershell
.\.venv-colab\Scripts\colab.exe exec -s strata-t4 -f colab\colab_poll.py
```

`PUBLIC_URL` / `API_KEY`를 읽은 뒤:

```powershell
.\.venv\Scripts\python.exe colab\update_opencode_colab.py <PUBLIC_URL> <API_KEY> inkling-2-mini-sq-10
```

또는 GUI: `tools/api_buttons.py` → 9 · Colab → **연결 신청**(2–4단계 자동).

## ToS (정직하게)

무료 등급: 노트북 UI 우회 웹 UI 상호작용, SSH/원격 데스크톱, 대화형 컴퓨팅과
무관한 웹 서비스 제공 금지. 런타임은 예고 없이 종료될 수 있으니 단기 대화형
실행만. 원격 Python 스크립트는 UTF-8 **무 BOM**이어야 합니다.
