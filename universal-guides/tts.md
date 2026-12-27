# Qwen3-TTS (음성 합성) — 지시서 (범용)

> **대상**: 로컬 TTS "Qwen3-TTS 1.7B CustomVoice" (PyTorch 백엔드) — **어느 PC에서든 설치·운영**
> **문서 버전**: 2026-12-26 (범용판 1.0)
> **먼저 읽을 것**: [`00-common-guide.md`](00-common-guide.md) — 변수(`$AI`, `$Out`), 동시 실행 금지, PowerShell BOM 규칙, 경로 수정 표
> **검증 환경**: Windows 11 · AMD Radeon 760M iGPU(gfx1103) · RAM 16GB · ROCm 10.1 · Python 3.13 · qwen-tts 0.1.1

이 문서의 모든 명령은 **PowerShell** 기준이며, 먼저 아래 3줄을 실행한 상태를 가정합니다.

```powershell
$AI = "D:\AI"; $Out = "$AI\output"
New-Item -ItemType Directory -Force -Path $Out | Out-Null
```

---

## 1. 개요

**Qwen3-TTS**는 알리바바 Qwen 팀의 텍스트→음성(TTS) 모델입니다. 텍스트를 넣으면 한국어 등 10개 언어로 음성을 생성하며, 화자 선택과 말투 지시(`--instruct`)를 지원합니다.

- **모델**: `Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice` (Apache 2.0) — 한국어 화자 **Sohee** 포함 화자 9종
- **패키지**: `qwen-tts` (PyPI) — `Qwen3TTSModel` API, Gradio 웹 데모 포함
- **입출력**: 24kHz WAV (모노, 16bit)
- **메인 스크립트**: `tts.py` (CLI)
- **선택 기능**: Gradio 웹 데모(포트 8000), Windows 바탕화면 아이콘(시작/종료), 자동 테스트 스크립트
- **속도**: GPU 성능에 크게 좌우됩니다. 원 제작 PC(760M iGPU)에서는 약 20x 실시간(1분 오디오 ≈ 20분 생성)이었고, NVIDIA 전용 GPU는 보통 훨씬 빠릅니다. **본인 PC에서 첫 합성 시간을 재어 기준을 잡으세요.**

### 요구 사항과 검증 상태

| 항목 | 최소 / 권장 | 비고 |
|---|---|---|
| OS | Windows 10/11 · Linux · macOS | CLI(`tts.py`)는 OS 무관(PyTorch가 도는 곳). 웹 데모도 패키지 기본 제공 |
| Python | 3.9~3.13 (검증: **3.13**) | `uv`로 3.13 venv를 만드는 것을 권장. (ACE Music은 3.14를 쓰므로 venv를 분리) |
| GPU | NVIDIA CUDA / AMD ROCm / CPU | 검증: AMD 760M iGPU(ROCm 10.1). NVIDIA·Linux ROCm·CPU는 **미검증(일반 경로)** |
| Apple silicon | CPU로만 동작 | `tts.py`의 `--device`는 `auto`/`cuda`/`cpu`만 지원 → MPS 자동 감지 없음. Apple GPU 가속을 쓰려면 코드 수정 필요(미검증) |
| RAM | 8GB 최소, **16GB 권장** | 실행 시 약 4GB(bf16 가중치 3.4GB + 오버헤드). 다른 로컬 AI와 동시 실행 금지 |
| 디스크 | 약 10GB 여유 | venv(torch 포함 약 4GB+) + 모델 4.21GB (+선택 토크나이저 0.64GB) |
| 사전 도구 | `uv` (없으면 설치) | 모델 다운로드는 `huggingface_hub`(venv에 포함) |

| 환경 | 상태 |
|---|---|
| Windows 11 + AMD ROCm(760M iGPU) + RAM 16GB + Python 3.13 | **실동작 검증** — 합성 성공, 19~23x 실시간 |
| NVIDIA CUDA (Windows/Linux) | **미검증(일반 경로)** — PyTorch CUDA 휠 설치 후 같은 `tts.py` 사용 |
| AMD + Linux (ROCm) | **미검증(일반 경로)** — PyTorch ROCm 휠 설치 |
| CPU only | 동작하지만 매우 느림(모델 로드·합성 모두 수 분~수십 분). 검증용 |

---

## 2. 설치

> 전체 소요: 네트워크 속도에 따라 **30분~2시간** (모델 4.21GB + PyTorch 약 2GB+). 모든 명령은 PowerShell.

### 2.1 uv 설치 (없으면)

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
& "$env:USERPROFILE\.local\bin\uv.exe" --version
```
`uv`가 이미 PATH에 있으면 `uv`만 써도 됩니다. 아래에서는 전체 경로 대신 `uv`로 표기합니다(없으면 `& "$env:USERPROFILE\.local\bin\uv.exe"`로 바꿔 실행).

### 2.2 작업 폴더 + Python 가상환경

```powershell
$ttsRoot = "$AI\tts-local"
New-Item -ItemType Directory -Force -Path $ttsRoot | Out-Null
Set-Location $ttsRoot
uv venv venv --python 3.13
```
`venv\pyvenv.cfg`의 `home`이 uv가 관리하는 CPython 3.13을 가리키면 정상.

### 2.3 PyTorch 설치 (GPU에 맞게 하나만)

**중요**: `qwen-tts`보다 **PyTorch를 먼저** 설치하세요. `qwen-tts`는 torch를 직접 고정하지 않아, 나중에 패키지를 설치해도 이미 깔린 torch를 유지합니다.

```powershell
$py = "$ttsRoot\venv\Scripts\python.exe"
```

**A) NVIDIA CUDA (Windows/Linux)** — PyTorch 공식 설치 선택 페이지에서 본인 드라이버/CUDA에 맞는 인덱스를 확인해 설치합니다. 예:
```powershell
uv pip install --python $py torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
# ↑ cu128 은 예시입니다. 2026년 기준 최신 CUDA 빌드는 https://pytorch.org/get-started/locally/ 에서 확인하세요.
```

**B) AMD Linux (ROCm)** — PyTorch 공식 ROCm 휠 인덱스 사용. 예:
```bash
uv pip install --python venv/bin/python torch torchvision torchaudio --index-url https://download.pytorch.org/whl/rocm6.4
# ↑ rocm6.4 는 예시. 본인 ROCm 버전에 맞는 인덱스를 PyTorch 문서에서 확인
```

**C) AMD Windows (ROCm)** — AMD의 `whl-next` 인덱스에서 **본인 GPU 아키텍처 전용 wheel**을 받습니다. 아래는 원 제작 PC(gfx1103)에서 검증된 조합입니다.
```powershell
uv pip install --python $py `
  "torch[device-gfx1103]==2.14.0+rocm10.1.0" `
  "torchvision[device-gfx1103]==0.29.0a0+rocm10.1.0" `
  "torchaudio==2.11.0.3+rocm10.1.0" `
  --index-url https://stable.repo.amd.com/rocm/whl-next/
```
- `gfx1103`은 원 제작 PC의 GPU 아키텍처입니다. 다른 AMD GPU는 `device-gfx####`와 버전을 AMD 문서/인덱스에서 확인해 바꾸세요. ROCm on Windows는 지원 GPU가 제한적이며, 미지원 카드라면 Linux(ROCm)나 CPU를 쓰세요.
- `HSA_OVERRIDE_GFX_VERSION` 환경변수는 이 wheel에서 설정하지 않습니다(설정하면 오히려 문제가 될 수 있음).

**D) CPU 전용** — 기본 PyPI torch:
```powershell
uv pip install --python $py torch torchvision torchaudio
```

**GPU 인식 확인:**
```powershell
& $py -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'cpu')"
# NVIDIA/ROCm 기대: 버전 True <GPU 이름>   /  CPU 기대: ... False cpu
```
PyTorch의 ROCm 빌드는 CUDA API 호환 레이어를 쓰므로 AMD에서도 `torch.cuda.is_available()`이 `True`로 나옵니다.

### 2.4 qwen-tts 패키지 설치

```powershell
uv pip install --python $py qwen-tts
& $py -c "import qwen_tts, importlib.metadata as m; print(qwen_tts.Qwen3TTSModel, m.version('qwen-tts'))"
# 기대: <class 'qwen_tts.inference.qwen3_tts_model.Qwen3TTSModel'> 0.1.1 (또는 최신)
```
주요 의존 패키지: `transformers`, `accelerate`, `gradio`, `librosa`, `soundfile`, `sox`(파이썬 바인드), `onnxruntime`, `einops`.

> **무해한 경고 2개**: ① `'sox' is not recognized ...` — pip `sox` 패키지가 시스템 SoX 바이너리를 못 찾는 경고로 합성에는 영향 없음. ② `Warning: flash-attn is not installed` — flash-attn이 없으면 SDPA/eager로 자동 대체. 무시 가능(flash-attn은 선택).

### 2.5 모델 다운로드

**필수는 본체 저장소 1개**입니다. 12Hz 오디오 토크나이저는 본체 저장소 안 `speech_tokenizer\`에 들어 있고 `from_pretrained()`가 자동으로 읽습니다. `Qwen/Qwen3-TTS-Tokenizer-12Hz` 단독 저장소는 선택(약 0.64GB, `tts.py`에는 불필요)입니다.

```powershell
$modelDir = "$ttsRoot\models\Qwen3-TTS-12Hz-1.7B-CustomVoice"
New-Item -ItemType Directory -Force -Path $modelDir | Out-Null
& $py -c "import sys; from huggingface_hub import snapshot_download; snapshot_download('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice', local_dir=sys.argv[1]); print('download complete')" $modelDir
```
완료 확인: `$modelDir\config.json`과 `$modelDir\speech_tokenizer\config.json` 존재. (이어받기 지원, 약 4.21GB)

### 2.6 설치 검증 (스모크 테스트)

```powershell
& $py "$ttsRoot\tts.py" --text "테스트 음성입니다" --speaker Sohee --language Korean `
  --model $modelDir --out "$Out\smoke-test.wav"
```
성공 기준: `$Out\smoke-test.wav` 생성 + 아래 형태의 출력:
```
[tts] device=cuda:0 dtype=torch.bfloat16 attn=sdpa      (CPU면 device=cpu)
[tts] 모델 로드 완료 (약 ...초)
[tts] 오디오 길이: X.XX초 / 생성 시간: XX초 / 샘플레이트: 24000Hz / 실시간 배율: XX.xx
```
실패하면 2.3(GPU 인식) / 2.4(패키지) / 2.5(모델) 단계로 돌아갑니다.

---

## 3. 환경변수 (선택)

**필수 환경변수는 없습니다.** 원하면 설정할 수 있는 값:

| 변수 | 값 | 효과 |
|---|---|---|
| `TORCH_ROCM_AOTRITON_ENABLE_EXPERIMENTAL` | `1` | AMD GPU에서 attention 실험 경로 활성화. 실측 편차 범위(19.7x vs 22.6x)로 효과 미미 |
| `HF_HUB_OFFLINE` | `1` | HuggingFace 오프라인 모드(모델이 로컬에 있으면 불필요) |

> `qwen-tts`를 업데이트한 뒤에는 PyTorch가 ROCm/CUDA 빌드 그대로인지 확인하세요: `& $py -c "import torch; print(torch.__version__)"`.

---

## 4. 음성 합성 실행

### 4.1 tts.py (메인)

```powershell
& $py "$ttsRoot\tts.py" --text "합성할 문장" --model $modelDir --out "$Out\hello.wav"
```

> `tts.py` 상단의 `MODEL_DIR`·`DEFAULT_OUT` 기본값은 **원 제작 PC 경로**입니다. 다른 PC에서 복사해 쓸 때는 두 값을 본인 경로로 고치거나(권장), 위처럼 실행할 때마다 `--model`·`--out`을 지정하세요. `--model`·`--out`을 생략하면 원 제작 PC 경로를 찾아 실패합니다.

| 옵션 | 기본값(스크립트) | 설명 |
|---|---|---|
| `--text` | (필수) | 합성할 텍스트 |
| `--speaker` | `Sohee` | 화자(5장 표) |
| `--language` | `Korean` | 언어 (`Auto`면 자동 감지) |
| `--instruct` | (비어있음) | 말투 지시문, 예: "속도를 매우 느리게" |
| `--out` | (원 제작 PC 경로) | 출력 wav 경로. **본인 `$Out` 경로를 지정** |
| `--device` | `auto` | `auto`/`cuda`/`cpu` — auto는 CUDA/ROCm이 인식되면 GPU, 아니면 CPU |
| `--attn` | `auto` | `auto`(=sdpa)/`sdpa`/`eager`/`flash` — `flash`는 flash-attn을 설치한 환경에서만 |
| `--model` | (원 제작 PC 경로) | 모델 디렉터리. **본인 `$modelDir`을 지정** |

예시:
```powershell
# 한국어 여성 목소리 (기본)
& $py "$ttsRoot\tts.py" --text "안녕하세요. 반갑습니다." --model $modelDir --out "$Out\greeting.wav"

# 영어 남성 목소리
& $py "$ttsRoot\tts.py" --text "Hello, world." --speaker Ryan --language English --model $modelDir --out "$Out\hello_en.wav"

# 말투 지시 (생성 파라미터: temperature 0.9, top_k 50, repetition_penalty 1.05)
& $py "$ttsRoot\tts.py" --text "천천히 설명하겠습니다." --instruct "말투를 매우 느리고 차분하게" --model $modelDir --out "$Out\slow.wav"

# CPU로 강제 (매우 느림, 검증용)
& $py "$ttsRoot\tts.py" --text "CPU 테스트" --device cpu --model $modelDir --out "$Out\cpu-test.wav"
```

### 4.2 qwen-tts-demo (Gradio 웹 UI, 선택)

```powershell
& "$ttsRoot\venv\Scripts\qwen-tts-demo.exe" -c $modelDir --port 8000
# 브라우저: http://127.0.0.1:8000
```
- 포트 8000은 다른 도구(영상 공방의 자동 점검)가 "TTS 데모 실행 중"으로 인식하는 포트입니다. 끝나면 종료하세요.
- 웹 UI를 쓰는 동안에는 다른 무거운 로컬 AI를 켜지 마세요.

### 4.3 바탕화면 아이콘 (Windows, 선택)

원 제작 PC의 `tools\`에는 "Qwen3 TTS"(웹 데모 시작) / "Qwen3 TTS 종료"(포트 8000 리스너 종료) 아이콘을 만드는 `make-shortcut.ps1`이 있습니다.

| 아이콘 | 동작 |
|---|---|
| **Qwen3 TTS** | 데모를 콘솔 창 없이 시작 → 서버 대기(최대 5분) → 브라우저 자동 오픈 |
| **Qwen3 TTS 종료** | 포트 8000 리스너 종료 → 모델 메모리 해제 |

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$ttsRoot\tools\make-shortcut.ps1"
```
- 다른 PC에서 쓰려면 `tools\tts-test.ps1`, `diag-attn.ps1`, `start-tts.ps1`, `stop-tts.ps1`, `make-shortcut.ps1`의 경로(`$root`, `$ttsRoot`, `$outDir`, `$log`)를 먼저 수정해야 합니다(공통 안내 8.3).
- `start-tts.ps1`은 `llama-server` 프로세스가 실행 중이면 경고창을 띄우고 시작하지 않습니다(원 제작 PC의 RAM 규칙). 다른 PC에서 이 동작이 불필요하면 해당 검사를 지우세요.
- 아이콘 캡션이 깨져 보이면 `make-shortcut.ps1`이 BOM 없이 실행된 경우입니다. 이 파일은 UTF-8 **BOM**으로 저장해야 합니다.

---

## 5. 화자(Speaker)와 언어

CustomVoice 모델이 기본 제공하는 화자 9종:

| 화자 | 보이스 | 모국어 |
|---|---|---|
| **Sohee** | 따뜻한 한국어 여성 목소리(감정 풍부) | **한국어** |
| Vivian | 밝고 약간 도발적인 젊은 여성 | 중국어 |
| Serena | 따뜻하고 부드러운 젊은 여성 | 중국어 |
| Uncle_Fu | 중년 남성, 낮은 음색 | 중국어 |
| Dylan | 젊고 명확한 베이징 남성 | 중국어(베이징 방언) |
| Eric | 활기찬 청두 남성, 약간의 거친 빛 | 중국어(사천 방언) |
| Ryan | 리듬감이 강한 남성 | 영어 |
| Aiden | 산뜻한 미국 남성 | 영어 |
| Ono_Anna | 영락없는 일본 여성 | 일본어 |

> 화자는 어떤 언어로도 발화할 수 있지만 **모국어 화자 + 모국어** 조합이 최고 품질입니다.
> 목록은 `model.get_supported_speakers()`, `model.get_supported_languages()`로 확인할 수 있습니다.

지원 언어(10종): 중국어, 영어, 일본어, **한국어**, 독일어, 프랑스어, 러시아어, 포르투갈어, 스페인어, 이탈리아어. `--language Auto`면 텍스트로 자동 판단.

---

## 6. 속도와 성능

### 6.1 원 제작 PC 실측 — 참고용 (AMD Radeon 760M iGPU · ROCm 10.1 · 2026-12-26)

| 테스트 | device/attn | 오디오 | 생성 시간 | 실시간 배율 |
|---|---|---|---|---|
| 전체 문장 | cuda(ROCm) / sdpa | 23.2초 | 445.5초 | 19.2x |
| 단문 | cuda(ROCm) / sdpa | 2.8초 | 63.3초 | 22.6x |
| 단문 | cuda(ROCm) / **eager** + experimental 플래그 | 10.6초 | 208.5초 | 19.7x |
| 통합 출력 재검증 | cuda(ROCm) / sdpa | 3.6초 | 72.7초(총 111초) | 20.2x |

- 모델 로드(가중치 GPU 적재)는 약 15~35초(RAM 상태에 따라). 첫 실행은 커널 컴파일로 더 걸릴 수 있습니다.
- **attention 구현을 바꿔도 편차 범위**였습니다.

### 6.2 왜 iGPU에서는 20x인가

1. **아키텍처**: 오디오 토큰당 forward 16회 — 토커 1회 + 서브토커(코드프레딕터) 15회 순차 실행(12Hz 토큰 × 16 코드북 구조).
2. **iGPU 대역폭**: 760M은 전용 VRAM 없이 시스템 RAM을 공유. MIOpen 폴백 커널 경고가 뜨며 성능 저하의 일부.
3. NVIDIA/AMD 전용 GPU는 메모리 대역폭이 커서 같은 작업이 훨씬 빠를 수 있습니다. **본인 환경의 속도는 2.6 스모크 테스트의 `실시간 배율`로 확인하세요.**

### 6.3 실사용 가이드

- 실시간 배율이 `Nx`라면 **1분 오디오 ≈ (60/N)분** 생성입니다. 원 제작 PC(20x)는 1분 오디오 ≈ 20분 → 긴 내용은 잘게 나누거나 배속 재생을 전제로 설계하세요.
- 10x 이상이면 10~20초 단문은 1~2분 수준 → 알림·내레이션 용도로 충분합니다.
- GPU를 기본(`--device auto`)으로 두세요. CPU는 훨씬 느립니다(원 제작 PC에서 모델 로드만 205초).

---

## 7. 자동 테스트 스크립트 (선택, `tools\tts-test.ps1`)

원 제작 PC에서는 `llama-server`(별도 로컬 LLM, `llama-local`)와 TTS를 순차 실행하는 자동 테스트 스크립트를 썼습니다. **다른 PC에 `llama-local`이 없으면 이 스크립트 대신 4.1의 CLI를 직접 실행**하세요.

```powershell
# llama-local 이 있는 원 제작 PC 레이아웃에서만 동작 (경로 수정 후)
powershell -NoProfile -ExecutionPolicy Bypass -File "$ttsRoot\tools\tts-test.ps1"
powershell -NoProfile -ExecutionPolicy Bypass -File "$ttsRoot\tools\tts-test.ps1" -Text "합성할 문장" -Speaker Sohee -Language Korean
```

흐름(원본): llama-server 종료 → `tts.py`로 WAV 생성(GPU 실패 시 CPU 재시도 1회) → llama 라우터 재시작 → 모델 `/health` 확인 → 보고서 작성.
- 보고서: `$ttsRoot\logs\tts-test-report.txt`
- 출력 wav: `$Out\test-synthesized.wav`
- `llama-local`이 없으면 `$ttsRoot\tools\tts-test.ps1`에서 llama 관련 줄(종료·시작·`api-key.txt`·`status.ps1`)을 제거하고, `$ttsRoot`·`$outDir`만 본인 경로로 고쳐 쓰면 단순 합성 테스트 스크립트로 쓸 수 있습니다.

---

## 8. 출력과 로그

| 경로 | 내용 |
|---|---|
| `$Out\*.wav` | 생성된 음성 (24kHz 모노 16bit, 통합 출력 폴더 — 그림·영상·ACE Music과 공통) |
| `$ttsRoot\logs\tts-test-report.txt` | `tts-test.ps1` 보고서(있다면) |
| `$ttsRoot\logs\tts-demo.out` | 웹 데모(Gradio) 표준 출력(아이콘/스크립트로 띄운 경우) |
| `$ttsRoot\logs\tts-stop.log` | 웹 데모 종료 기록 |
| `$ttsRoot\logs\diag.txt`, `diag-attn.txt` | 속도 진단 기록(있다면) |

문제 진단 순서: ① 스크립트 실행 콘솔의 `[tts]` 줄(device/attn/로드·생성 시간) → ② 자동 테스트 보고서(있다면) → ③ GPU 드라이버 오류 메시지. MIOpen/sox/flash-attn 경고는 무시 가능.

---

## 9. 메모리 주의 (반드시 읽을 것)

- TTS 실행 시 약 **4GB** (bf16 가중치 3.4GB + 오버헤드).
- **RAM 16GB PC**: 다른 로컬 LLM 서버(3~6GB), ACE Music(약 5GB), 그림/영상 생성(ComfyUI)과 **동시에 실행하면 안 됩니다.** RAM이 부족하면 GPU 드라이버가 죽습니다(`unspecified launch failure` / `hipErrorLaunchFailure` / CUDA OOM).
- **RAM 8GB PC**: TTS 하나만 켜도 빠듯합니다. 다른 프로그램을 닫고 실행하세요.
- 도구를 바꿀 때는 이전 도구가 완전히 종료됐는지 확인(프로세스·포트) 후 실행하세요.
- TTS 설치·모델 다운로드 자체는 RAM을 거의 쓰지 않으므로, 다른 도구를 켠 상태에서 "설치만" 하는 것은 괜찮습니다(디스크 I/O만).

---

## 10. 트러블슈팅

| 증상 | 원인/대응 |
|---|---|
| `cuda.is_available()` False | GPU용 PyTorch가 아님(2.3). NVIDIA는 CUDA 빌드, AMD는 ROCm 빌드인지 확인. 설치 후 `--device cpu`로 동작하는지 먼저 확인 가능(매우 느림) |
| AMD Windows에서 ROCm torch 설치 실패 | 본인 GPU `gfx####`에 맞는 wheel인지, AMD 인덱스에 해당 버전이 있는지 확인. ROCm on Windows 미지원 카드면 Linux(ROCm) 또는 CPU |
| `ModuleNotFoundError: torch`/`qwen_tts` | `$py`가 `$ttsRoot\venv\Scripts\python.exe`인지, 2.3·2.4 순서로 설치했는지 확인 |
| 모델 없음 / 다운로드 오류 | 2.5의 `$modelDir`에 `config.json`·`speech_tokenizer\config.json`이 있는지 확인. `snapshot_download` 재실행(이어받기) |
| 생성 중 크래시/OOM | RAM 부족 — 다른 로컬 AI 종료 후 실행(9장). `--device cpu`로 우회 가능(느림) |
| `Unsupported languages/speakers` | 화자/언어 이름 오타(5장 표). `--language Auto`로 우회 가능 |
| wav가 무음/잡음 | `--instruct`나 temperature 영향일 수 있음. 기본 파라미터로 재시도 |
| 스크립트 실행 정책 오류 | `powershell -NoProfile -ExecutionPolicy Bypass -File ...`로 실행 |
| 웹 데모가 안 열림/실패 | 콘솔 출력·`logs\tts-demo.out` 확인. 8000 포트에 이미 리스너가 있으면 브라우저만 열리는 구조. `llama-server`가 있으면 시작 스크립트가 경고 후 중단 |
| 스크립트 한글 깨짐/구문 오류 | `.ps1`을 UTF-8 **BOM**으로 저장(공통 안내 7장) |
| 생성 속도가 기대와 다름 | 6.2 참고. 첫 실행은 커널 컴파일로 느릴 수 있고 두 번째부터 빨라짐. `--attn sdpa` 유지 |
| `'sox' is not recognized`, `flash-attn is not installed` | 무해한 경고(2.4) |

---

## 11. 업데이트·재설치

```powershell
Set-Location $ttsRoot
$py = "$ttsRoot\venv\Scripts\python.exe"

# 패키지 업데이트 (PyTorch ROCm/CUDA 빌드 유지 확인 필수)
uv pip install --python $py -U qwen-tts
& $py -c "import torch; print(torch.__version__, torch.cuda.is_available())"

# 모델 재다운로드 (이어받기 — 이미 있으면 스킵)
& $py -c "import sys; from huggingface_hub import snapshot_download; snapshot_download('Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice', local_dir=sys.argv[1])" $modelDir

# 검증 (2.6 스모크 테스트)
& $py "$ttsRoot\tts.py" --text "업데이트 후 테스트" --model $modelDir --out "$Out\smoke-test.wav"
```
> 새 버전의 `qwen-tts`가 나오면 업데이트 후 위 검증을 다시 실행하세요. torch가 PyPI 일반 버전으로 바뀌었다면 2.3 단계로 돌아가 GPU용 torch를 다시 설치합니다.

---

## 12. 파일 목록과 다른 PC 적용

```
$AI\tts-local\
├── venv\                 Python 3.13 + PyTorch(CUDA/ROCm/CPU) + qwen-tts
├── models\
│   └── Qwen3-TTS-12Hz-1.7B-CustomVoice\   모델 본체 (약 4.21GB, speech_tokenizer 내장)
├── tools\
│   ├── tts-test.ps1      자동 테스트(llama-local 연동 — 없으면 제거/수정)
│   ├── diag-attn.ps1     속도 진단(eager vs sdpa)
│   ├── make-shortcut.ps1 바탕화면 아이콘·바로가기 생성(선택)
│   ├── start-tts.ps1 / stop-tts.ps1        웹 데모 시작·종료(선택)
│   ├── start-tts.vbs / stop-tts.vbs        콘솔 없는 실행 래퍼(선택)
│   └── tts.ico / tts-stop.ico              아이콘
├── tts.py                음성 합성 CLI
└── logs\                 보고서·진단 로그
```

| 파일 | 다른 PC에서 바꿀 값 |
|---|---|
| `tts.py` | `MODEL_DIR`, `DEFAULT_OUT` (또는 실행 시 `--model`/`--out` 지정) |
| `tools\tts-test.ps1` | `$ttsRoot`, `$outDir`, llama-local 호출 3곳 |
| `tools\diag-attn.ps1` | `$ttsRoot`, `$outDir`, llama-local 호출 |
| `tools\start-tts.ps1`, `stop-tts.ps1` | `$root`, `$log` |
| `tools\make-shortcut.ps1` | `$root` 및 VBS 안의 스크립트 경로 (실행하면 `.vbs`·바로가기 재생성) |

**다른 PC 설치 체크리스트**
- [ ] `uv` 설치, `$AI\tts-local`에 Python 3.13 venv 생성
- [ ] GPU에 맞는 PyTorch 설치 → `torch.cuda.is_available()` 확인 (CPU면 False로 정상)
- [ ] `qwen-tts` 설치 → import 확인
- [ ] 모델 본체 다운로드 → `speech_tokenizer\config.json` 확인
- [ ] `tts.py` 경로 수정 후 `$Out\smoke-test.wav` 생성 확인, 실시간 배율 기록
- [ ] (선택) 웹 데모·아이콘 스크립트는 경로 수정 후 사용. BOM 규칙 준수

---

## 13. 변경 이력

| 날짜 | 내용 |
|---|---|
| 2026-12-26 | 범용판 1.0 최초 작성 — 원 제작 PC 지시서(2026-12-26 작성, 출력 통합 반영)를 특정 PC 값 없이 재구성. GPU별 PyTorch 설치 경로, 검증 상태, 명시적 `--model`/`--out` 사용, 다른 PC 적용 체크리스트 추가 |

*원 제작 PC의 실측 기록과 상세 변경 이력은 상위 폴더의 `TTS 지시서.md`(이 PC 기준판)에 있습니다.*
