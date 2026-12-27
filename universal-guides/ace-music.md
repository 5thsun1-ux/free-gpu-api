# ACE Music (ACE-Music-V1-Flash) — 지시서 (범용)

> **대상**: 로컬 AI 음악 생성 "ACE Music" (v0.4.0) — **어느 PC에서든 설치·운영**
> **문서 버전**: 2026-12-26 (범용판 1.0)
> **먼저 읽을 것**: [`00-common-guide.md`](00-common-guide.md) — 변수(`$AI`, `$Out`), 동시 실행 금지, PowerShell BOM 규칙, 경로 수정 표
> **검증 환경**: Windows 11 · AMD Radeon 760M iGPU(gfx1103) · RAM 16GB · ROCm 10.1 · Python 3.14 · ACE Music v0.4.0 (수동 ROCm 설치 경로)
> **공식 문서**: `github.com/ACE-Music/ACE-Music-V1-Flash` → `docs/INSTALL.md`, `docs/CLI.md`

이 문서의 모든 명령은 **PowerShell** 기준이며(셸 표시가 `bash`인 블록 제외), 먼저 아래 3줄을 실행한 상태를 가정합니다.

```powershell
$AI = "D:\AI"; $Out = "$AI\output"
New-Item -ItemType Directory -Force -Path "$Out\ACE Music" | Out-Null
```

> 곡/라이브러리 저장소(`--out`)는 **`$Out\ACE Music`** 입니다. `--out` 폴더 안에는 곡 파일과 함께 `logs\`, `versions\`, `profiles\` 같은 ACE 내부 폴더가 생깁니다.

---

## 1. 개요

**ACE Music**은 ACE-Music-V1-Flash 모델을 로컬에서 돌리는 음악 생성 도구입니다. 텍스트 프롬프트(설명·가사·스타일·악보·길이)로 곡을 만들고, 결과를 FLAC 등으로 저장합니다.

- **구성**: 네이티브 CLI/서비스(`acemusic` — Rust) + Python 추론 환경(LM + DiT + 오디오 디코더, 모델 약 9.8GB)
- **백엔드**: GPU/OS에 따라 자동 선택 — Apple silicon은 MLX, NVIDIA/AMD는 PyTorch(+vLLM 또는 AMD용 nanovllm), Windows AMD는 ROCm PyTorch + captured-graph LM(nanovllm)
- **인터페이스**: 웹 UI(기본 포트 `23765`, 사용 중이면 23784까지 다음 빈 포트) · CLI(`acemusic`) · (선택) 이 키트의 Windows 원클릭 실행기
- **출력**: FLAC(기본) · MP3 · WAV · M4A · OPUS, 길이 최대 600초, 48kHz 스테레오

### 요구 사항과 검증 상태

| 항목 | 내용 |
|---|---|
| OS/GPU | 아래 표 참고. 공식 문서: Apple silicon, NVIDIA, AMD, Vulkan, CPU 지원, 8GB GPU까지 |
| RAM | **16GB 이상 권장**(서비스 실행 시 약 5GB + OS/다른 프로그램). 8GB GPU라도 시스템 RAM은 넉넉해야 함 |
| 디스크 | **약 30GB 여유 권장** (모델 약 10~13GB + Python 환경/PyTorch/캐시) |
| 사전 도구 | 인터넷, (수동 경로만) `git`, `uv`, C 컴파일러 또는 Triton 번들 TinyCC |

**공식 문서(`docs/INSTALL.md`) 기준 백엔드 자동 선택**

| PC | 백엔드 | 비고 |
|---|---|---|
| Mac (Apple silicon) | MLX (세 모델 모두) | 공식 설치기 자동 |
| NVIDIA GPU + Linux | vLLM(LM) + PyTorch(DiT·디코더) | 공식 설치기 자동 |
| NVIDIA GPU + Windows | vLLM + PyTorch, GPU 메모리에 맞춰 정밀도/스위치 자동 | 공식 설치기 자동. 10GB 카드는 저VRAM 모드(`ACEMUSIC_LOW_VRAM=1`, INT8 LM), 8GB 카드는 `--staged`(워커 교대) |
| AMD GPU + Windows | captured-graph LM(nanovllm, 4bit) + PyTorch(ROCm) | **공식 `acemusic setup`은 AMD+Windows에서 중단** → 3장 B 수동 환경 필요. 검증 조합: `torch 2.14.0+rocm10.1.0`, `rocm-sdk-* 10.1.0`, CPython 3.14 x64, `triton-windows 3.9` |
| AMD GPU + Linux | vLLM(ROCm) + PyTorch | 공식 설치기 자동 |
| 그 외(Vulkan/CPU 등) | `--backend cpp` (직접 지정) | 느림. `acemusic hardware`로 선택 확인 |

| 환경 | 상태 |
|---|---|
| Windows 11 + AMD ROCm(760M iGPU) + RAM 16GB | **실동작 검증** — v0.4.0 수동 ROCm 설치, 웜업 후 20초 곡 생성 성공 (`output\ACE Music\smoke-test.flac`) |
| NVIDIA (Windows/Linux) · AMD Linux · Apple silicon | **미검증(공식 문서 기준)** — 공식 설치기(`install.ps1`/`install.sh`/앱)가 GPU에 맞춰 자동 구성 |
| 8GB GPU · CPU fallback | **미검증(공식 문서 기준)** — `--staged`, `--backend cpp` |

---

## 2. 설치 방법 A — 공식 설치기 (권장: Apple silicon · NVIDIA · AMD Linux)

> 공식 문서 기준입니다. 원 제작 PC(AMD + Windows)는 이 경로가 지원되지 않아 3장 B로 설치했습니다.

**방법 A-1 — 원라인 설치 (CLI + Python 환경 + 모델)**

```powershell
# Windows (NVIDIA)
irm https://github.com/ACE-Music/ACE-Music-V1-Flash/releases/latest/download/install.ps1 | iex
```
```sh
# macOS (Apple silicon), Linux (x86-64)
curl -fsSL https://github.com/ACE-Music/ACE-Music-V1-Flash/releases/latest/download/install.sh | sh
```

**방법 A-2 — 데스크톱 앱** — GitHub Releases의 `.exe`/`.msi`(Windows), `.dmg`(macOS), `.deb`/`.rpm`/`.AppImage`(Linux) 설치. 첫 실행이 GPU 구성을 고르고 모델을 내려받습니다.

**설치 후:**

```powershell
# 1) 하드웨어 인식·선택된 백엔드/정밀도 확인
acemusic hardware

# 2) (필요하면) 모델 다운로드 — 설치기가 이미 받았으면 생략
acemusic download --models "$AI\ace-music\models"

# 3) 서비스 시작 (모델·라이브러리 경로 지정)
acemusic service start --models "$AI\ace-music\models" --out "$Out\ACE Music"

# 4) 곡 생성
acemusic run "Warm jazz piano trio with swing feel" -o "$Out\ACE Music\jazz.flac" --duration 20 --json

# 5) 종료
acemusic service stop
```
- `acemusic setup`은 Python 환경을 준비하는 명령입니다(모델은 로드하지 않음). 설치는 `~\.local\bin`(macOS/Linux는 `~/.local/bin`)에 들어가며 PATH는 자동 수정되지 않을 수 있으니, 명령이 없다면 그 폴더를 PATH에 추가하거나 전체 경로로 실행하세요.
- 저메모리 GPU: `acemusic service start ... --staged`(한 워커씩) — `acemusic hardware`가 권하는 설정을 따르는 것이 가장 안전합니다.
- 지원 밖 GPU/CPU: `--backend cpp`를 직접 지정해야 할 수 있습니다(느림).

---

## 3. 설치 방법 B — 수동 설치 (Windows + AMD ROCm, 또는 공식 설치기가 거부·실패할 때)

> 전체 소요: 네트워크 속도에 따라 **1~3시간** (모델 9.8GB + PyTorch 약 2GB + 첫 웜업). 아래는 원 제작 PC에서 검증된 순서입니다. 버전(`gfx1103`, `2.14.0+rocm10.1.0`, v0.4.0)은 원 제작 PC 기준이므로, 다른 AMD GPU는 본인 카드에 맞게 바꾸세요.

### 3.1 uv 설치 (없으면)

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
& "$env:USERPROFILE\.local\bin\uv.exe" --version
```
아래에서는 `uv`로 표기합니다(없으면 `& "$env:USERPROFILE\.local\bin\uv.exe"`로 바꿔 실행).

### 3.2 acemusic.exe 설치 (공식 portable CLI)

GitHub 릴리스의 Windows 압축을 받아 `~\.local\bin\`에 넣습니다(v0.4.0 기준).

```powershell
$ver = "v0.4.0"
$zip = "$env:TEMP\acemusic-windows-amd64.zip"
Invoke-WebRequest -Uri "https://github.com/ACE-Music/ACE-Music-V1-Flash/releases/download/$ver/acemusic-windows-amd64.zip" -OutFile $zip
Expand-Archive -Path $zip -DestinationPath "$env:TEMP\acemusic-x" -Force
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.local\bin" | Out-Null
Copy-Item "$env:TEMP\acemusic-x\acemusic.exe" "$env:USERPROFILE\.local\bin\" -Force
Remove-Item $zip, "$env:TEMP\acemusic-x" -Recurse -Force
& "$env:USERPROFILE\.local\bin\acemusic.exe" --version
# 기대: acemusic 0.4.0 (ACE Music V1 Flash)
```
`~\.local\bin`이 PATH에 없으면 전체 경로로 실행하거나 사용자 PATH에 추가하세요.

### 3.3 작업 폴더 + Python 가상환경

```powershell
$aceRoot = "$AI\ace-local"
New-Item -ItemType Directory -Force -Path $aceRoot | Out-Null
Set-Location $aceRoot
uv venv venv --python 3.14
```
`venv\pyvenv.cfg`의 `home`이 uv가 관리하는 CPython 3.14를 가리키면 정상. (TTS는 3.13 — **venv를 분리**하세요.)

### 3.4 ROCm PyTorch 설치 (AMD GPU)

AMD `whl-next` 인덱스에서 **본인 GPU 아키텍처 전용 wheel**을 받습니다. 아래는 gfx1103(760M)에서 검증된 조합입니다.

```powershell
$py = "$aceRoot\venv\Scripts\python.exe"
uv pip install --python $py `
  "torch[device-gfx1103]==2.14.0+rocm10.1.0" `
  "torchvision[device-gfx1103]==0.29.0a0+rocm10.1.0" `
  "torchaudio==2.11.0.3+rocm10.1.0" `
  --index-url https://stable.repo.amd.com/rocm/whl-next/
& $py -c "import torch; print(torch.__version__, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
# 기대: 2.14.0+rocm10.1.0 True AMD Radeon 760M Graphics (또는 본인 GPU 이름)
```
- 다른 AMD GPU는 `device-gfx####`와 wheel 버전을 AMD 문서/인덱스에서 확인해 바꿉니다. `HSA_OVERRIDE_GFX_VERSION`은 이 wheel에서 설정하지 않습니다.
- ROCm on Windows는 지원 GPU가 제한적입니다. 카드가 미지원이면 Linux(ROCm, 공식 설치기)나 CPU/Vulkan 백엔드를 고려하세요.

### 3.5 triton-windows 설치

Triton은 DiT의 gated delta rule 커널에 필요합니다(검증: `triton-windows 3.9.0.post30`).

```powershell
uv pip install --python $py triton-windows
```

### 3.6 소스 체크아웃 + 편집 설치

```powershell
Set-Location $aceRoot
git clone https://github.com/ACE-Music/ACE-Music-V1-Flash.git src
Set-Location src
git checkout v0.4.0
uv pip install --python "$aceRoot\venv\Scripts\python.exe" -e ".[pytorch]"
Set-Location ..
```
> **공식 문서 기준(AMD Windows)**: `-e ".[pytorch]"` — `pytorch` 추가 의존성(`flash-linear-attention` 등, DiT의 gated delta rule용)을 함께 설치합니다. 공식 `docs/INSTALL.md`의 AMD GPU on Windows 절차가 이 명령입니다.
> **원 제작 PC 참고**: 원 제작 PC의 검증 설치는 `-e .`(추가 의존성 없이)로 했고 `ACEMUSIC_COMPILE=0`으로 동작했습니다. `.[pytorch]` 설치가 의존성 문제로 실패하면 `-e .`로 설치하고, DiT 커널 관련 오류가 나면 3.5의 Triton과 `ACEMUSIC_COMPILE` 설정(3.8)을 확인하세요.
> **중요**: 설치 후 **torch가 PyPI 일반 버전으로 덮어써지지 않았는지** 확인하세요.
> `& $py -c "import torch; print(torch.__version__)"` → `+rocm10.1.0`이어야 합니다. 바뀌었으면 3.4를 다시 실행합니다.

### 3.7 모델 다운로드 (약 9.8GB)

```powershell
$env:ACEMUSIC_PYTHON = $py
$ace = "$env:USERPROFILE\.local\bin\acemusic.exe"
& $ace download --models "$aceRoot\models"
```
완료 확인: `$aceRoot\models\lm\`, `dit\`, `decoder\` 세 폴더가 있고 `.part` 임시파일이 없어야 합니다. 총 크기 약 9.8GB. (이어받기 지원)

### 3.8 환경변수와 서비스 기동

수동 환경에서는 `acemusic`이 사용할 파이썬과 컴파일러 등을 알려줘야 합니다.

| 변수 | 값 | 이유 |
|---|---|---|
| `ACEMUSIC_PYTHON` | `$aceRoot\venv\Scripts\python.exe` | Rust 서비스가 호출할 Python 지정 |
| `CC` | `$aceRoot\venv\Lib\site-packages\triton\runtime\tcc\tcc.exe` | **MSVC/Windows SDK가 없는 PC**에서 Triton이 TinyCC로 컴파일하도록 지정. MSVC가 설치돼 있고 Triton 기본 컴파일러가 동작하면 생략 가능 |
| `ACEMUSIC_COMPILE` | `0` | 원 제작 PC(760M)에서 오디오 디코더의 TorchInductor 컴파일이 크래시해 eager로 실행. **다른 GPU에서 같은 크래시가 날 때만** 설정 |
| `TORCHINDUCTOR_CACHE_DIR` | `$aceRoot\cache\torchinductor` | 다른 도구와 캐시를 섞지 않도록 분리(선택) |
| `NO_COLOR` | `1` | 로그에 ANSI 코드 제거(선택) |

```powershell
$env:ACEMUSIC_PYTHON = $py
$env:CC = "$aceRoot\venv\Lib\site-packages\triton\runtime\tcc\tcc.exe"   # MSVC 없는 PC만
$env:ACEMUSIC_COMPILE = "0"                                              # 원 제작 PC 경험 기준(문제 없으면 불필요)
$env:TORCHINDUCTOR_CACHE_DIR = "$aceRoot\cache\torchinductor"

# 점검: 어떤 백엔드/정밀도로 돌릴지 확인
& $ace hardware

# 서비스 시작 (백그라운드, --json --quiet 선택)
& $ace service start --models "$aceRoot\models" --out "$Out\ACE Music"
# 또는 포그라운드로 로그를 보며: & $ace serve --models "$aceRoot\models" --out "$Out\ACE Music"
```
- 시작 직후에는 모델 로딩·웜업(`readiness: warming`)이 진행됩니다. 웹 UI(`http://127.0.0.1:23765`)의 준비 표시가 끝나면 곡을 만들 수 있습니다.
- **첫 웜업은 커널 컴파일 때문에 길 수 있습니다.** 원 제작 PC에서는 첫 웜업 약 19분, 캐시가 있는 재시작은 약 4~5분이었습니다. GPU에 따라 다릅니다.
- `service start`는 백그라운드 서비스를 띄우고 준비되면 터미널로 돌아옵니다. 종료는 `& $ace service stop`.

### 3.9 (선택) 이 키트의 Windows 실행기·아이콘·자동 테스트

원 제작 PC에는 `acemusic`을 한 번에 띄우고 브라우저를 여는 실행기(`start-acemusic.ps1`/`.vbs`), 종료기(`stop-acemusic.ps1`/`.vbs`), 바탕화면 아이콘(`ACE Music`, `ACE Music 종료`), 자동 웜업 테스트(`tools\warmup-test.ps1`)가 있습니다. **공식 경로(A)에서는 필요 없고, Windows 원클릭 실행이 필요할 때만** 쓰세요.

복사해서 쓰려면 아래 경로를 본인 것으로 바꿉니다(공통 안내 8.4).

| 파일 | 바꿀 값 |
|---|---|
| `start-acemusic.ps1` | `$root`(=`$aceRoot`), `$ace`(`acemusic.exe` 실제 경로), `$songs`(=`$Out\ACE Music`) |
| `stop-acemusic.ps1` | `$root`, `$ace` |
| `tools\warmup-test.ps1` | `$root`, `$songs`, `$ace`, llama-local 정지 단계(없으면 제거) |
| `make-shortcut.ps1` | `$root`, VBS 안의 스크립트 경로 |

> **공백 주의**: `$Out\ACE Music`에는 공백이 있습니다. PowerShell `Start-Process -ArgumentList`는 배열을 공백으로 이어 붙이므로, 스크립트에서 `--out` 값을 **큰따옴표로 감싸** 넘겨야 합니다(원 제작 PC 스크립트는 수정돼 있음). CLI에서 직접 칠 때도 `--out "$Out\ACE Music"`처럼 인용하세요.

실행기 SelfTest(경로·GPU·Triton 커널·모델·바로가기 점검):
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -STA -File "$aceRoot\start-acemusic.ps1" -SelfTest
# 통과 시: 각 항목 PASS + SELFTEST OK
```
SelfTest는 원 제작 PC의 항목 구성(ROCm venv·gfx1103·triton tcc·모델 9GB 이상 등)을 점검합니다. 본인 환경과 다른 항목(예: 모델 위치, `$aceRoot`)은 스크립트의 점검 부분도 함께 고쳐야 합니다.

---

## 4. 서비스 상태 확인

```powershell
$ace = "$env:USERPROFILE\.local\bin\acemusic.exe"
& $ace ps                                   # 모델/작업 상태 (서비스 시작 없이 확인)
Get-Content "$env:USERPROFILE\.config\acemusic\service.json" -Encoding UTF8   # 실제 주소
# { "url": "http://127.0.0.1:23765", ... }
```
- 포트는 기본 23765, 사용 중이면 23784까지 다음 빈 포트를 시도합니다.
- `/api/info`에서 준비 상태(readiness: warming → ready)와 웜업 시간을 볼 수 있습니다.
- Linux/macOS는 `~/.config/acemusic/`.

---

## 5. 곡 만들기

### 웹 UI (권장)
서비스가 열린 뒤 브라우저에서 `http://127.0.0.1:23765` (또는 `service.json`의 url) → 프롬프트·가사 입력, 곡 생성, 라이브러리 관리, 악보 편집.

### CLI

```powershell
$ace = "$env:USERPROFILE\.local\bin\acemusic.exe"

# 서비스 시작 (models/out 경로 매번 지정; 이미 실행 중이면 기존 서비스 사용)
& $ace service start --models "$AI\ace-local\models" --out "$Out\ACE Music"

# 곡 생성 (20초 jazz, JSON 결과) — 출력 경로는 큰따옴표로
& $ace run "A warm jazz piano trio with swing feel, upright bass and light brushes" `
  -o "$Out\ACE Music\jazz.flac" --duration 20 --json

# 내장 예시로 만들기
& $ace run --example 009 -o "$Out\ACE Music\duet.flac"

# 목록
& $ace list

# 서비스 내림
& $ace service stop
```
- 출력 포맷: `--format flac|mp3|wav|m4a|opus` (생략 시 출력 파일 확장자를 따르고, 확장자도 없으면 flac)
- 길이: `--duration 초` (최대 600). 전체 옵션은 `& $ace run --help`.
- `--models`·`--out`을 매번 지정하지 않으려면 `acemusic`의 저장 설정(예: `acemusic setup`/앱 설정)을 쓰거나, 이 키트 실행기가 고정 경로로 넘기게 하세요.
- **원 제작 PC 실측 예시(참고)**: 캐시가 있는 상태에서 웜업 260초, 20초 곡 생성 79.5초. 첫 웜업(커널 컴파일 포함)은 약 19분이었습니다. NVIDIA 전용 GPU는 보통 훨씬 빠릅니다.

---

## 6. 자동 웜업 테스트 (선택, `tools\warmup-test.ps1`)

원 제작 PC용 Windows 스크립트입니다. "llama-server 중단 → 서비스 시작 → 웜업 대기(최대 60분) → 테스트 곡 생성 → 보고서"를 한 번에 실행합니다. **다른 PC에서는 llama-local 단계를 제거하고 `$root`/`$songs`/`$ace`를 수정**해 쓰거나, 그냥 5장의 `acemusic service start` + `acemusic run`을 직접 실행하세요.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$AI\ace-local\tools\warmup-test.ps1"
```
- 보고서: `$AI\ace-local\logs\warmup-test-report.txt`
- 성공 시 `$Out\ACE Music\smoke-test.flac` 생성 + `REPORT DONE (성공)`
- ⚠️ **성공해도 서비스는 RUNNING 상태로 남습니다**(약 5GB 점유). 종료는 `acemusic service stop` 또는 `stop-acemusic.ps1`.
- 실패 시 readiness/`service.log`/`audio.log` 끝을 보고서에 남기고 서비스를 내립니다.

---

## 7. 출력과 로그

| 경로 | 내용 |
|---|---|
| `$Out\ACE Music\` | 생성된 곡(FLAC·MP3·WAV·M4A·OPUS — 기본 FLAC), `--out` 대상 (통합 출력 폴더 아래) |
| `$Out\ACE Music\logs\` | 작업자별 로그(`audio.log`, `lm.log` 등) |
| `$Out\ACE Music\versions\` | 곡 버전/웜업 메트릭(`warmup-metrics.json` 등) |
| `$Out\ACE Music\profiles\` | (생기면) 프로필 기록 |
| `$AI\ace-local\logs\launcher.log` | 실행기(start/stop) 호출 기록(이 키트 실행기 사용 시) |
| `$AI\ace-local\logs\download.log` | 모델 다운로드 기록(있다면) |
| `$AI\ace-local\logs\service-start-*.log` | 서비스 시작 stderr/stdout 스냅샷(실행기 사용 시) |
| `%USERPROFILE%\.config\acemusic\service.log` (Linux/macOS `~/.config/acemusic/service.log`) | 서비스 본체 로그(가장 상세) |

문제 진단: ① `service.log` 끝 → ② `$Out\ACE Music\logs\audio.log`·`lm.log` → ③ `acemusic ps` / `service.json`.

---

## 8. 메모리 주의 (반드시 읽을 것)

- ACE Music 서비스만으로 약 **5GB** (원 제작 PC 기준), 웜업 중에는 더 사용합니다. 공식 문서에 따르면 8GB GPU는 `--staged`(한 워커씩, 약 4.2GiB)로 동작합니다.
- **다른 로컬 AI(LLM 서버, TTS, 그림/영상 생성)와 동시에 돌리지 마세요.** RAM이 부족하면 GPU 드라이버 크래시(`unspecified launch failure` / `hipErrorLaunchFailure` / CUDA OOM)나 웜업 실패가 납니다.
- RAM 16GB PC: 여유 RAM 6GB 이상일 때 실행하는 것이 안전합니다.
- 서비스를 쓰지 않을 때는 `acemusic service stop`으로 모델 메모리를 해제하세요.

---

## 9. 트러블슈팅

| 증상 | 원인/대응 |
|---|---|
| `acemusic.exe not found` | `~\.local\bin\acemusic.exe` 확인(3.2) 또는 PATH/전체 경로 사용 |
| 공식 `acemusic setup`이 AMD GPU에서 멈춤/거부 | Windows+AMD는 공식 자동 경로가 없습니다 → 3장 B 수동 환경. `ACEMUSIC_PYTHON`을 그 venv로 지정 |
| `acemusic hardware`가 CPU/Vulkan으로 잡힘 | GPU 드라이버/PyTorch 인식 문제. NVIDIA는 CUDA 빌드, AMD는 ROCm 빌드인지 확인. 수동 환경은 `ACEMUSIC_PYTHON`이 올바른지 확인 |
| `cuda.is_available()` False (AMD 수동) | ROCm wheel이 본인 GPU 아키텍처용인지 확인(3.4). `HSA_OVERRIDE_GFX_VERSION` 설정 금지 |
| Triton 컴파일 실패 | MSVC가 없으면 `CC`를 `tcc.exe`로 지정(3.8). 있다면 SelfTest/첫 웜업 로그의 컴파일 오류 확인 |
| | 곡 생성 중 크래시 | RAM 부족 — 다른 AI 종료 후 재시도(8장). `service.log` 확인. AMD 760M처럼 Inductor 컴파일 크래시가 나면 `ACEMUSIC_COMPILE=0` |
| 첫 웜업이 너무 오래 걸림 | 첫 실행은 커널 컴파일로 정상적으로 깁니다(원 제작 PC 19분). 두 번째부터 캐시로 단축. 첫 웜업 완료 전에 끄지 말고 기다려 보세요 |
| 브라우저가 안 열림 | `service.json`의 url 직접 접속. CLI로 시작했다면 `start http://127.0.0.1:23765` |
| 포트 충돌 | 서비스가 자동 폴백(23765→23784). 실제 주소는 `service.json` |
| `--out` 경로를 잘못 인식 | 공백 포함 경로는 큰따옴표로 감싸기. PowerShell `Start-Process`는 인자 배열을 공백으로 이어 붙이므로 스크립트에서는 따옴표를 직접 넣기 |
| 모델 다운로드 중단 | `acemusic download --models ...` 재실행(이어받기). `.part` 파일이 남아 있으면 재개됨 |
| `service stop` 후에도 프로세스가 남음 | 잠시 대기 후 `acemusic ps`. 그래도 남으면 `service.json`의 포트/프로세스 확인 |
| 스크립트 한글 깨짐/구문 오류 | `.ps1`을 UTF-8 **BOM**으로 저장. `.vbs`는 BOM 없는 ASCII (`make-shortcut.ps1` 재실행) |

---

## 10. 파일 목록과 다른 PC 적용

### 이 키트의 수동 설치 레이아웃 (3장 B)

```
$AI\ace-local\
├── venv\                 Python 3.14 + ROCm PyTorch + 편집 설치된 acemusic 패키지
├── src\                  ACE-Music-V1-Flash 소스(git, v0.4.0)
├── models\               lm\ dit\ decoder\ (약 9.8GB)
├── cache\                torchinductor 캐시(분리)
├── logs\                 launcher.log, download.log, service-start-*.log
├── tools\warmup-test.ps1 자동 웜업 테스트(선택)
├── start-acemusic.ps1    서비스 시작기(+ .vbs, -SelfTest 포함) (선택)
├── stop-acemusic.ps1     서비스 종료기(+ .vbs) (선택)
├── make-shortcut.ps1     아이콘·VBS·바탕화면 바로가기 재생성 (선택)
├── acemusic.ico / acemusic-stop.ico
└── README.md             요약

$Out\ACE Music\           곡 + logs\ · versions\ · profiles\ (통합 출력 폴더 아래)
```

### 다른 PC 설치 체크리스트

- [ ] 내 PC가 공식 지원 경로(Apple silicon / NVIDIA / AMD Linux)인지 확인 → 맞으면 **2장 A**로 설치, `acemusic hardware`로 백엔드 확인
- [ ] AMD + Windows라면 **3장 B**: uv → `acemusic.exe` → Python 3.14 venv → ROCm PyTorch → triton-windows → 소스 편집 설치(`-e ".[pytorch]"`, 실패 시 `-e .`) → 모델 다운로드
- [ ] `pip install -e ...` 후 torch가 ROCm 빌드 그대로인지 확인
- [ ] `ACEMUSIC_PYTHON`(필수 수동), `CC`(MSVC 없을 때), `ACEMUSIC_COMPILE=0`(크래시 시) 설정
- [ ] `--out`을 `$Out\ACE Music`으로 지정(공백은 큰따옴표)
- [ ] `acemusic service start` → readiness ready → 20초 내외 곡 1개 생성 → `acemusic service stop`
- [ ] (선택) 이 키트 실행기·아이콘·warmup 스크립트는 3.9장 표대로 경로 수정 후 `-SelfTest`

---

## 11. 업데이트·재설치

```powershell
$ace = "$env:USERPROFILE\.local\bin\acemusic.exe"
$aceRoot = "$AI\ace-local"

# (수동 설치) 소스 업데이트 — 업데이트 후에도 torch ROCm/CUDA 빌드 유지 확인 필수
git -C "$aceRoot\src" pull
uv pip install --python "$aceRoot\venv\Scripts\python.exe" -e "$aceRoot\src"
& "$aceRoot\venv\Scripts\python.exe" -c "import torch; print(torch.__version__)"

# (공식 설치) 새 버전이 있는지 확인 (설치 자체는 하지 않음)
& $ace update
# 실제 업데이트: 2장 A의 공식 설치기(install.ps1/install.sh/앱 설치파일)를 최신 릴리스로 다시 실행

# 모델 재다운로드(이어받기)
& $ace download --models "$aceRoot\models"

# 검증
& $ace hardware
& $ace service start --models "$aceRoot\models" --out "$Out\ACE Music"
& $ace service stop
```
새 버전으로 올릴 때는 공식 릴리스 태그(예: v0.4.1)와 `docs/INSTALL.md`의 검증 조합을 확인하고, ROCm/PyTorch 버전이 달라졌으면 3.4도 함께 맞추세요.

---

## 12. 변경 이력

| 날짜 | 내용 |
|---|---|
| 2026-12-26 | 범용판 1.0 최초 작성 — 원 제작 PC 지시서(2026-12-26 작성: v0.4.0 ROCm 수동 설치·실측·출력 통합)를 특정 PC 값 없이 재구성. 공식 설치 경로(2장 A)와 공식 문서의 하드웨어별 백엔드 표 추가, 수동 ROCm 경로(3장 B) 유지, 검증 상태·다른 PC 체크리스트 추가 |

*원 제작 PC의 실측 기록과 상세 변경 이력은 상위 폴더의 `ACE Music 지시서.md`(이 PC 기준판)에 있습니다.*
