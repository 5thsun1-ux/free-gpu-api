# Kaggle 무료 GPU — 측정된 컴퓨터 사양

**[English](KAGGLE_SPECS.md)** | 한국어

실제 커널 실행 기록(2026-12-26)과 256K 메모리 플래너에서 가져온 사양입니다.
"실측" = Strata 설치기/커널 로그가 찍은 값, "플래너/문서 기준" = 플래너 입력이나
Kaggle 공개 한도(로그에서 직접 프로브한 값이 아님).

## 실측 (커널 로그, `kernels/kaggle-strata-qwen4`)

| 항목 | 값 |
|---|---|
| OS / 아키텍처 | Linux x86_64 (`linux-x86_64`) |
| GPU | **NVIDIA Tesla T4 2장** — 설치기 출력: `This computer: Linux x86_64 (linux-x86_64), graphics: 2 x NVIDIA Tesla T4` |
| GPU 선택 | GPU 1이 메인(`--gpu 0`), GPU 2는 꺼짐(`--gpu 1`). 커널은 T4 **1장** 사용 |
| Strata Terminal | 0.1.94 (92 MB, 체크섬·서명 검증) |
| Strata 엔진 | Qwen4 엔진 0.1.94, 패키지 `linux-x86_64-cuda-cuda13` (638 MB) |
| 모델 다운로드 | Qwen4-35B-A3B `GSQ-RCO-IQ2_S`, **36.0 GB** (`Getting the model files: 0.0 of 36.0 GB`) |
| cloudflared | Linux amd64, 38.8 MB |

## 플래너/문서 기준 (직접 프로브 아님)

| 항목 | 값 | 출처 |
|---|---|---|
| T4 VRAM | **15 GiB (15,360 MiB)** | Kaggle 무료 T4 등급; 플래너 입력 `kv_spill_plan(15, 29, 262144, kv="int8")` |
| 호스트 RAM | **약 29 GB** | 플래너 입력(`29`); [SETUP_256K.ko.md](SETUP_256K.ko.md) 참조 — Colab 12 GiB와 대조 |
| 256K KV 계획 | 총 2.949 GiB(int8): VRAM에 32,768 토큰 윈도우(0.693 GiB) + 호스트 RAM으로 **2.578 GiB 오프로드** | `kv_spill_plan` / `hot_expert_floor` |
| 쿼터 | **주 30 GPU 시간**, QUEUED 시간 미소모, 동시 GPU 세션 최대 2개 | Kaggle 무료 등급(`kaggle quota`: 2026-12-27 기준 잔여 30.00h) |
| 커널 최대 실행 시간 | 12시간 | Kaggle 커널 한도 |

## 측정 성능

| 컨텍스트 | 결과 |
|---|---|
| 32K (2026-12-26) | 840 토큰 / 12.36초 ≈ **68 tok/s**, TTFT 0.5–1.3초 |
| 256K | 미측정 — 커널이 75분+ QUEUED, 이후 사용자가 종료 |

## 알 수 없는 것

- Kaggle 워커의 `free -h` 호스트 RAM 실측값(찾은 로그에 없음; 약 29 GB는 플래너/문서 기준)
- CPU 코어 수 / 디스크 용량(로그에서 프로브 안 됨)
- Kaggle의 드라이버 버전(문서의 `580.82.07`은 **Colab** 프로브 출력)

직접 프로브하려면 커널에서:

```bash
nvidia-smi
free -h
df -h
nproc
python3 --version
```
