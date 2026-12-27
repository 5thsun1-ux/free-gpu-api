# 영상 공방 — 지시서 (범용)

> **대상**: 로컬 텍스트→영상 GUI/CLI "영상 공방" (Wan2.1-T2V-1.3B · ComfyUI) — **어느 Windows PC에서든 설치·운영**
> **문서 버전**: 2026-12-26 (범용판 1.0)
> **먼저 읽을 것**: [`00-common-guide.md`](00-common-guide.md) — 변수(`$AI`, `$Comfy`, `$Out`), 동시 실행 금지, PowerShell BOM 규칙, 경로 수정 표
> **검증 환경**: Windows 11 · AMD Radeon 760M iGPU(gfx1103) · RAM 16GB · ROCm 10.1 · ComfyUI 0.49
> **모델**: `Comfy-Org/Wan_2.1_ComfyUI_repackaged` (원본 `Wan-AI/Wan2.1-T2V-1.3B`)

이 문서의 모든 명령은 **PowerShell** 기준이며, 먼저 아래 3줄을 실행한 상태를 가정합니다.

```powershell
$AI = "D:\AI"; $Comfy = "$AI\ComfyUI_windows_portable"; $Out = "$AI\output"
New-Item -ItemType Directory -Force -Path $Out | Out-Null
```

---

## 1. 개요

**영상 공방**은 ComfyUI를 감싼 로컬 텍스트→영상 생성 GUI입니다.
노드 편집기·명령줄·모델 경로를 몰라도, **바탕화면 아이콘 → 프롬프트 입력 → 프리셋 선택 → [▶ 영상 만들기]** 한 번으로 서버 시작부터 MP4 저장까지 끝납니다.

- **모델**: Wan2.1-T2V-1.3B (확산 모델 + umt5-xxl fp8 텍스트 인코더 + Wan2.1 VAE, 합계 약 9.83GB)
- **왜 이 모델인가**: 로컬에서 돌릴 수 있는 T2V 모델 중 크기가 작은 편(1.3B)이라 8~16GB VRAM/RAM급 PC에서도 현실적입니다. 5B~14B+ 모델(Wan2.2-TI2V-5B, Wan2.2-T2V-A14B, HunyuanVideo 등)은 고사양 GPU용입니다.
- **성능 기대치**: 원 제작 PC(AMD 760M iGPU)에서 3초 표준 프리셋이 약 22분 걸렸습니다. NVIDIA 전용 GPU는 보통 훨씬 빠르지만, **실측 검증은 원 제작 PC에서만** 했습니다.

### 요구 사항과 검증 상태

| 항목 | 최소 / 권장 | 비고 |
|---|---|---|
| OS | Windows 10/11 64비트 | GUI는 WinForms. Linux/macOS는 `run_wan.py` CLI만 가능(스크립트 수정 필요, 미검증) |
| GPU | NVIDIA/AMD 중 ComfyUI가 동작하는 GPU. **VRAM 8GB 이상 권장** | 텍스트 인코더가 fp8 6.74GB라 VRAM 6GB 이하는 오프로드로 매우 느려질 수 있음(미검증) |
| RAM | **16GB 이상 권장** | 모델 9.83GB + 활성값 + ComfyUI. RAM 16GB에서 실동작 확인 |
| 디스크 | 약 12GB 이상 여유(모델 9.83GB + 임시 다운로드) | ComfyUI는 그림 공방과 공용 |
| ComfyUI | 0.49 이상(Wan2.1 T2V 네이티브 지원) | 추가 파이썬 패키지 불필요 |
| Python(`run_wan.py`) | `requests`만 있으면 됨 | ComfyUI 임베디드 파이썬 또는 별도 venv |

| 환경 | 상태 |
|---|---|
| Windows 11 + AMD ROCm(760M iGPU) + RAM 16GB | **실동작 검증** — 미리보기 GUI 156초, 표준 CLI 1320초(22분), 표준 832×480·49프레임·20스텝 |
| Windows + NVIDIA CUDA | **미검증**. ComfyUI CUDA가 동작하면 같은 스크립트를 쓸 수 있으나 `--use-ck-attention`(AMD용) 제거 필요할 수 있음(공통 안내 8.5) |
| Linux / macOS | **미검증**. CLI(`run_wan.py`)만 쓸 경우 Windows 전용 경로·프로세스 처리를 수정해야 함 |

### 동작 구조

```
바탕화면 "ComfyUI 영상 공방" 아이콘 (.lnk)
  └─ wscript.exe → video-gui.vbs   (콘솔 창 없이 실행)
      └─ video-gui.ps1             (WinForms GUI)
          ├─ settings.json         ← 프롬프트·프리셋·시드·자동 열기 저장/복원
          ├─ ComfyUI 서버(127.0.0.1:8188) 확인 → 없으면 직접 시작
          └─ run_wan.py            ← 워커 (ComfyUI 파이썬으로 실행)
              ├─ /prompt 로 Wan2.1 T2V 워크플로 제출
              ├─ /history 폴링 (30초마다 진행 로그)
              └─ /view 로 MP4 다운로드 → $Out + meta_*.json
```

| 구성 요소 | 파일 | 역할 |
|---|---|---|
| GUI | `video-gui.ps1` | 창, 설정 저장, 다른 AI/RAM 점검, 서버 시작·종료, 워커 실행, 진행률 |
| 실행기 | `video-gui.vbs` | 콘솔 없이 GUI를 띄우는 래퍼(**BOM 없는 ASCII**, `make-shortcut.ps1`이 생성) |
| 워커 | `run_wan.py` | 서버 확인/자동 시작, Wan2.1 T2V 그래프 제출, MP4·메타 저장 |
| 모델 설치 | `download_models.py` | HuggingFace에서 모델 3종 다운로드 → `ComfyUI\models\`로 이동(재실행 안전) |
| 설치 | `install.ps1` | 전제 조건·모델 확인 → 아이콘/바로가기 생성 → GUI SelfTest |
| 바로가기 | `make-shortcut.ps1` | `.ico`·`.vbs`·바탕화면 `ComfyUI 영상 공방.lnk` 생성 |
| 설정 | `settings.json` | GUI 설정 자동 저장(첫 생성 때 생성) |

- **포트**: ComfyUI `127.0.0.1:8188` (그림 공방과 공용, 로컬 전용)
- **단일 실행**: GUI는 뮤텍스 `video-local-video-gui`로 1개만 허용
- **오프라인**: 서버를 `--offline`으로 띄워 생성 중 모델을 내려받지 않음

---

## 2. 설치

### 2.1 ComfyUI 준비

그림 공방과 **같은 ComfyUI**를 씁니다. 이미 그림 공방을 설치했다면 건너뜁니다. 처음이라면 [`image-studio.md`](image-studio.md) 2.1장을 따라 `$Comfy`에 ComfyUI(0.49 이상, GPU에 맞는 PyTorch 포함)를 준비하세요.

### 2.2 모델 3종

`Comfy-Org/Wan_2.1_ComfyUI_repackaged` 저장소의 `split_files/...` 파일 3개를 받아 `$Comfy\ComfyUI\models\` 아래 표의 위치에 둡니다.

| 모델 | 저장 위치 (`$Comfy\ComfyUI\models\...`) | 크기 | 저장소 안 경로 |
|---|---|---|---|
| Wan2.1 T2V 1.3B 확산 모델 | `diffusion_models\wan2.1_t2v_1.3B_fp16.safetensors` | 2.84 GB | `split_files/diffusion_models/wan2.1_t2v_1.3B_fp16.safetensors` |
| 텍스트 인코더 umt5-xxl (fp8) | `text_encoders\umt5_xxl_fp8_e4m3fn_scaled.safetensors` | 6.74 GB | `split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors` |
| Wan2.1 VAE | `vae\wan_2.1_vae.safetensors` | 0.25 GB | `split_files/vae/wan_2.1_vae.safetensors` |
| **합계** | | **9.83 GB** | |

**방법 A — `download_models.py` 사용 (권장)**

`download_models.py`는 `huggingface_hub.hf_hub_download`로 임시 폴더(`downloads\`)에 받은 뒤 대상으로 옮기고, 파일 크기 하한(2.5GB / 6GB / 200MB)으로 손상·미완료를 거릅니다. 이미 정상 크기면 건너뜁니다.

```powershell
# 1) 다운로더 스크립트의 경로를 본인 환경에 맞게 수정: COMFY_MODELS, DL_DIR (2.3장 표)
# 2) huggingface_hub 가 있는 파이썬을 $hfPy 로 지정
$hfPy = "$Comfy\python_embeded\python.exe"     # 예: 임베디드 파이썬. huggingface_hub 없으면 & $hfPy -m pip install huggingface_hub
& $hfPy -c "import huggingface_hub; print(huggingface_hub.__version__)"
& $hfPy "$AI\video-local\download_models.py"
```
`pip`이 없는 임베디드 환경이면 `uv venv "$AI\dl-venv" --python 3.13` 후 `uv pip install --python "$AI\dl-venv\Scripts\python.exe" huggingface_hub`으로 별도 venv를 만들어 `$hfPy`로 쓰면 됩니다.

**방법 B — 직접 다운로드**

브라우저 또는 `huggingface-cli`/`hf` 명령으로 위 3개 파일을 받아 `models\` 아래 대상 경로로 옮깁니다. 예:
```powershell
# huggingface-cli 가 있는 파이썬: repo의 하위 경로를 유지해 받은 뒤 파일 3개를 models\ 아래로 복사
& $hfPy -m huggingface_hub.commands.huggingface_cli download Comfy-Org/Wan_2.1_ComfyUI_repackaged `
  split_files/diffusion_models/wan2.1_t2v_1.3B_fp16.safetensors `
  split_files/text_encoders/umt5_xxl_fp8_e4m3fn_scaled.safetensors `
  split_files/vae/wan_2.1_vae.safetensors --local-dir "$AI\dl"
# 받은 뒤: $AI\dl\split_files\diffusion_models\..., text_encoders\..., vae\... → $Comfy\ComfyUI\models\ 해당 폴더로 복사
```
(`huggingface_hub` 버전에 따라 `python -m ...huggingface_cli`가 없을 수 있으면 `hf download` 또는 방법 A를 쓰세요.)

- 받고 남는 `downloads\.cache\`(메타데이터)는 지워도 됩니다.
- 모델 다운로드에는 약 10GB의 임시 공간이 더 필요할 수 있습니다(이동 후 해제).

### 2.3 공방 스크립트 배치와 경로 수정

`video-local` 폴더를 `$AI\video-local`에 복사하고, 다른 위치/PC에서 쓴다면 아래 값을 본인 경로로 바꿉니다(Python 파일은 실제 경로 문자열을 직접 적습니다).

| 파일 | 바꿀 값 |
|---|---|
| `video-gui.ps1` | `$root`, `$outDir`(=`$Out`), `$comfyRoot`(=`$Comfy`) |
| `run_wan.py` | `COMFY_ROOT`, `VIDEO_ROOT`, `OUT_DIR` |
| `download_models.py` | `COMFY_MODELS`(=`$Comfy\ComfyUI\models`), `DL_DIR`, `REPO`(기본값 그대로 가능) |
| `install.ps1` | `$root`, `$comfyRoot`, `$hfPy`(huggingface_hub가 있는 파이썬) |
| `make-shortcut.ps1` | `$root` 및 VBS 안의 스크립트 경로 |

`run_wan.py`는 `requests`만 있으면 되므로 ComfyUI 임베디드 파이썬(`$Comfy\python_embeded\python.exe`)이나 별도 venv 어느 쪽이든 됩니다. GUI는 `$Comfy\python_embeded\python.exe`로 `run_wan.py`를 실행합니다.

### 2.4 설치 스크립트 실행

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$AI\video-local\install.ps1"
```

| 단계 | 내용 |
|---|---|
| 1. 전제 조건 | `python_embeded\python.exe`, `ComfyUI\main.py`, 스크립트 4종(`run_wan.py`, `video-gui.ps1`, `make-shortcut.ps1`, `download_models.py`) 확인 |
| 2. 모델 확인·다운로드 | 3종이 없거나 최소 크기 미만이면 `download_models.py` 실행(`$hfPy` 사용, 약 9.8GB) |
| 3. 아이콘·VBS·바로가기 | `make-shortcut.ps1` 실행 → `.ico`, `video-gui.vbs`, 바탕화면 `ComfyUI 영상 공방.lnk` |
| 4. GUI SelfTest | GUI를 잠깐 띄웠다 닫아 정상 표시 확인 |

**다시 실행해도 안전**합니다(있는 모델은 건너뛰고, `settings.json`과 `$Out`은 건드리지 않음).

### 2.5 설치 검증

```powershell
# GUI 전체 흐름 1회: 서버 시작 → 미리보기 생성 → 저장 → 서버 종료 → 자동 닫기
powershell -NoProfile -ExecutionPolicy Bypass -STA -File "$AI\video-local\video-gui.ps1" `
  -TestRun -TestPreset preview -TestSeed 1 -TestPrompt "A paper boat floating on a calm lake at sunset, gentle ripples"
```
성공 기준: `$AI\video-local\logs\gui-selftest.json`에 `"ok": true`, `$Out`에 `gui_preview_*.mp4`와 `meta_gui_preview.json` 생성. 원 제작 PC(760M) 기준 약 156초가 걸렸으며, GPU에 따라 달라집니다.

---

## 3. 실행 방법

### 방법 A — 바탕화면 아이콘 (권장)
바탕화면 **"ComfyUI 영상 공방"** 더블클릭. 아이콘이 없으면 `make-shortcut.ps1` 또는 `install.ps1` 재실행.

### 방법 B — PowerShell 직접 실행
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -STA -File "$AI\video-local\video-gui.ps1"
```
(`-STA` 필수: WinForms 대화상자용. `video-gui.vbs`도 같은 옵션으로 실행합니다.)

### GUI 창을 닫으면
- GUI가 **직접 시작했던** ComfyUI 서버는 함께 종료됩니다(다른 python·LLM 서버는 건드리지 않음).
- 다른 곳에서 이미 실행 중이던 서버는 그대로 둡니다.
- 생성 중에 닫으면 확인 후 중지·정리합니다.

---

## 4. 기본 사용 순서

1. 아이콘 더블클릭 → 프롬프트가 기본 예시로 채워져 있음
2. **프롬프트**를 영어로 자세하게 수정(장면·움직임·조명·카메라·스타일)
3. **프리셋** 선택 — 기본 `표준`(832×480 · 3초 · 20스텝). 빠른 동작 확인은 `미리보기`(480×320 · 2초 · 8스텝, 화질 낮음)
4. **시드**는 비워 두면 랜덤, 같은 결과 재현은 숫자 고정
5. **[▶ 영상 만들기]** — 다른 AI 실행 여부·RAM 자동 점검, ComfyUI 서버가 꺼져 있으면 직접 시작
6. 진행 중에는 상태줄에 "생성 중... (N초 경과, 여유 RAM X GB)" 표시
7. 완료되면 기본 플레이어로 자동 열림(체크박스로 끌 수 있음) · 결과는 `$Out` · `[마지막 영상]`으로 다시 열기

---

## 5. 화면 구성

창 제목: `영상 공방 — Wan2.1 T2V 원클릭 제작` (780×552 고정 크기)

| 항목 | 위치 | 내용 |
|---|---|---|
| 프롬프트 | 상단 텍스트 상자 | 여러 줄 입력. **영어 권장** · 자세하고 구체적으로 |
| 프리셋 | 콤보박스 | `표준` / `미리보기` (6장) |
| 시드 | 입력칸 | 비우면 랜덤(0~2147483647) · 0 이상 정수 고정 가능 |
| 자동 열기 | 체크박스 | ☑ "완료되면 기본 플레이어로 영상 자동 열기" (기본 켜짐) |
| 진행률 | 막대 | 생성 중에는 흐르는 막대(Marquee), 완료/중지 시 멈춤 |
| ▶ 영상 만들기 | 초록 버튼 | 시작(생성 중 비활성) |
| ■ 중지 | 빨간 버튼 | ComfyUI에 interrupt 요청 + 워커 종료 + (직접 띄운) 서버 종료 |
| 결과 폴더 | 회색 버튼 | 탐색기로 `$Out` 열기 |
| 마지막 영상 | 회색 버튼 | `settings.json`의 `lastVideo` 파일을 기본 플레이어로 열기 |
| 경과 시간 | 오른쪽 | `0:00` 형식, 생성 중 실시간 갱신 |
| 상태줄 | 하단 | 대기 중 / 서버 시작 중 / 생성 중 / 완료 / 실패 / 중지됨 |

- **설정 자동 저장**: `[▶ 영상 만들기]`를 누를 때 프롬프트·프리셋·시드·자동 열기를 저장, 완료 시 마지막 영상 경로를 저장. 다음에 열면 복원
- `settings.json`이 없으면 기본값(예시 프롬프트 · 표준 프리셋 · 시드 랜덤 · 자동 열기 켜짐)으로 시작
- `[■ 중지]` 후에는 이미 저장된 영상만 `$Out`에 남습니다. 중간 프레임은 저장되지 않습니다

---

## 6. 프리셋과 성능

| 프리셋 | 해상도 | 프레임 / 길이 | 스텝 | 품질 |
|---|---|---|---|---|
| **표준** (기본) | 832×480 | 49프레임 / 3.06초 (16fps) | 20 | 양호 — 실사용 권장 |
| **미리보기** | 480×320 | 33프레임 / 2.06초 (16fps) | 8 | 낮음 — 가로 스트리밍·격자 아티팩트가 큼(동작 확인용) |

- **20스텝을 권장합니다.** 8스텝은 같은 프롬프트에서도 격자 무늬와 색 번짐이 심합니다.
- 832×480·49프레임·20스텝이 "품질과 시간의 현실적 최소선"입니다.
- GUI 생성 타임아웃은 **3600초(60분)**. 느린 PC에서는 해상도·프레임을 줄이거나 미리보기로 먼저 확인하세요.
- GUI가 넘기는 고정 파라미터: CFG **6.0**, ModelSamplingSD3 shift **8.0**, 샘플러 **uni_pc / simple**, fps **16**, 텍스트 인코더 **GPU(`device=default`)**, 네거티브는 Wan 공식 기본값(중국어).

### 원 제작 PC(760M iGPU · RAM 16GB) 실측 예시 — 참고용

| 실행 | 설정 | 결과 | 시간 |
|---|---|---|---|
| CLI 스모크(테스트용) | 480×320 · 33프레임 · 8스텝, 텍스트 인코더 CPU | H.264 MP4 | 621초(대부분 인코딩) |
| CLI 본 생성 | 832×480 · 49프레임 · 20스텝, GPU | H.264 MP4 0.69MB | 1320초 (22분) |
| GUI TestRun(미리보기) | 480×320 · 33프레임 · 8스텝, GPU | H.264 MP4 0.09MB | 156초 (2분 36초) |

- **다른 GPU에서는 시간이 크게 다릅니다.** NVIDIA 전용 GPU는 수 분 이내일 수 있고, CPU만 있으면 수십 분~수 시간이 걸릴 수 있습니다. 첫 실행 후 본인 PC의 실제 시간을 기록해 두세요.
- 텍스트 인코더를 CPU로 돌리면(CLI 기본값 `--clip-device cpu`) 대부분의 시간이 인코딩에 쓰입니다. CLI에서도 꼭 `--clip-device default`(GPU)를 지정하세요.
- 서버 시작은 첫 실행 시 수십 초(모델은 생성 시점에 로드). 완료/중지/창 닫기 때 GUI가 직접 띄운 서버는 자동 종료됩니다.

---

## 7. 프롬프트 작성 팁

- **영어**를 권장합니다. 짧은 명사 나열보다 **장면 + 움직임 + 분위기/조명 + 카메라 + 스타일**을 문장으로 구체적으로 쓰세요.
- 좋은 예:
  `A red fox walking through a snowy forest at dawn, soft golden light filtering through pine trees, gentle falling snow, cinematic slow tracking shot, photorealistic, detailed fur`
- 피해야 할 것: 너무 많은 사물/행동을 한 장면에 몰아넣기, 글자·자막 요구(텍스트 렌더링 품질이 낮음), 3초 안에 끝나지 않을 복잡한 서사
- 길이(프레임 수)는 GUI 프리셋에 고정(표준 49프레임 = 3.06초). 더 길게/다르게 하려면 11장 CLI를 쓰세요.
- 네거티브 프롬프트는 GUI에 노출되어 있지 않으며 Wan 공식 기본값이 자동 적용됩니다. 바꾸려면 CLI `--negative`.

---

## 8. ComfyUI 서버 관리

| 상황 | 동작 |
|---|---|
| 서버가 꺼져 있을 때 생성 | GUI가 자동으로 시작(최대 180초 대기). 로그: `logs\gui-comfyui.out.log` / `gui-comfyui.err.log` |
| 서버가 이미 실행 중 | 그대로 재사용. 종료 시에도 **GUI는 그 서버를 끄지 않음**(다른 프로그램이 띄운 ComfyUI 보호) |
| GUI가 서버를 띄운 경우 | 완료 · `[■ 중지]` · 창 닫기 때 포트 8188의 서버 프로세스를 자동 종료 |
| 다른 프로그램이 8188 사용 중 | "8188 포트가 열려 있지만 ComfyUI가 응답하지 않습니다" → 해당 프로그램 종료 후 재시도 |
| 생성 중 **[■ 중지]** | `POST /interrupt` → 워커 프로세스 종료 → (직접 띄운) 서버 종료 |
| 생성 타임아웃 | 워커가 3600초 후 자동 중단(interrupt 요청) → GUI는 실패로 표시 |

- ComfyUI는 포트 8188을 쓰는 **그림 공방**과 같은 서버입니다. 그림 공방 서버가 이미 떠 있으면 영상 공방이 재사용하고, 그림 공방 GUI가 띄운 서버라면 영상 공방은 끄지 않습니다. 반대도 마찬가지입니다.
- 서버만 수동으로 끄려면:
  `Get-NetTCPConnection -LocalPort 8188 -State Listen | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }`
  (ComfyUI `main.py` 프로세스만 종료. 다른 python은 건드리지 않습니다.)

---

## 9. 다른 AI 프로그램과 동시 실행 금지

로컬 AI 도구들은 RAM/VRAM을 크게 씁니다. 영상 생성(모델 9.83GB + 램)과 다른 로컬 AI(LLM 서버, ACE Music, TTS 등)를 동시에 올리면 메모리 부족으로 실패합니다. **RAM 8GB PC는 특히 엄격히** 지키세요.

GUI는 **[▶ 영상 만들기]**를 누를 때 자동으로 점검합니다.

| 점검 | 차단 조건 | 메시지 예 |
|---|---|---|
| 실행 중 프로세스 | `llama-server`, `acemusic`, `qwen-tts-demo` | "다른 AI 프로그램이 실행 중입니다: ..." |
| 포트 점유 | 8000(TTS 웹 데모), 8895(llama 서버), 23765~23784(ACE Music) | "다른 AI 프로그램이 실행 중입니다: ..." |
| 여유 RAM | 4.0GB 미만 | "여유 RAM 이 X GB 뿐입니다 ... (권장: 6 GB 이상)" |

- **생성 전에**: 다른 로컬 AI를 모두 종료하고 RAM 여유를 6GB 이상(가능하면 그 이상)으로 두세요.
- 영상 생성이 끝나고 GUI가 서버를 내린 뒤에 다른 AI를 켜세요.
- 메모리 부족 시 `unspecified launch failure` / `hipErrorLaunchFailure`(AMD) 또는 CUDA OOM 같은 GPU 드라이버 오류가 납니다.

---

## 10. 출력과 로그

### 영상 저장소: `$Out` (예: `D:\AI\output`)

그림·TTS·ACE Music과 함께 쓰는 **통합 출력 폴더**입니다. `[결과 폴더]` 버튼과 GUI 하단 "출력:" 표시도 이 경로를 가리킵니다.

| 파일 | 내용 |
|---|---|
| `gui_standard_YYYYMMDD-HHMMSS.mp4` | GUI 표준 프리셋 결과 (H.264 MP4, 832×480, 16fps) |
| `gui_preview_YYYYMMDD-HHMMSS.mp4` | GUI 미리보기 프리셋 결과 (480×320, 16fps) |
| `<tag>_YYYYMMDD-HHMMSS.mp4` | CLI `run_wan.py` 결과 |
| `meta_<tag>.json` | 그 태그의 마지막 실행 메타: 프롬프트·크기·길이·스텝·cfg·shift·샘플러·시드·fps·elapsed_s·파일 경로·완료 시각. **같은 태그는 덮어씀**(영상 파일은 남음) |

- GUI는 완료 시 `$Out\meta_gui_<preset>.json`의 `files[0]`(또는 워커 로그의 `saved ...` 줄)을 확인해 성공을 판정합니다.

### 로그: `$AI\video-local\logs\`

| 파일 | 내용 |
|---|---|
| `wan-run.log` | `run_wan.py` 누적 실행 로그(서버 상태·제출·30초 진행·완료·저장) |
| `last-workflow.json` | 마지막으로 제출한 ComfyUI 그래프(디버깅용) |
| `gui-worker.out.log` / `gui-worker.err.log` | GUI가 실행한 워커의 콘솔 출력/오류(매 생성마다 새로 씀) |
| `gui-comfyui.out.log` / `gui-comfyui.err.log` | GUI가 직접 시작한 ComfyUI 서버 로그(누적) |
| `gui-prompt.txt` | GUI가 워커에 넘긴 프롬프트 원문 |
| `gui-selftest.json` | `-TestRun` 검증 결과 (ok·elapsed_s·file·preset·prompt·error) |
| `download.log` | 모델 다운로드 기록(있다면) |

- `settings.json` — 매 생성 시작·완료 시 자동 저장(`prompt`, `preset`, `seed`, `autoOpen`, `lastVideo`)

---

## 11. CLI 사용 (`run_wan.py`)

GUI 없이 직접 생성할 때 씁니다(검증·자동화·다른 해상도/길이 실험용).

```powershell
$py = "$Comfy\python_embeded\python.exe"     # requests 가 있으면 아무 파이썬이나 가능
& $py "$AI\video-local\run_wan.py" `
  --prompt "A red fox walking through a snowy forest at dawn, soft golden light, gentle falling snow, cinematic" `
  --width 832 --height 480 --length 49 --steps 20 --cfg 6.0 --shift 8.0 `
  --sampler uni_pc --scheduler simple --seed 20261226 --fps 16 `
  --clip-device default --tag wan21_fox --stop-server
```
(ComfyUI 임베디드 파이썬에 `requests`가 없으면 `& $py -m pip install requests` 또는 별도 venv를 쓰세요. 원 제작 PC에서는 `requests`가 있는 TTS venv 파이썬을 썼습니다.)

| 옵션 | 기본값 | 설명 |
|---|---|---|
| `--prompt` | (빈 값) | 영어 프롬프트. `--prompt-file`과 둘 중 하나 필수 |
| `--prompt-file` | (없음) | UTF-8 텍스트 파일에서 프롬프트 읽기(긴 한글/따옴표 문제 회피, GUI가 사용) |
| `--negative` | Wan 공식 중국어 기본값 | 네거티브 프롬프트 |
| `--width` / `--height` | 832 / 480 | 16의 배수 권장. 클수록 느리고 메모리↑ |
| `--length` | 49 | 프레임 수. Wan2.1은 `4n+1`(17, 33, 49, 65 …). 49 = 3.06초@16fps |
| `--steps` | 20 | 20 권장. 8은 미리보기용(아티팩트) |
| `--cfg` | 6.0 | Classifier-free guidance |
| `--shift` | 8.0 | ModelSamplingSD3 shift |
| `--sampler` / `--scheduler` | uni_pc / simple | KSampler 설정 |
| `--seed` | 20261226 | 정수 고정 |
| `--fps` | 16 | 출력 영상 fps(Wan2.1 기본 16) |
| `--clip-device` | `cpu` | **`default` = GPU**(빠름). 기본값 cpu는 느리므로 꼭 `--clip-device default` 지정(GUI는 항상 지정) |
| `--timeout` | 3600 | 대기 타임아웃(초). 초과 시 `/interrupt` 요청 후 종료코드 3 |
| `--tag` | `wan21_t2v` | 출력 파일 접두사 · `meta_<tag>.json` 이름 |
| `--stop-server` | 꺼짐 | 이 실행이 서버를 **자동 시작한 경우에만** 끝날 때 종료. 이미 떠 있던 서버는 유지 |
| `--dry-run` | 꺼짐 | 그래프만 `logs\last-workflow.json`에 쓰고 종료 |

**동작 순서**: `/system_stats`로 서버 확인 → 없으면 ComfyUI 시작(최대 180초 대기) → `/prompt` 제출(`client_id=video-local`) → 5초마다 `/history` 폴링(30초마다 진행 로그) → 성공 시 `/view`로 `$Out\<tag>_<시각>.mp4` 저장 + `meta_<tag>.json` 기록. 종료코드 0=성공, 2=프롬프트 거부, 3=타임아웃, 4=출력 없음.

**워크플로 그래프**: `UNETLoader(wan2.1_t2v_1.3B_fp16, default)` → `ModelSamplingSD3(shift)` → `KSampler` / `CLIPLoader(umt5_xxl_fp8_e4m3fn_scaled, type=wan)` → `CLIPTextEncode`(pos/neg) / `EmptyHunyuanLatentVideo(832×480×49)` → `KSampler` → `VAEDecode(wan_2.1_vae)` → `CreateVideo(fps 16)` → `SaveVideo(format=mp4, codec=auto)`.

---

## 12. 트러블슈팅

| 증상 | 조치 |
|---|---|
| 아이콘을 눌러도 창이 안 뜸 | ① `800A0408 유효하지 않은 문자입니다` 창 → `video-gui.vbs`가 BOM으로 저장됨 → `make-shortcut.ps1` 재실행. ② 오류 창도 없으면 이미 실행 중(뮤텍스)일 수 있음 → `Get-Process powershell \| Where-Object { $_.MainWindowTitle -like '*영상 공방*' }`로 확인. ③ PowerShell로 `-File video-gui.ps1` 직접 실행해 오류 확인 |
| 바로가기가 엉뚱한 것을 엶 | 바로가기 대상 확인: `(New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Desktop'))\ComfyUI 영상 공방.lnk")` → `TargetPath`=`wscript.exe`, `Arguments`가 `video-gui.vbs`를 가리켜야 함. 다르면 `make-shortcut.ps1` 재실행 |
| "다른 AI 프로그램이 실행 중입니다: ..." | 표시된 프로그램(llama-server / ACE Music / TTS 데모)을 종료 후 재시도 |
| "여유 RAM 이 X GB 뿐입니다" | 다른 프로그램 종료 후 재시도(4GB 미만 차단, 6GB 이상 권장) |
| "ComfyUI 서버를 시작하지 못했습니다" / "180초 안에 시작되지 않았습니다" | `logs\gui-comfyui.err.log` 확인. RAM 부족, 8188 점유, ComfyUI 폴더/파이썬 경로 오류, 서버 인자 오류(`--use-ck-attention`)가 흔한 원인 |
| "8188 포트가 열려 있지만 ComfyUI가 응답하지 않습니다" | 다른 ComfyUI(그림 공방 포함) 또는 좀비 python이 8188 점유. 종료 후 재시도 |
| "영상 생성에 실패했습니다 (exit=...)" | 메시지에 마지막 오류 6줄이 표시됨. `logs\gui-worker.out.log`·`gui-worker.err.log`, `logs\wan-run.log` 확인 |
| 워커 실행 즉시 `ModuleNotFoundError: requests` | `run_wan.py`를 실행하는 파이썬에 `requests` 설치(`& $python -m pip install requests`) 또는 `video-gui.ps1`의 파이썬 경로를 `requests`가 있는 파이썬으로 변경 |
| 모델 파일 없음/손상 | `install.ps1` 재실행 → 없거나 작은 파일만 다시 받음. 모델 3종 위치·이름을 2.2장과 대조 |
| 생성이 멈춘 것처럼 보임 | 정상: 서버 로그에 진행률이 찍히고 GUI는 30초마다 상태를 갱신. 원 제작 PC에서 표준 22분·미리보기 2~3분 소요. 60분 초과 시 자동 중단. `[■ 중지]`로 언제든 중단 가능 |
| 화질이 나쁘고 격자 무늬가 보임 | 미리보기(8스텝)의 한계. **표준(20스텝)** 사용 |
| 시드 오류 메시지 | "시드는 0 이상의 정수이거나 비워 두세요." — 숫자만 입력하거나 비우기 |
| 완료 후 GUI를 닫았는데 8188 포트가 남음 | GUI가 직접 띄운 서버는 자동 종료됩니다. 다른 곳(그림 공방 등)에서 띄운 서버라면 의도적으로 유지. 필요 시 8장의 수동 종료 명령 |
| 결과 영상이 안 보임 | `$Out`에서 `gui_<preset>_*.mp4` 확인. `[결과 폴더]` 버튼 또는 `[마지막 영상]` |
| GUI가 한국어를 깨뜨림/파싱 오류 | `video-gui.ps1` 등 ps1 파일이 UTF-8 **BOM**인지 확인(공통 안내 7장) |

---

## 13. CLI 테스트 (자동화/개발용)

```powershell
# GUI 창이 정상 열리는지 (1.5초 뒤 자동 닫기)
powershell -NoProfile -ExecutionPolicy Bypass -STA -File "$AI\video-local\video-gui.ps1" -SelfTest -SelfTestMs 1500

# GUI 전체 흐름 1회 테스트 (서버 시작 → 생성 → 저장 → 서버 종료 → 자동 닫기, 결과: logs\gui-selftest.json)
powershell -NoProfile -ExecutionPolicy Bypass -STA -File "$AI\video-local\video-gui.ps1" `
  -TestRun -TestPreset preview -TestSeed 1 -TestPrompt "A paper boat floating on a calm lake at sunset, gentle ripples"

# 워커 단독 (서버가 꺼져 있으면 자동 시작, --stop-server 로 그 서버만 종료)
& "$Comfy\python_embeded\python.exe" "$AI\video-local\run_wan.py" `
  --prompt "A red fox walking through a snowy forest at dawn" --width 832 --height 480 --length 49 --steps 20 `
  --seed 20261226 --clip-device default --tag wan21_cli --stop-server

# 모델 설치만 다시 확인/복구
& $hfPy "$AI\video-local\download_models.py"
```
`-TestRun` 옵션: `-TestPreset`(standard/preview), `-TestPrompt`, `-TestSeed`, `-SelfTestMs`. 테스트 모드에서는 자동 열기 체크를 끄고 `settings.json`을 저장하지 않습니다. 결과 `logs\gui-selftest.json`의 `ok`·`elapsed_s`·`file`을 확인하세요.

---

## 14. 파일 목록

```
$AI\video-local\
├── video-gui.ps1        GUI 본체 (WinForms, UTF-8 BOM)
├── video-gui.vbs        콘솔 없이 GUI를 띄우는 래퍼 (BOM 없는 ASCII, make-shortcut.ps1이 생성)
├── video-local.ico      GUI/아이콘용 아이콘
├── run_wan.py           워커: ComfyUI 서버 확인/시작 + Wan2.1 T2V 제출 + MP4 저장
├── download_models.py   모델 3종 다운로드·설치 (재실행 안전)
├── make-shortcut.ps1    아이콘 + VBS + 바탕화면 바로가기 생성
├── install.ps1          설치/복구 스크립트
├── settings.json        GUI 설정 (첫 생성 때 생성, 자동 저장)
├── logs\                실행/서버/워커/테스트 로그
└── downloads\           다운로드 임시 폴더 (모델 이동 후 .cache만 남음, 삭제 가능)

$Out\                    생성된 MP4 + 메타 JSON (통합 출력 폴더 — 그림·TTS·ACE Music과 공통)

$Comfy\ComfyUI\models\
├── diffusion_models\wan2.1_t2v_1.3B_fp16.safetensors
├── text_encoders\umt5_xxl_fp8_e4m3fn_scaled.safetensors
└── vae\wan_2.1_vae.safetensors
```

---

## 15. 다른 PC로 옮길 때 체크리스트

- [ ] `$Comfy`에 ComfyUI 0.49+ 설치(그림 공방과 공용), GPU용 PyTorch로 서버 정상 기동 확인
- [ ] 모델 3종을 `$Comfy\ComfyUI\models\` 아래 정확한 이름·위치로 배치
- [ ] `video-gui.ps1`·`run_wan.py`·`download_models.py`·`install.ps1`·`make-shortcut.ps1`의 경로 변수 수정(2.3장, 공통 안내 8.2)
- [ ] `$hfPy`(huggingface_hub가 있는 파이썬)와 워커용 파이썬(`requests` 포함) 확인
- [ ] `.ps1`은 UTF-8 BOM, `.vbs`는 BOM 없는 ASCII (`make-shortcut.ps1` 재실행)
- [ ] NVIDIA에서 서버 시작 인자 오류가 나면 `--use-ck-attention` 제거
- [ ] `install.ps1` → `-TestRun -TestPreset preview`로 `$Out`에 MP4가 생기는지 확인. 첫 실행 시간을 기록
- [ ] `$Out`이 다른 도구와 같은 폴더인지 확인

---

## 16. 운영 체크리스트

- [ ] 생성 전: 다른 로컬 AI 종료, RAM 여유 6GB 이상
- [ ] 평소에는 `표준` 프리셋, 빠른 동작 확인만 `미리보기`
- [ ] 완료 후 GUI가 띄운 ComfyUI 서버가 종료됐는지 확인 → 그 다음 다른 AI 실행
- [ ] `$Out`이 커지면 오래된 MP4는 정리 (3초 영상 1개 약 0.7MB 수준)
- [ ] GUI/워커 스크립트를 고친 뒤에는 `-SelfTest`와 `-TestRun -TestPreset preview`로 검증

---

## 17. 변경 이력

| 날짜 | 내용 |
|---|---|
| 2026-12-26 | 범용판 1.0 최초 작성 — 원 제작 PC 지시서(2026-12-26 작성: 설치·실측·GUI 버그 수정·출력 통합 반영)를 특정 PC 값 없이 재구성. 하드웨어별 요구 사항·검증 상태, ComfyUI/모델 설치, Python 환경 선택, 경로 수정 표 추가 |

*원 제작 PC의 실측 기록과 상세 변경 이력은 상위 폴더의 `영상 공방 지시서.md`(이 PC 기준판)에 있습니다.*
