# 설치 프로그램 — `tools/installer.py`

**[English](INSTALLER.md)** | 한국어

Tkinter GUI 설치 프로그램입니다. 6개 카테고리 중 원하는 것만 골라 설치하고,
무료 API는 그중 어떤 것인지까지 골라 설치합니다. 자동화 가능한 것은 자동으로,
나머지는 **OpenCode + DeepSeek용 작업 파일**로 만듭니다.

| # | 카테고리 | 자동화 | OpenCode + DeepSeek에게 |
|---|---|---|---|
| 1 | 무료 API | venv + `kaggle` CLI; 키 파일이 있으면 Gemini 제공자 연결; Kaggle/Colab 상태 확인 | 키 발급(Gemini/EXAONE/DeepSeek), `kaggle.json`, Colab OAuth, 커널 푸시, 제공자 연결 |
| 2 | 로컬 언어모델 | GPU 탐지, 폴더 생성 | `local-ai/LOCAL_AI_AGENT_GUIDE.ko.md`대로 엔진 선택(Basalt/Strata/llama.cpp) |
| 3 | 로컬 그림모델 | ComfyUI `git clone` | Anima 1.1 / MOSS SFT 모델·LoRA (`universal-guides/image-studio.md`) |
| 4 | 로컬 영상모델 | (ComfyUI 클론 공유) | Wan2.1-T2V-1.3B + umt5-xxl fp8 + VAE (`universal-guides/video-studio.md`) |
| 5 | 로컬 음성모델 | venv + `pip install qwen-tts` | Qwen3-TTS 모델 다운로드·음성 검증 (`universal-guides/tts.md`) |
| 6 | 로컬 음악모델 | 폴더 생성 | ACE Music V1 Flash 설치 (`universal-guides/ace-music.md`) |

OpenCode 자체도 `npm`이 있으면 자동 설치를 시도합니다(`npm install -g opencode-ai`);
실패하면 작업 파일 `00-opencode`로 남깁니다.

## 실행

```powershell
python -m venv .venv
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe tools\installer.py
```

바탕화면 아이콘:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\make_installer_icon.ps1
```

## 출력

- `install-tasks\NN-*.md` — 자동화 안 되는 항목마다 한국어 프롬프트 1개.
- `install-tasks\run_with_deepseek.ps1` — OpenCode를 열고 프롬프트를 하나씩 로드.

## DeepSeek 웹 채팅 API 우회 안내

DeepSeek를 선택하면 설치 시작 시 아래 안내가 뜹니다:

> 웹 채팅을 API처럼 우회 접속하는 방식은 차단될 수 있습니다.
> 평소 쓰는 계정이 아니라, **API 우회 전용으로 만든 계정**을 사용하세요.
> 전용 계정도 차단될 수 있으니, API 키가 있다면 DeepSeek 공식 API를 우선 사용하세요.
