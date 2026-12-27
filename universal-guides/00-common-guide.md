# 로컬 AI 공방 — 공통 안내 (범용)

> **대상**: 그림 공방 · 영상 공방 · Qwen3-TTS · ACE Music을 **어느 Windows PC에서든** 설치·운영하기 위한 공통 안내
> **문서 버전**: 2026-12-26 (범용판 1.0)
> **함께 보는 문서**: 같은 폴더의 `image-studio.md`, `video-studio.md`, `tts.md`, `ace-music.md`

---

## 1. 이 문서 세트의 원칙

- **특정 PC 전용 값(사용자 이름, 드라이브 문자, GPU 모델, RAM 용량)을 쓰지 않습니다.** 모든 명령은 변수(`$AI`, `$Comfy`, `$Out`)로 적습니다.
- **실측 검증된 것과 문서 기준(미검증)을 구분**합니다. 원 제작 PC(Windows 11 · AMD Radeon 760M iGPU · RAM 16GB · ROCm 10.1)에서는 4개 도구 모두 실제 생성까지 성공했습니다. NVIDIA · Linux · Apple silicon · CPU 경로는 각 도구의 공식 문서·일반 원칙을 따랐으며, 이 저장소에서 실기 검증하지 않았습니다.
- **스크립트(GUI·VBS·설치기)는 Windows 전용**입니다. Windows PowerShell 5.1 기준으로 작성됐습니다. Linux/macOS에서는 CLI(`tts.py`, `run_wan.py`, `acemusic`, ComfyUI 웹 UI)를 쓰세요.
- 이 저장소의 스크립트에는 **원 제작 PC의 절대 경로가 들어 있습니다.** 다른 PC에서 그대로 쓰려면 8장의 표대로 경로를 바꿉니다.

---

## 2. 한눈에 보는 4개 도구

| 도구 | 하는 일 | 핵심 모델 | 백엔드 | 인터페이스 |
|---|---|---|---|---|
| **그림 공방** (`comfy-local`) | 텍스트→그림 (애니/일러스트, 실사) | Anima 1.1, MOSS SFT (+ Turbo/2-step LoRA) | ComfyUI (포트 8188) | WinForms GUI + 자동화 스크립트 + 와일드카드 |
| **영상 공방** (`video-local`) | 텍스트→영상 (3초/2초 프리셋) | Wan2.1-T2V-1.3B (+ umt5-xxl fp8, Wan VAE) | ComfyUI (포트 8188, 그림 공방과 공용) | WinForms GUI + `run_wan.py` CLI |
| **TTS** (`tts-local`) | 텍스트→음성 (한국어 등 10개 언어, 화자 9종) | Qwen3-TTS-12Hz-1.7B-CustomVoice | PyTorch (CUDA/ROCm/CPU) | `tts.py` CLI + Gradio 웹 데모(옵션) |
| **ACE Music** (`ace-local`) | 프롬프트·가사→노래 (FLAC 등) | ACE-Music-V1-Flash (LM 3.9B급 + DiT + 디코더, 약 9.8GB) | 자체 서비스(포트 23765~) + PyTorch/ROCm/공식 백엔드 | 웹 UI + `acemusic` CLI, (선택) 원클릭 실행기 |

그림 공방과 영상 공방은 **같은 ComfyUI 서버(127.0.0.1:8188)** 를 공유합니다. 둘 중 하나가 서버를 띄우면 다른 하나는 그 서버를 재사용하고, 자기가 띄운 서버만 종료합니다.

---

## 3. 내 PC에 맞는 구성 고르기

아래 표는 **경험칙 + 각 프로젝트 공식 문서 기준**이며 보장이 아닙니다. VRAM/RAM은 모델 적재와 해상도·스텝 수에 따라 크게 달라집니다.

| PC 사양 | 그림 공방 | 영상 공방 | TTS | ACE Music |
|---|---|---|---|---|
| **NVIDIA 12GB+ VRAM**, RAM 16GB+ | Anima·MOSS 모두 권장 | 표준 프리셋(832×480·49프레임·20스텝) 권장 | GPU 실행 권장 | 공식 설치기가 GPU에 맞춰 자동 설정 |
| **NVIDIA 8GB VRAM**, RAM 16GB | Anima 권장. MOSS는 텍스트 인코더가 9GB라 RAM/VRAM 압박 | 미리보기~표준(오프로드), RAM 16GB+ 필요. 60분 타임아웃 주의 | GPU 실행 가능 | 공식 설치기: 10GB면 저VRAM 모드, 8GB면 `--staged`(워커 교대) |
| **AMD GPU + Windows** (ROCm 지원 카드) | ComfyUI ROCm 포터블로 가능. 원 제작 PC가 이 경로(760M iGPU) | 원 제작 PC에서 검증(표준 22분). 전용 GPU는 더 빠를 것 | ROCm PyTorch 휠 필요(4장 참고) | 공식 `acemusic setup`은 AMD+Windows에서 중단됨 → **수동 ROCm 환경**(ACE 문서 3장 B) |
| **AMD GPU + Linux** | ComfyUI + ROCm | ComfyUI + ROCm (미검증) | PyTorch ROCm 휠 | 공식 설치기가 ROCm vLLM 환경 자동 구성 |
| **Apple silicon (macOS)** | ComfyUI(MPS) 웹 UI로 가능 | 미검증(매우 느릴 가능성) | `tts.py`는 MPS 미지원 → CPU만 | 공식 설치기(MLX, 자동) |
| **CPU only** | 이론상 가능, 실사용은 곤란 | 실사용 곤란(수십 분~수 시간) | 가능하지만 매우 느림(검증용) | `--backend cpp`(느림) |

**공통 최소 권장**: RAM 16GB(8GB이면 도구 하나씩만, 32GB면 여유), SSD 60GB 이상 여유(도구별로 ComfyUI+모델 약 25~30GB, ACE Music 약 30GB, TTS 약 10GB).

---

## 4. 공통 변수와 폴더 배치

모든 명령은 **PowerShell** 기준입니다. 새 PowerShell 창을 열 때마다 아래 3줄을 먼저 실행하거나, 본인 경로로 바꿔 쓰세요.

```powershell
$AI    = "D:\AI"                                   # 도구 폴더들의 부모 (원하는 경로로)
$Comfy = "$AI\ComfyUI_windows_portable"            # ComfyUI 루트 (그림·영상 공용)
$Out   = "$AI\output"                              # 통합 출력 폴더
New-Item -ItemType Directory -Force -Path $AI, $Out | Out-Null
```

권장 배치:

```
<AI>\
├── ComfyUI_windows_portable\    ComfyUI (포터블 레이아웃: ComfyUI\main.py + python_embeded\python.exe)
│   └── ComfyUI\models\          그림·영상 모델 (diffusion_models, text_encoders, vae, loras)
├── comfy-local\                 그림 공방 (GUI·워커·와일드카드·runs·logs)
├── video-local\                 영상 공방 (GUI·run_wan.py·logs)
├── tts-local\                   TTS (venv·models·tts.py·tools)
├── ace-local\                   ACE Music (venv·src·models·실행기)
└── output\                      ★ 모든 도구의 산출물 (통합)
    └── ACE Music\               ACE Music 라이브러리 (곡 + logs\·versions\·profiles\)
```

> **ACE Music만 하위 폴더를 쓰는 이유**: `--out`으로 지정한 폴더 안에 곡 파일과 함께 `logs\`, `versions\`, `profiles\` 같은 내부 폴더를 만듭니다. 출력 루트를 어지럽히지 않으려고 `output\ACE Music\`을 라이브러리로 씁니다.

각 도구 문서의 명령은 이 변수들을 그대로 씁니다. 도구 폴더를 다른 위치(`$AI` 밖)에 두고 싶다면 각 문서의 "경로" 부분만 바꾸면 됩니다.

---

## 5. 공통 설치 순서 (큰 흐름)

1. **사전 도구** — `uv`(Python 환경 관리, TTS·ACE 필수), `git`(ACE 소스), ComfyUI(그림·영상용). Python 3.13은 `uv`가 자동으로 내려받습니다.
2. **ComfyUI 준비** (그림·영상 공방만) — 4장의 `$Comfy` 레이아웃을 만들고 GPU에 맞는 PyTorch(ComfyUI 배포본에 포함)로 서버가 뜨는지 확인.
3. **도구별 설치** — 각 문서의 "설치" 장을 따릅니다. 순서는 자유지만, **모델 다운로드가 끝나기 전에는 실행하지 마세요.**
4. **원클릭 GUI를 쓰려면** — Windows에서 각 도구의 `make-shortcut.ps1`(또는 `install.ps1`)로 아이콘·VBS·바탕화면 바로가기를 만듭니다.
5. **검증** — 각 문서의 스모크 테스트 1회. 산출물이 `$Out`에 생기는지 확인.
6. **출력 폴더 통일** — 모든 도구의 출력이 `$Out`을 가리키는지 확인 (8장 표).

---

## 6. 공통 운영 원칙

### 6.1 한 번에 한 도구만 (메모리 규칙)

로컬 AI 도구들은 GPU 메모리와 시스템 RAM을 크게 씁니다. **무거운 도구 두 개를 동시에 켜지 마세요.** (그림/영상, TTS, ACE Music, 그리고 별도의 로컬 LLM 서버까지 포함)

| 도구 | 대략 쓰는 메모리 | 비고 |
|---|---|---|
| TTS (Qwen3-TTS 1.7B, bf16) | 약 4GB | 모델 적재 시 피크 |
| ACE Music 서비스 | 약 5GB(원 제작 PC 기준) | 웜업 중 더 사용, 8GB 환경은 공식 `--staged` |
| 그림 공방 (MOSS) | 텍스트 인코더 9GB + UNet 5GB | RAM 16GB에서 특히 주의 |
| 그림 공방 (Anima) | UNet 2.3GB + CLIP 1.1GB | 비교적 가벼움 |
| 영상 공방 (Wan2.1 1.3B) | 모델 합계 9.83GB + 활성값 | RAM 16GB 이상 권장 |

- 도구를 바꿀 때는 이전 도구가 **완전히 종료**됐는지(프로세스·포트) 확인하세요.
- 실행 전 **여유 RAM**을 확인하는 습관: `Get-CimInstance Win32_OperatingSystem | ForEach-Object { "{0:N1} GB 여유" -f ($_.FreePhysicalMemory/1MB) }`
- RAM이 부족하면 GPU 드라이버가 죽거나(`unspecified launch failure`, `hipErrorLaunchFailure`, CUDA OOM) 워커가 충돌합니다. **RAM 8GB PC는 사실상 한 도구 전용**으로 보세요.
- 영상 공방 GUI는 시작 전에 `llama-server`, `acemusic`, `qwen-tts-demo` 프로세스와 포트 8000/8895/23765~23784를 자동 점검하고, 여유 RAM이 4GB 미만이면 차단합니다(6GB 이상 권장).

### 6.2 포트

| 포트 | 주인 | 비고 |
|---|---|---|
| `127.0.0.1:8188` | ComfyUI | 그림·영상 공방 공용. 외부 접속 불가 |
| `127.0.0.1:8000` | TTS 웹 데모(Gradio) | CLI `tts.py`는 포트 미사용 |
| `23765`~`23784` | ACE Music 서비스 | 사용 중이면 다음 빈 포트로 자동 이동, 실제 주소는 `%USERPROFILE%\.config\acemusic\service.json` |
| `127.0.0.1:8895` | (선택) llama-local 라우터 | 이 키트에는 포함되지 않음. TTS 자동 테스트가 있으면 사용 |

### 6.3 출력

- 모든 산출물은 **`$Out` 한 곳**에 모읍니다. 그림 PNG, 영상 MP4·메타 JSON, TTS WAV가 루트에 함께 놓이고, ACE Music은 `$Out\ACE Music\` 아래에 저장됩니다.
- 로그·실행 기록은 각 도구 폴더의 `logs\`, `runs\`에 남습니다(출력 폴더가 아니라 진단용).

### 6.4 로컬 전용

모든 서버는 `127.0.0.1`에만 바인딩합니다. 같은 네트워크의 다른 기기에서 접속할 필요가 없다면 그대로 두세요. 외부 공개는 인증이 없는 도구가 많아 권장하지 않습니다.

---

## 7. Windows PowerShell 주의사항 (스크립트를 고칠 때)

이 키트의 `.ps1`/`.vbs`는 Windows PowerShell 5.1에서 동작하도록 작성됐습니다. 스크립트를 수정할 때 아래를 지키세요.

| 항목 | 규칙 |
|---|---|
| **한글 포함 `.ps1`** | **UTF-8 BOM**으로 저장 (`EF BB BF`). BOM이 없으면 PS 5.1이 CP949로 읽어 한글 문자열·주석에서 구문 오류가 납니다. |
| **`.vbs` 래퍼** | **BOM 없는 ASCII**로 저장. `wscript.exe`는 UTF-8 BOM을 만나면 `800A0408 유효하지 않은 문자입니다`로 중단합니다. `make-shortcut.ps1`이 ASCII로 다시 씁니다. |
| **스크립트 실행** | `powershell -NoProfile -ExecutionPolicy Bypass -File "<스크립트>"`. WinForms GUI는 `-STA` 추가. `& script.ps1` 직접 호출은 실행 정책에 막힐 수 있습니다. |
| **PS 5.1 문법** | `??`, `?.`, 삼항 연산자(`a ? b : c`), `ConvertFrom-Json -Depth` 등 PowerShell 7 전용 문법 금지. |
| **공백 포함 경로 인자** | `Start-Process -ArgumentList`는 배열을 공백으로 이어 붙이므로, 공백 있는 경로는 직접 큰따옴표로 감싸야 합니다: `'--out', ('"' + $out + '"')`. |
| **새 파일 한글** | `Set-Content -Encoding UTF8`은 PS 5.1에서 BOM을 붙입니다. BOM 없는 UTF-8이 필요하면 `[IO.File]::WriteAllText($path, $text, (New-Object Text.UTF8Encoding($false)))`. |
| **인코딩 확인** | BOM: `[IO.File]::ReadAllBytes($p)[0..2] | ForEach-Object { '{0:X2}' -f $_ }` / 구문 검사: `[System.Management.Automation.Language.Parser]::ParseFile($p, [ref]$null, [ref]$errs)` |

---

## 8. 이미 만들어진 스크립트를 다른 PC에서 재사용하기

이 저장소의 스크립트에는 **원 제작 PC 경로가 상단 변수로 박혀 있습니다.** 복사해서 쓰려면 아래 표의 줄을 본인 경로로 바꾸고, BOM 규칙(7장)을 지킨 뒤, `make-shortcut.ps1`을 다시 실행해 `.vbs`와 바로가기를 재생성하세요.

### 8.1 그림 공방 (`comfy-local`)

| 파일 | 바꿀 값 |
|---|---|
| `image-gui.ps1` | `$root`(도구 폴더), `$python`(`<ComfyUI>\python_embeded\python.exe` 또는 ComfyUI 파이썬), `$outputDir`(`$Out`) |
| `comfy_worker.py` | `ROOT`, `COMFY_ROOT`(ComfyUI가 설치된 레이아웃에 맞게), `OUTPUT_DIR` |
| `install.ps1` | `$root`, `$py`, `$main`, `$models` |
| `make-shortcut.ps1` | `$root` 및 내부 `image-gui.vbs` 문자열, 바로가기 대상 경로 |
| `image-gui.vbs` | 직접 고치지 말 것 — `make-shortcut.ps1`이 `$root` 기준으로 다시 생성 |

### 8.2 영상 공방 (`video-local`)

| 파일 | 바꿀 값 |
|---|---|
| `video-gui.ps1` | `$root`, `$outDir`, `$comfyRoot` |
| `run_wan.py` | `COMFY_ROOT`, `VIDEO_ROOT`, `OUT_DIR` |
| `download_models.py` | `COMFY_MODELS`, `DL_DIR`, `REPO`(기본 `Comfy-Org/Wan_2.1_ComfyUI_repackaged`) |
| `install.ps1` | `$root`, `$comfyRoot`, `$hfPy`(huggingface_hub가 설치된 아무 파이썬. TTS venv가 없으면 `uv`로 만든 별도 venv나 `$Comfy\python_embeded\python.exe`에 `huggingface_hub` 설치) |
| `make-shortcut.ps1` | `$root`, `video-gui.vbs` 문자열 |

### 8.3 TTS (`tts-local`)

| 파일 | 바꿀 값 |
|---|---|
| `tts.py` | `MODEL_DIR`, `DEFAULT_OUT` (또는 실행할 때마다 `--model`·`--out`을 직접 지정) |
| `tools\tts-test.ps1` | `$ttsRoot`, `$outDir`, 그리고 `llama-local` 호출 3곳(없으면 해당 단계를 건너뛰거나 `tts.py`를 직접 실행) |
| `tools\diag-attn.ps1` | `$ttsRoot`, `$outDir`, `llama-local\start.ps1` 호출 |
| `tools\start-tts.ps1`, `tools\stop-tts.ps1` | `$root`/`$log` 경로. `start-tts.ps1`은 `llama-server` 프로세스가 있으면 경고 후 중단하도록 되어 있음 |
| `tools\make-shortcut.ps1` | `$root`, `start-tts.ps1`/`stop-tts.ps1` 경로. 실행하면 `.vbs`·아이콘·바로가기 재생성 |

### 8.4 ACE Music (`ace-local`)

| 파일 | 바꿀 값 |
|---|---|
| `start-acemusic.ps1` | `$root`, `$ace`(`acemusic.exe` 경로), `$songs`(`$Out\ACE Music`) |
| `stop-acemusic.ps1` | `$root`, `$ace` |
| `tools\warmup-test.ps1` | `$root`, `$songs`, `$ace`, `llama-local` 정지 단계(없으면 제거), 기본 포트 23765 |
| `make-shortcut.ps1` | `$root`, VBS 안의 스크립트 경로 |

> **참고**: 공식 `acemusic`을 쓰는 NVIDIA/AMD-Linux/Apple 환경에서는 이 실행기 없이도 `acemusic service start --models <모델폴더> --out "<$Out>\ACE Music"` 한 줄로 동작합니다. 실행기는 "원클릭 + 브라우저 열기 + ROCm 환경변수 자동 설정"이 필요할 때만 쓰세요.

### 8.5 공통으로 손볼 것

- **ComfyUI 위치**: ComfyUI를 `$Comfy`가 아닌 다른 곳에 설치했다면 `COMFY_ROOT`·`$comfyRoot`·`$python`·`$py`·`$main`을 실제 경로로 바꿉니다. **포터블 레이아웃**(`ComfyUI\main.py` + `python_embeded\python.exe`)이 아니면 `python_embeded\python.exe` 자리에 ComfyUI를 실행하는 파이썬을, `ComfyUI\main.py` 자리에 `main.py` 경로를 넣습니다.
- **ComfyUI 시작 인자**: 스크립트는 `-s ComfyUI\main.py --windows-standalone-build --use-ck-attention --offline --port 8188 --listen 127.0.0.1`로 서버를 띄웁니다. `--use-ck-attention`은 AMD ROCm용 어텐션 옵션입니다. NVIDIA/다른 환경에서 인자 오류가 나면 그 옵션만 빼세요. `--windows-standalone-build`도 포터블 빌드가 아니면 제거해도 됩니다.
- **`llama-local` 의존**: TTS 자동 테스트(`tts-test.ps1`)와 ACE `warmup-test.ps1`은 원 제작 PC의 `llama-local`(Unsloth Studio 라우터) 종료·재시작 스크립트를 호출합니다. 다른 PC에 없으면 그 단계를 지우거나, 메모리 규칙만 지키고 CLI를 직접 실행하세요.

---

## 9. 새 PC 설치 후 최종 점검 체크리스트

```powershell
# 0) 변수
$AI = "D:\AI"; $Comfy = "$AI\ComfyUI_windows_portable"; $Out = "$AI\output"

# 1) 출력 폴더
New-Item -ItemType Directory -Force -Path $Out, "$Out\ACE Music" | Out-Null

# 2) 남은 프로세스/포트 확인 (아무것도 없어야 정상)
Get-Process | Where-Object { $_.ProcessName -match 'python|llama|acemusic|wscript' } | Select-Object Id, ProcessName
foreach ($p in 8000,8188,8895,23765,23784) { "$p : " + [bool](Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue) }

# 3) RAM
"{0:N1} GB 여유" -f ((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory/1MB)
```

| 도구 | 최소 스모크 테스트 | 성공 기준 |
|---|---|---|
| 그림 공방 | `image-gui.ps1 -SelfTest` → `-TestGenerate -TestModel anima -TestSize 768x768 -TestSeed 5555 -TestPrompt "a red apple"` | `logs\gui-selftest.json`의 `"ok": true`, `$Out`에 PNG 생성 |
| 영상 공방 | `video-gui.ps1 -TestRun -TestPreset preview -TestSeed 1 -TestPrompt "..."` | `logs\gui-selftest.json`의 `"ok": true`, `$Out`에 `gui_preview_*.mp4` |
| TTS | `python tts.py --text "테스트 음성입니다" --out "$Out\smoke-test.wav"` | `$Out\smoke-test.wav` 생성, `[tts] 합성 완료` 출력 |
| ACE Music | `start-acemusic.ps1 -SelfTest` → 서비스 시작 → 짧은 곡 1개 → 종료 | `SELFTEST OK`, `$Out\ACE Music\*.flac` 생성, 종료 후 23765 포트 닫힘 |

각 명령의 전체 옵션과 사전 준비는 도구별 문서에 있습니다.

---

## 10. 자주 겪는 함정 (공통)

| 증상 | 원인 / 대응 |
|---|---|
| GUI 아이콘을 눌러도 아무 반응 없음 | `.vbs`가 UTF-8 BOM으로 저장됨 → `make-shortcut.ps1` 재실행(ASCII로 재생성). 또는 이미 GUI가 실행 중(단일 실행 뮤텍스) |
| 한글 대화상자·콘솔이 깨지거나 스크립트가 구문 오류 | `.ps1`이 BOM 없는 UTF-8 → UTF-8 **BOM**으로 다시 저장 |
| 새 출력 경로에 공백이 있어 ACE Music이 경로를 잘못 읽음 | `Start-Process -ArgumentList`·CLI 인자에서 경로를 큰따옴표로 감쌈 |
| ComfyUI가 8188에서 응답 없음 | 다른 ComfyUI/좀비 python이 포트 점유. `Get-NetTCPConnection -LocalPort 8188 -State Listen` → `OwningProcess` 종료 |
| GPU 드라이버 크래시(`unspecified launch failure`, `hipErrorLaunchFailure`, CUDA OOM) | RAM/VRAM 부족. 다른 AI 도구 종료 후 재시도. 해상도·스텝 수 낮추기 |
| ComfyUI 첫 생성이 오래 걸림 | 서버 시작(모델 로드는 첫 생성 시) + 첫 커널 컴파일. 두 번째부터 빨라지는 것이 정상 |
| `sox is not recognized`, `flash-attn is not installed`, MIOpen 경고 | TTS에서 무해한 경고(합성에 영향 없음). MIOpen 경고는 AMD 폴백 커널 사용 표시 |
| 포트가 열린 채 남음 | GUI가 직접 띄운 서버는 GUI 종료 시 함께 종료됨. 다른 프로그램이 띄운 서버는 유지되므로 6.2장 포트 주인 확인 |

---

## 11. 검증 환경과 문서 버전

| 항목 | 내용 |
|---|---|
| 원 제작·검증 PC | Windows 11 · AMD Radeon 760M iGPU(gfx1103) · RAM 16GB · ROCm PyTorch 2.14.0+ROCm 10.1 · ComfyUI 0.49 |
| 실동작 검증한 것 | 그림(Anima/MOSS 스모크·GUI 생성), 영상(Wan2.1 1.3B 미리보기·표준), TTS(합성 20x 내외), ACE Music v0.4.0(웜업 후 곡 생성) |
| 문서 기준(미검증) | NVIDIA CUDA 경로, AMD Linux, Apple silicon, CPU 전용 경로, 각 도구의 공식 설치기 경로 |
| 변경 이력 | 2026-12-26 범용판 1.0 최초 작성 |
