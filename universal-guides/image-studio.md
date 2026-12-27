# ComfyUI 그림 공방 — 지시서 (범용)

> **대상**: ComfyUI를 감싼 로컬 이미지 생성 GUI "그림 공방" — **어느 Windows PC에서든 설치·운영**
> **문서 버전**: 2026-12-26 (범용판 1.0)
> **먼저 읽을 것**: [`00-common-guide.md`](00-common-guide.md) — 변수(`$AI`, `$Comfy`, `$Out`), 동시 실행 금지, PowerShell BOM 규칙, 경로 수정 표
> **검증 환경**: Windows 11 · AMD Radeon 760M iGPU(gfx1103) · RAM 16GB · ROCm 10.1 · ComfyUI 0.49

이 문서의 모든 명령은 **PowerShell** 기준이며, 먼저 아래 3줄을 실행한 상태를 가정합니다.

```powershell
$AI = "D:\AI"; $Comfy = "$AI\ComfyUI_windows_portable"; $Out = "$AI\output"
New-Item -ItemType Directory -Force -Path $Out | Out-Null
```

---

## 1. 개요

**그림 공방**은 ComfyUI(노드 기반 이미지 생성 엔진)를 감싼 Windows용 GUI입니다.
노드 편집기·워크플로우 파일을 만질 필요 없이, **모델·LoRA·크기를 버튼으로 고르고 프롬프트만 적으면** 그림이 생성됩니다.

| 기능 | 내용 |
|---|---|
| 모델 | **Anima 1.1**(애니/일러스트, Turbo LoRA 4스텝) · **MOSS SFT**(실사/사진, 2스텝 증류 LoRA) |
| LoRA 제어 | 모델별 LoRA 켜기/끄기 + 세기 슬라이더(0.0~2.0) |
| 크기 | 비율 버튼 6종 + 가로/세로 직접 입력(256~2048, 16의 배수) |
| 시드·배치 | 랜덤/고정, 1~50장 연속 생성(시드 +1) |
| 프롬프트 | 동적 프롬프트 `{a\|b}` + 파일 와일드카드 `__style__` |
| 자동화 | GUI 없이 도는 `comfy_worker.py`, GUI 자체 테스트(`-TestGenerate`), `install.ps1` |

### 요구 사항과 검증 상태

| 항목 | 최소 / 권장 | 비고 |
|---|---|---|
| OS | Windows 10/11 64비트 | GUI는 WinForms + WScript. Linux/macOS는 ComfyUI 웹 UI/CLI만(미검증) |
| PowerShell | 5.1 이상 | 스크립트는 5.1 기준 |
| GPU | NVIDIA CUDA 8GB+ VRAM 권장 / AMD ROCm (Linux, 또는 Windows ROCm 포터블) | **원 제작 PC는 AMD 760M iGPU(공유 RAM)** — 그림 생성 실동작 검증됨 |
| RAM | 16GB 이상 권장 (32GB면 MOSS 여유) | MOSS는 텍스트 인코더만 9GB. Anima는 훨씬 가벼움 |
| 디스크 | ComfyUI + 모델 약 20GB 이상 | 모델 8종 합계 약 18.8GB |
| ComfyUI | 0.49 이상(Anima·MOSS 지원 버전) | MOSS의 `CLIPLoader type=moss_image`·Qwen3.5 인코더를 지원해야 함 |

| 환경 | 상태 |
|---|---|
| Windows 11 + AMD ROCm(760M iGPU) + RAM 16GB | **실동작 검증** (Anima·MOSS 스모크, `-TestGenerate`, 통합 출력 저장 확인) |
| Windows + NVIDIA CUDA | **미검증**. ComfyUI가 CUDA에서 동작하면 같은 스크립트를 쓸 수 있으나, 시작 인자 `--use-ck-attention`은 AMD용이므로 문제 시 제거(공통 안내 8.5) |
| Linux / macOS | **미검증**. GUI 스크립트는 Windows 전용. ComfyUI 웹 UI와 `comfy_worker.py`를 직접 쓰려면 Windows 전용 부분(경로·프로세스 처리)을 수정해야 함 |

### 동작 구조

```
바탕화면 "ComfyUI 그림 공방" 아이콘 (.lnk)
  └─ wscript.exe → image-gui.vbs   (콘솔 창 없이 실행)
      └─ image-gui.ps1             (WinForms GUI · 설정·진행률)
          ├─ settings.json         ← 마지막 설정 자동 저장/복원
          └─ comfy_worker.py       ← 워커 (요청 1개 = JSON 1개 처리)
              ├─ ComfyUI 서버(127.0.0.1:8188) 확인 / 없으면 자동 시작
              └─ 워크플로우 제출 → 진행률 감시 → PNG를 $Out 에 저장
```

| 구성 요소 | 파일 | 역할 |
|---|---|---|
| GUI | `image-gui.ps1` | 창 표시, 설정 저장, 생성 요청, 진행률 표시, GUI 자체 테스트 |
| 실행기 | `image-gui.vbs` | 콘솔 없이 GUI를 띄우는 래퍼 (**BOM 없는 ASCII**) |
| 워커 | `comfy_worker.py` | ComfyUI 서버 시작/확인, 워크플로우 제출, 와일드카드 확장, PNG 저장 |
| 설정 | `settings.json` | 모델·LoRA·크기·시드·프롬프트 등 자동 저장 |
| 와일드카드 | `wildcards\` | 프롬프트 선택지 파일 + 문법 문서(`README.md`) |
| 설치 | `install.ps1`, `make-shortcut.ps1` | 전제 확인·기본 설정·아이콘/바로가기 생성·SelfTest |

- **포트**: ComfyUI `127.0.0.1:8188` (로컬 전용, 영상 공방과 공용)
- **단일 실행**: GUI는 뮤텍스 `comfy-local-image-gui`로 1개만 허용
- **오프라인**: 서버를 `--offline`으로 띄워 생성 중 모델을 내려받지 않음

---

## 2. 설치

### 2.1 ComfyUI 준비 (공통 백엔드)

ComfyUI는 그림 공방과 영상 공방이 함께 씁니다. **한 번만 설치**하면 됩니다.

**방법 A — Windows 포터블 (권장, 스크립트가 기대하는 레이아웃)**

1. ComfyUI GitHub Releases에서 본인 GPU에 맞는 Windows 포터블 배포본을 받습니다 (NVIDIA용 / AMD ROCm용 중 선택).
2. `$Comfy`(예: `D:\AI\ComfyUI_windows_portable`)에 압축을 풉니다. 아래 구조가 되면 됩니다.
   ```
   $Comfy\
   ├── ComfyUI\main.py
   ├── python_embeded\python.exe
   └── (실행용 .bat 등)
   ```
3. 배포본에 들어 있는 실행 파일(예: NVIDIA용 `run_nvidia_gpu.bat`, AMD용 배포본의 실행 파일)로 서버가 뜨는지 한 번 확인합니다. 브라우저에서 `http://127.0.0.1:8188` 이 열리면 성공. 확인 후 서버 창을 닫습니다.
4. ComfyUI를 최신 안정판으로 업데이트합니다(Anima·MOSS 노드 지원 때문). 포터블 폴더의 업데이트 스크립트 또는 `git pull` 사용.

**방법 B — 직접 설치 (NVIDIA/Linux 등)**

```powershell
git clone https://github.com/comfyanonymous/ComfyUI.git "$Comfy\ComfyUI"
# ComfyUI 공식 문서에 따라 GPU에 맞는 PyTorch를 설치한 파이썬 환경을 만들고 requirements.txt 설치
```
이 경우 레이아웃이 포터블과 다르므로, 공통 안내 8.5의 설명대로 스크립트의 `COMFY_ROOT`·`$python`·`$py`·`$main`과 서버 시작 인자를 실제 경로에 맞게 고칩니다.

### 2.2 모델 파일 8종

아래 파일을 `$Comfy\ComfyUI\models\` 아래 표의 위치에 둡니다. **파일명은 `comfy_worker.py` 상단 상수와 정확히 같아야** 워커가 찾습니다.

| 모델 | 저장 위치 (`$Comfy\ComfyUI\models\...`) | 크기 | 출처(참고, HuggingFace) |
|---|---|---|---|
| Anima 1.1 UNet (int8 convrot ldlq) | `diffusion_models\anima-aesthetic-v1.1-int8convrot-ldlq-all280.safetensors` | 2.26 GB | `IHaBiS/Anima-FITQ` → `diffusion_models/...` |
| Anima CLIP (Qwen3-0.6B) | `text_encoders\qwen_3_06b_base.safetensors` | 1.11 GB | `circlestone-labs/Anima` → `split_files/text_encoders/...` |
| MOSS UNet SFT (int8 convrot) | `diffusion_models\moss_image_sft_int8_convrot.safetensors` | 5.04 GB | `Comfy-Org/MOSS-Image` → `diffusion_models/...` |
| MOSS CLIP (Qwen3.5-9B int8) | `text_encoders\qwen3.5_9b_int8_convrot.safetensors` | 9.08 GB | `Comfy-Org/MOSS-Image` → `text_encoders/...` |
| Anima VAE | `vae\qwen_image_vae.safetensors` | 0.2 GB | `circlestone-labs/Anima` → `split_files/vae/...` |
| MOSS VAE (FLUX.2) | `vae\flux2-vae.safetensors` | 0.3 GB | `Comfy-Org/MOSS-Image` → `vae/...` |
| Anima Turbo 4-step LoRA v3 | `loras\anima_turbo_4step_v3.safetensors` | 0.2 GB | `sorryhyun/anima-turbo-4step` (같은 파일명) |
| MOSS 2-step distill LoRA | `loras\moss_sft_2step_rank_64_lora_comfyui.safetensors` | 0.6 GB | `lvladikov/MOSS-SFT-Distill-2step-LoRA` (같은 파일명) |

- 출처는 2026-12 시점 공개 저장소 기준입니다. 저장소 구조가 바뀌거나 파일명이 다르면 **로컬 파일명을 표의 이름으로 맞추거나**(권장) `comfy_worker.py` 상단의 `ANIMA_*`/`MOSS_*` 상수를 실제 파일명으로 고칩니다.
- `split_files/...` 하위 경로에 있는 파일은 받은 뒤 파일만 꺼내 `models\` 아래의 대상 폴더로 옮기면 됩니다(하위 폴더째 넣지 않음).
- 다운로드 예 (`huggingface_hub`가 설치된 파이썬 사용 — 예: TTS venv 또는 별도 venv):

```powershell
$py = "$AI\tts-local\venv\Scripts\python.exe"   # huggingface_hub 가 있는 파이썬으로 바꾸세요
& $py -c "from huggingface_hub import hf_hub_download; print(hf_hub_download('IHaBiS/Anima-FITQ','diffusion_models/anima-aesthetic-v1.1-int8convrot-ldlq-all280.safetensors', local_dir=r'$Comfy\ComfyUI\models\diffusion_models'))"
# 다른 파일도 같은 방식으로: repo_id, repo 안의 경로, local_dir(대상 폴더)을 바꿔 반복
```
- 설치 스크립트(`install.ps1`)는 8종이 다 있는지 점검해 경고만 하고, 없으면 설치를 계속합니다. 그림 생성 전에 반드시 채우세요.

### 2.3 공방 스크립트 배치와 경로 수정

이 저장소의 `comfy-local` 폴더를 `$AI\comfy-local`에 복사합니다. 그대로 다른 위치/다른 PC에서 쓴다면 아래 값을 본인 경로로 바꿉니다.

| 파일 | 바꿀 값 |
|---|---|
| `image-gui.ps1` | `$root = "$AI\comfy-local"`, `$python = "$Comfy\python_embeded\python.exe"`, `$outputDir = "$Out"` |
| `comfy_worker.py` | `ROOT = Path(r"$AI\comfy-local")`, `COMFY_ROOT = Path(r"$Comfy")`, `OUTPUT_DIR = Path(r"$Out")` |
| `install.ps1` | `$root`, `$py`, `$main`, `$models` |
| `make-shortcut.ps1` | `$root` 및 VBS 안의 스크립트 경로 |

> Python 문자열은 raw 문자열(`r"..."`)입니다. `$AI` 같은 PowerShell 변수는 Python 파일 안에서 확장되지 않으므로 실제 경로 문자열(예: `D:\AI\comfy-local`)을 직접 적습니다. 아래 표들도 마찬가지입니다.

### 2.4 설치 스크립트 실행

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$AI\comfy-local\install.ps1"
```

`install.ps1`이 하는 일:

| 단계 | 내용 |
|---|---|
| 1. 전제 조건 | 임베디드 Python, `ComfyUI\main.py`, 모델 8종 존재 여부 점검(없으면 경고) |
| 2. GUI 파일 | `image-gui.ps1`, `comfy_worker.py`, `make-shortcut.ps1` 확인. `install.ps1`과 같은 폴더면 그대로 사용 |
| 3. 와일드카드 | `wildcards\`가 있으면 **건너뜀**(사용자 선택지 보존). 없으면 기본 폴더 생성 |
| 4. 기본 설정 | `settings.json`이 있으면 **건드리지 않음**. 없으면 기본값으로 생성 |
| 5. 아이콘·바로가기 | `make-shortcut.ps1` 실행 → `comfy-local.ico`, `image-gui.vbs`(BOM 없는 ASCII), 바탕화면 `ComfyUI 그림 공방.lnk` |
| 6. SelfTest | GUI 창을 잠깐 열어 정상 표시 확인 후 자동 닫기 |

**다시 실행해도 안전**합니다(사용자 설정·와일드카드 보존). 스크립트 중간에 오류가 나면 즉시 중단되니 단계 번호로 위치를 확인하세요.

### 2.5 설치 검증

```powershell
# 1) GUI가 정상적으로 열리는지 (1.5초 뒤 자동 닫기)
powershell -NoProfile -ExecutionPolicy Bypass -STA -File "$AI\comfy-local\image-gui.ps1" -SelfTest

# 2) 실제 생성 1회 (성공 시 GUI 자동 닫기, 결과: logs\gui-selftest.json)
powershell -NoProfile -ExecutionPolicy Bypass -STA -File "$AI\comfy-local\image-gui.ps1" `
  -TestGenerate -TestModel anima -TestSize 768x768 -TestSeed 5555 -TestPrompt "a red apple"
```
성공 기준: `$AI\comfy-local\logs\gui-selftest.json`에 `"ok": true`, `$Out`에 `*.png` 생성. 첫 테스트는 ComfyUI 서버 시작 때문에 몇 분 걸릴 수 있습니다(GPU 성능에 따라 다름).

---

## 3. 실행 방법

### 방법 A — 바탕화면 아이콘 (권장)
바탕화면 **"ComfyUI 그림 공방"** 더블클릭 → `image-gui.vbs` → GUI 실행.

### 방법 B — PowerShell 직접 실행
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -STA -File "$AI\comfy-local\image-gui.ps1"
```

### GUI 창을 닫으면
- GUI가 **직접 시작했던** ComfyUI 서버도 함께 종료됩니다.
- 다른 곳(영상 공방 등)에서 이미 실행 중이던 서버는 건드리지 않고 GUI만 종료됩니다.
- 진행 중이던 생성은 `stop.flag`로 중지 요청한 뒤 정리됩니다.

---

## 4. 기본 사용 순서

1. **모델 고르기** — `Anima 1.1`(애니/일러스트) 또는 `MOSS SFT`(실사/사진)
2. **LoRA 확인** — 기본값(모델 LoRA 켜짐)이면 적은 스텝으로 빠르게 생성. "사용 안 함"은 25스텝 품질 모드(훨씬 느림)
3. **크기 고르기** — 비율 버튼 6종 또는 가로/세로 직접 입력
4. **프롬프트 입력** — `[예시 넣기]`로 모델별 예시를 넣고 수정
5. **[그림 생성]** 클릭 (`Ctrl+Enter`) — 첫 생성은 서버 시작 때문에 시간이 더 걸림
6. 완료되면 오른쪽 미리보기 확인 — `[원본 열기]` / 더블클릭으로 파일 열기

---

## 5. 화면 구성

**왼쪽 컬럼 (설정)**

| 순번 | 항목 | 내용 |
|---|---|---|
| 1 | 그림 모델 | `Anima 1.1`(애니/일러스트, Turbo 4스텝) / `MOSS SFT`(실사/사진, 2스텝 증류) |
| 2 | LoRA | 모델별 LoRA ↔ "사용 안 함" 토글 + **LoRA 세기** 슬라이더(0.0~2.0, 기본 1.0) |
| 3 | 크기/비율 | 비율 버튼 6종 + 가로/세로 직접 입력 (**16의 배수, 256~2048**) |
| 4 | 시드 | `시드: 랜덤` / `시드: 고정` 토글 + 고정 시드 입력(0~2147483647) |
| 5 | 이미지 수 | 한 번에 그릴 장 수 (1~50). 장마다 시드 +1 |
| 6 | 프롬프트 | 프롬프트·네거티브 입력창 + `[예시 넣기]`(모델별 예시 순환) |

그 아래: **[그림 생성]**(Ctrl+Enter) · **[■ 중지]** · ☑ "생성 후 모델 메모리 내리기(RAM 절약)" · 진행률 바 · 단계 라벨 · 경과 시간 · ComfyUI 서버 상태

**오른쪽 컬럼 (미리보기)**
- 최신 그림 자동 표시(Zoom). 더블클릭 = 원본 파일 열기
- `[원본 열기]` · `[결과 폴더 열기]`(`$Out` 열기) 버튼
- 상단 `[전체화면 (F11)]` — 미리보기만 크게, `Esc`로 해제

**단축키**: `Ctrl+Enter` 생성 · `F11` 전체화면 토글 · `Esc` 전체화면 해제

---

## 6. 모델과 LoRA

| | Anima 1.1 | MOSS SFT |
|---|---|---|
| 용도 | 애니/일러스트 | 실사/사진(photorealistic) |
| LoRA | Turbo 4-step v3 | 2-step distill |
| LoRA 켤 때 | er_sde/simple · **4스텝** · CFG 1.0 | AuraFlow shift 5.0 · ManualSigmas(1, 0.91, 0) · euler · **2스텝** |
| LoRA 끌 때 | er_sde/simple · **25스텝** · CFG 4.0 | er_sde/simple · **25스텝** · CFG 2.5 |

> **원 제작 PC(760M iGPU) 실측 예시** — 참고용이며 GPU에 따라 크게 달라집니다. NVIDIA 전용 GPU는 보통 훨씬 빠릅니다.
>
> | 구성 | 1장 시간 |
> |---|---|
> | MOSS + LoRA (2스텝) | 약 35~47초 |
> | Anima + LoRA (4스텝) | 약 30초(서버 재사용 시) |
> | Anima LoRA 끔 (25스텝) | 약 185초 |
> | MOSS LoRA 끔 (25스텝) | 약 516초 |

- **핵심**: LoRA를 켜면 Turbo/증류 스텝으로 훨씬 빠릅니다. LoRA를 끄는 건 "고품질 25스텝" 모드라 시간이 크게 늘고 MOSS는 특히 느립니다.
- LoRA 세기: 0.0~2.0 (0 = LoRA 효과 없음), 기본 1.0
- 프롬프트 안의 `<lora:이름:0.7>` 태그는 **해석하지 않고 글자 그대로** 남습니다 — LoRA는 GUI 상자와 슬라이더로 제어하세요.

---

## 7. 크기 · 시드 · 이미지 수

- 비율 버튼: `1:1`(1024×1024), `4:3`(1152×864), `3:2`(1216×832), `16:9`(1360×768), `2:3`(832×1216), `9:16`(768×1360)
- 직접 입력: **256~2048, 16의 배수**(그 외 값은 16의 배수로 정리됨)
- 큰 해상도는 메모리·시간 모두 증가합니다. RAM 16GB 이하 PC에서는 1024 이하를 권장
- **시드**: 랜덤(기본)은 매 실행 새 시드, 고정은 같은 프롬프트+시드로 같은 그림 재현. 배치 생성 시 첫 장 = 고정(또는 랜덤) 시드, 다음 장부터 +1
- **이미지 수**: 1~50장. 한 장 = 한 번의 제출이라 장마다 와일드카드 선택지가 새로 뽑힘. 중지해도 이미 완료된 장은 `$Out`에 남음

---

## 8. 프롬프트와 와일드카드

프롬프트에 다음 문법을 넣으면 생성 때 자동 확장됩니다. 상세 문법은 `$AI\comfy-local\wildcards\README.md` 참고.

### 동적 프롬프트 `{...}`

| 문법 | 의미 |
|---|---|
| `{a\|b\|c}` | `\|`로 나눈 것 중 하나를 무작위 선택(중첩 가능) |
| `{5::red\|4::green\|blue}` | 가중치 선택(숫자가 클수록 자주) |
| `{2-4$$apple\|banana\|cherry}` | 2~4개 무작위 선택 |
| `{2$$apple\|banana}` | 정확히 2개 선택 |
| `{-3$$apple\|banana}` | 1~3개 선택 |
| `{2$$ and $$apple\|banana}` | 선택 항목을 ` and `로 구분 |

### 파일 와일드카드 `__이름__`

| 문법 | 의미 |
|---|---|
| `__style__` | `style.txt`(또는 `.yaml`)의 선택지 중 하나 |
| `__sub/name__` | 하위 폴더의 파일 (`__season/spring__`) |
| `__season/*__` | 폴더 안 **모든** 와일드카드 통합 선택 |
| `__*/name__` | 위치 상관없이 `name`인 와일드카드 통합 선택 |
| `__mood__#ASC1` | 순차 선택: 장마다 한 칸씩(끝이면 순환). `#DSC`, `#FIX` 지원 |

- 선택지 파일: `.txt`(한 줄에 하나, `#` 주석), `.yaml`/`.yml`(Impact Pack 형식)
- 이름은 대소문자 무관, 공백은 `-`로 (`My Mood.txt` → `__my-mood__`)
- 없는 이름은 글자 그대로 남음. 파일 수정은 다음 생성부터 반영(재시작 불필요)
- 기본 제공: `style.txt`(그림체), `lighting.txt`(조명), `place.txt`(장소), `photo_style.txt`(사진 스타일), `mood.txt`(분위기), `camera.yaml`, `season/`(spring·summer·autumn·winter)

### 예시 프롬프트 (Anima)

```
{2::masterpiece, best quality|masterpiece, best quality, high detail}, anime illustration,
1girl with silver hair, __style__, __lighting__, standing in __place__, __mood__,
detailed background
```

### 네거티브 프롬프트

- **CFG가 1 이하일 때 효과 없음**: Anima+LoRA(CFG 1.0), MOSS+LoRA(2스텝)에서는 거의 미사용
- LoRA 끌 때(Anima CFG 4.0, MOSS CFG 2.5)에는 효과 있음
- 기본값: `worst quality, low quality, blurry, text, watermark`

---

## 9. ComfyUI 서버·메모리 관리

| 상황 | 동작 |
|---|---|
| 서버가 꺼져 있을 때 생성 | 워커가 자동으로 시작. 로그: `logs\comfyui.out.log` / `comfyui.err.log` |
| 서버가 이미 실행 중 | 그대로 재사용(GUI 상태줄에 "실행 중 · RAM 여유 X GB" 표시) |
| GUI가 서버를 띄운 경우 | GUI 종료 시 메모리 정리 후 서버도 함께 종료 |
| 다른 프로그램이 8188 사용 중 | "포트가 열려 있지만 응답하지 않습니다" → 다른 ComfyUI 인스턴스 확인 후 종료 |
| ☑ "생성 후 모델 메모리 내리기"(기본 켜짐) | 생성 후 `/free` 호출로 RAM/VRAM 정리. 다음 생성 때 다시 로드 |
| ☑ 해제 | 서버가 켜진 채 유지 → 연속 생성 시 재로딩 없음(빠름) |

- 생성 중 **중지**: `[■ 중지]` → `stop.flag` 생성 → 워커가 ComfyUI 실행을 interrupt
- 기본 생성 타임아웃 **900초**(1장 기준), 초과 시 자동 중단
- ComfyUI 서버만 끄려면: `python comfy_worker.py --stop-server` (ComfyUI `main.py` 실행 프로세스만 종료)

**메모리 주의**
- MOSS 텍스트 인코더는 9GB라 MOSS 적재 시 RAM이 크게 올라갑니다. **다른 무거운 로컬 AI(LLM 서버, ACE Music, TTS, 영상 생성)와 동시에 실행하지 마세요.**
- RAM 16GB PC는 **여유 RAM 6GB 이상**일 때 생성 권장. RAM이 부족하면 드라이버 크래시(`unspecified launch failure`)·워커 충돌이 납니다.
- 안전하게 쓰려면 "생성 후 모델 메모리 내리기"를 켜 두고, 연속 작업이 아니면 서버를 내립니다.

---

## 10. 출력과 로그

### 그림 저장소: `$Out` (예: `D:\AI\output`)

그림·영상·TTS·ACE Music이 함께 쓰는 **통합 출력 폴더**입니다. `[결과 폴더 열기]` 버튼도 이 폴더를 엽니다.
파일명 규칙: `YYYYMMDD-HHMMSS_모델_lora|base_시드.png` (배치면 `_2.png`, `_3.png` …)

예: `20261224-195336_anima_lora_261224.png`

### 실행 기록: `$AI\comfy-local\runs\<타임스탬프>\`

| 파일 | 내용 |
|---|---|
| `request.json` | 그 실행의 요청 전체(모델·LoRA·크기·시드·배치 등) |
| `workflow.json` | 전송한 ComfyUI 워크플로우(배치면 `workflow_1.json` …) |
| `progress.json` | 실시간 진행률(GUI가 폴링) |
| `result.json` | 최종 결과(ok·seed·이미지 경로·소요시간·사용 프롬프트·메모리 스냅샷) |
| `worker.out.log` / `worker.err.log` | 워커 콘솔 출력 |
| `stop.flag` | 중지 요청 흔적 |

### 기타
- `logs\comfyui.out.log` / `comfyui.err.log` — ComfyUI 서버 자체 로그
- `logs\gui-selftest.json` — `-TestGenerate` 결과
- `settings.json` — 매 생성과 GUI 종료 시 자동 저장

---

## 11. CLI 테스트 (자동화/개발용)

```powershell
# GUI 창이 정상 열리는지 (1.5초 뒤 자동 닫기)
powershell -NoProfile -ExecutionPolicy Bypass -STA -File "$AI\comfy-local\image-gui.ps1" -SelfTest

# 실제 생성 1회 테스트 (성공 시 GUI 자동 닫기, 결과: logs\gui-selftest.json)
powershell -NoProfile -ExecutionPolicy Bypass -STA -File "$AI\comfy-local\image-gui.ps1" `
  -TestGenerate -TestModel moss -TestSize 768x768 -TestSeed 5555 -TestPrompt "a red apple"

# 워커 단독 실행 (GUI 없이)
& "$Comfy\python_embeded\python.exe" -u -s "$AI\comfy-local\comfy_worker.py" `
  --request <request.json> --run-dir <dir>
```
`-TestGenerate` 옵션: `-TestModel`(anima/moss), `-TestLoraOff`, `-TestSize`(WxH), `-TestPrompt`, `-TestSeed`.
`-TestModel`을 생략하면 저장된 설정/기본 모델을 쓸 수 있으니, 자동화에서는 명시하는 것이 안전합니다.

---

## 12. 트러블슈팅

| 증상 | 조치 |
|---|---|
| GUI가 안 열림 | 이미 실행 중일 수 있음(뮤텍스 `comfy-local-image-gui`). `Get-Process powershell \| Where-Object { $_.MainWindowTitle -like '*그림 공방*' }`로 확인. 창이 없는데 안 열리면 아이콘의 `.vbs` BOM 여부 확인 → `make-shortcut.ps1` 재실행 |
| "ComfyUI 서버가 시작 중 종료되었습니다" | `logs\comfyui.err.log` 확인. RAM 부족, 8188 포트 점유, 잘못된 Python/`main.py` 경로, 서버 인자 오류(`--use-ck-attention` 등)가 흔한 원인 |
| "포트가 열려 있지만 응답하지 않습니다" | 다른 ComfyUI/좀비 python이 8188 점유. `Get-NetTCPConnection -LocalPort 8188 -State Listen` → `OwningProcess` 종료 후 재시도 |
| ComfyUI가 `moss_image`/`CLIPLoader` 오류 | ComfyUI가 너무 오래됨 → 최신 안정판으로 업데이트. 또는 모델 파일명이 `comfy_worker.py` 상수와 다른지 확인 |
| 모델 없음 경고 | 2.2장 표의 8종을 `$Comfy\ComfyUI\models\` 아래 정확한 위치·이름으로 배치 |
| `ModuleNotFoundError: aiohttp` (워커) | 워커는 ComfyUI 임베디드 파이썬으로 실행해야 하며, 그 환경에 `aiohttp`가 있어야 합니다(ComfyUI 기본 포함). 다른 파이썬으로 바꿨다면 `pip install aiohttp` |
| 생성 중 오류 메시지 | `runs\<타임스탬프>\worker.err.log`와 `result.json`의 `error` 필드 확인 |
| 와일드카드가 글자 그대로 남음 | 파일 이름(확장자 제외)이 `__이름__`과 일치하는지 확인. `.txt`/`.yaml`만 읽음. 없는 이름은 그대로 유지되는 것이 정상 |
| 그림이 안 나옴(배치 중간 실패) | 실패 직전 장까지의 그림은 `$Out`에 남아 있음. `result.json`에서 실패 지점 확인 |
| 생성이 너무 느림 | LoRA 켠 Turbo/2스텝 모드인지 확인. 크기를 1024 이하로 낮추기. 다른 무거운 프로그램 종료. `nvidia-smi`/작업 관리자로 GPU 사용률 확인 |
| GUI가 한글을 깨뜨리거나 스크립트 구문 오류 | `image-gui.ps1` 등이 UTF-8 **BOM**인지 확인(공통 안내 7장) |
| 전체화면에서 나가기 | `Esc` 또는 `[전체화면 해제 (F11)]` |

---

## 13. 다른 PC로 옮길 때 체크리스트

- [ ] `$Comfy`에 ComfyUI 설치(포터블 권장), GPU용 PyTorch로 서버 정상 기동 확인
- [ ] 모델 8종을 `$Comfy\ComfyUI\models\` 아래 정확한 이름·위치로 배치
- [ ] `image-gui.ps1`·`comfy_worker.py`·`install.ps1`·`make-shortcut.ps1`의 경로 변수 수정(2.3장, 공통 안내 8.1)
- [ ] `.ps1`은 UTF-8 BOM, `.vbs`는 BOM 없는 ASCII인지 확인 (`make-shortcut.ps1` 재실행)
- [ ] NVIDIA에서 서버 시작 인자 오류가 나면 `--use-ck-attention` 제거
- [ ] `install.ps1` 실행 → `-SelfTest` → `-TestGenerate`로 PNG가 `$Out`에 생기는지 확인
- [ ] `$Out`이 다른 도구와 같은 폴더인지 확인

---

## 14. 파일 목록

```
$AI\comfy-local\
├── image-gui.ps1        GUI 본체 (WinForms)
├── image-gui.vbs        콘솔 없이 실행하는 래퍼 (BOM 없는 ASCII, make-shortcut.ps1이 생성)
├── comfy_worker.py      ComfyUI 워커 (서버 자동시작·워크플로우·와일드카드)
├── settings.json        GUI 설정 (자동 저장)
├── make-shortcut.ps1    아이콘 + VBS + 바탕화면 바로가기 생성
├── install.ps1          설치/복구 스크립트
├── comfy-local.ico      GUI/아이콘용 아이콘
├── wildcards\           와일드카드 선택지 (+ README.md 문법 문서)
├── runs\                실행마다 1폴더 (요청·진행률·결과·로그)
└── logs\                ComfyUI 서버 로그, gui-selftest.json

$Out\                    생성된 PNG (통합 출력 폴더 — 영상·TTS·ACE Music과 공통)
```

---

## 15. 변경 이력

| 날짜 | 내용 |
|---|---|
| 2026-12-26 | 범용판 1.0 최초 작성 — 원 제작 PC 지시서(2026-12-25 작성, 2026-12-26 출력 통합·VBS 수정 반영)를 특정 PC 값 없이 재구성. 하드웨어별 요구 사항·검증 상태, ComfyUI/모델 설치, 경로 수정 표 추가 |

*원 제작 PC의 실측 기록과 상세 변경 이력은 상위 폴더의 `그림 공방 지시서.md`(이 PC 기준판)에 있습니다.*
