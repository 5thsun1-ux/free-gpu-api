# Kaggle TPU v5e-8 — 무료 임대 TPU

**[English](KAGGLE_TPU.md)** | 한국어

노트북 → **Settings → Accelerator → TPU v5e-8**. GPU와 **별도의 무료
쿼터 풀**입니다: **GPU 주 30시간 + TPU 주 20시간 = 합산 주 50시간**까지
(매주 토요일 오전 9시 KST / 00:00 UTC 리셋). 최대 세션: GPU 12시간,
**TPU 9시간**. TPU는 **Persona 신분증 인증**이 추가로 필요합니다(GPU는
휴대폰 인증만). 실행 시간 1시간당 쿼터 1시간 차감 — 2장 GPU든 8개 칩이든 같습니다.

## 스펙 (v5e-8, 호스트 1대 / VM 1대)

| | |
|---|---|
| 칩 | v5e 8개, 2×4 슬라이스, 단일 호스트 |
| 메모리 | **HBM2 128 GB** (16 GB × 8), 칩당 대역폭 약 819 GB/s, 합산 약 6.55 TB/s |
| 연산 | bf16 **1,576 TFLOPS** (197 × 8); int8 칩당 약 393–394 TOPS |
| 호스트 VM | `ct5lp-hightpu-8t` — vCPU 224, RAM 384 GB, NUMA 노드 2개 (GKE API) |

T4 ×2(32 GB GDDR6, 약 640 GB/s, 약 130 TFLOPS, 주 30시간) 대비 하드웨어
체급은 압도적이지만, CUDA 전용 툴킷은 안 돕니다: Strata, llama.cpp, GGUF,
EXL2, bitsandbytes, AWQ, FlashAttention 불가. 대신 JAX / TorchTPU /
vLLM-TPU / SGLang-TPU를 씁니다.

## 공식 엔진

| 엔진 | 비고 |
|---|---|
| **vLLM-TPU / vLLM-JAX** (`tpu-inference`) | 가장 널리 쓰이는 서빙 엔진; 네이티브 TorchTPU 백엔드 |
| **SGLang-TPU / SGLang-JAX** | RadixAttention 캐싱, 구조화된 출력 |
| **TorchTPU** (`torch.device("tpu")`) | 표준 PyTorch 코드, eager 또는 `torch.compile(backend="tpu")` |
| **MaxText / Tunix** (JAX 네이티브) | 파인튜닝 / 사전학습 / RL |

## 128 GB HBM에 맞는 모델 (TP=8, 기본 bf16)

| 패밀리 | 예시 | 적재 |
|---|---|---|
| **Muse Glimmer 1.5** | **meta-models/Muse-Glimmer-1.5-30B** (29.6B Dense + Vision) | **1순위: bf16 약 59 GB로 HBM의 절반도 안 씀, 1M 컨텍스트 KV 여유. 이 커널의 기본값.** |
| Qwen4 | Qwen/Qwen4-35B-A3B (총 57B: 35B MoE + 20B N-gram + 2B MTP) | bf16 약 114 GB로 빠듯. **INT8(약 57 GB)** 사용 또는 vLLM-TPU의 `qwen4_moe` N-gram 샤딩 확인 먼저. |
| Gemma 4 / 3 | Gemma 4 31B, Gemma 4 26B-A4B (MoE), Gemma 3 27B | bf16 풀로드(약 54–62 GB) |
| Qwen 3 / 3.5 / 3.8 | Qwen3-30B-A3B, Qwen3-32B, Qwen3.8-27B | bf16 풀로드; Qwen3.8-27B 약 130 tok/s 기록(kaggle-tpu-lab) |
| 비추천 | NemoChonk-Nano-95B-A7B (MXFP4 + CUDA/Triton 스파스-MQA 포크), GLM-5.4 (754B) | CUDA 커널 의존 / 8비트도 750 GB 초과 |
| Llama 3.1 / 3.3 | 8B(TP=2), 70B(int8/fp8 W8A8만) | 70B bf16은 140 GB로 128 GB 초과 |
| 초대형 MoE(실험) | GLM-5.3-Flash(320B), DeepSeek-R1, Kimi-K2.6, gpt-oss-120b | 3–4비트 + int8 혼합 양자화, 커스텀 JAX 커널 필요 |

대략 규칙: bf16 약 32B 이하, int8/fp8 약 70B 이하가 안정권. 첫 실행은
패키지 설치 + XLA 컴파일에 10~20분; `JAX_COMPILATION_CACHE_DIR`로 캐시 재사용.

## Persona 신분증 인증 (TPU 전용)

TPU 접근에는 **Persona** 플랫폼을 통한 일회성 신분증 인증이 필요합니다
(Kaggle 스태프 발표, 2026년 1월). 로그인·휴대폰 인증과 별개입니다.

1. 로그인한 브라우저에서 <https://www.kaggle.com/settings?show-verification-modal=1> 열기.
2. Persona 안내대로 **신분증 문서**와/또는 **실시간 얼굴 확인(셀피)** 하기 — 본인이 직접, 상태는 계정 설정에서만 보이는 비공개 항목입니다.
3. 상금 대회용으로 이미 인증했으면 다시 할 필요 없습니다.

TPU가 QUEUED로만 머물거나 회색이면 먼저 인증한 뒤 Settings → Accelerator →
TPU v5e-8를 다시 고르세요. 로그인만으로는 안 됩니다.

## 이 저장소 TPU 커널 실행

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe kernels push -p kernels\kaggle-tpu-v5e8 --accelerator TpuV5E8
.\.venv\Scripts\kaggle.exe kernels status your-kaggle-username/kaggle-tpu-v5e8
.\.venv\Scripts\kaggle.exe kernels logs your-kaggle-username/kaggle-tpu-v5e8
```

`kernels/kaggle-tpu-v5e8/serve_tpu.py`가 `jax.devices()`를 프로브하고
`tpu-inference`를 설치한 뒤 `meta-models/Muse-Glimmer-1.5-30B`(bf16,
`TPU_MODEL`로 변경 가능 — 예: INT8 Qwen4 빌드)를 8080 포트에서 Cloudflare
터널 뒤로 서빙하고 `PUBLIC_URL` / `API_KEY`를 출력합니다. **실제 TPU
세션에서 미검증** — 첫 실행은 프로브 + 설치 확인용입니다. 종료는
`kaggle kernels delete`.

## TPU vs T4 ×2 고르는 기준

- **TPU v5e-8**: 30B 이상 bf16/int8, 긴 컨텍스트, 빠른 배치 추론 — JAX/vLLM-TPU 세팅 감수 가능할 때.
- **T4 ×2**: GGUF/양자화, llama.cpp / Strata, 복붙 코드 — 생태계가 훨씬 쾌적.
- 디버깅은 CPU/T4에서 먼저, TPU 대기열·쿼터는 실제 실행에만 쓰세요.
