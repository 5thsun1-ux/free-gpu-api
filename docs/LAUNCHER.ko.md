# 버튼 런처 — `tools/api_buttons.py`

**[English](LAUNCHER.md)** | 한국어

터미널 없이 Tkinter GUI로, 우선순위 1→6 중 하나씩 연결하는 런처입니다.
각 소스는 이름 옆에 버튼이 있고, 이름을 누르면 아래로 패널이 펼쳐집니다.

| # | 소스 | 패널 |
|---|---|---|
| 1 | 제미나이 (무료) | 키 발급 링크, API 주소 / 모델 / API 키, **저장**, **연결 테스트**, **모델 목록**, **모델 연결 체크**, 확인된 모델 버튼 |
| 2 | 엑사원 (무료) | 문서 링크, API 주소 / 모델(`k-exaone_v2.5`) / API 키, **저장**, **연결 테스트** |
| 3 | Kaggle (무료 GPU) | 쿼터, 커널 상태, **연결 신청**, 커널 URL → 커널 추출, **엔진·모델 업로드**, API 주소 / 키 출력(보기·숨기기·복사) |
| 4 | Colab (무료 GPU) | 세션 상태·남은 시간, **연결 신청**, **엔진·모델 업로드**, API 주소 / 키 출력 |
| 5 | DeepSeek | **채팅 연결**(브라우저), 모델 선택, API 키 저장 / 테스트 / 출력, 웹 접속 확인, 차단 안내 |
| 6 | 로컬 AI | 엔진 선택(OpenCode 설정의 로컬 제공자) → 모델 버튼 그리드. 한 번에 하나만, 이전 엔진은 포트 PID로 자동 종료 |

키는 OpenCode 설정에서 참조하는 파일(`~/.config/opencode/<name>.key`)로만 저장하며, 커밋하지 않습니다.

## 실행

저장소 루트에서 (Windows):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe tools\api_buttons.py
```

의존성: 같은 폴더의 `tools/free_api_hub.py`, `tools/setup_gemini_provider.py`,
Kaggle 런너 `kernels/kaggle-strata-qwen4/`, Colab 런너 `colab/`. 런처는
로컬 작업 트리(`serve-strata/` / `serve-strata-colab/`)와 이 저장소
(`kernels/` / `colab/`) 두 레이아웃을 모두 찾습니다.

## 바탕화면 아이콘

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\make_api_buttons_icon.ps1
```

`~/Desktop/api-buttons.lnk`를 만듭니다(`pythonw.exe`라 콘솔 창 없이 GUI만 뜹니다).

## 다른 런처

- `tools/free_api_hub.py` — 상세 패일오버 GUI(1–6 섹션, 프로브, 자동 새로고침, `local-ai` 제7장 로컬 원클릭 런처).
- `tools/launch_all.py` (+ `tools/launch-all.ps1`) — 1→6을 한 번에 실행: 제미나이 → 엑사원 → Kaggle → Colab → DeepSeek → 로컬.
  옵션: `--skip-kaggle --skip-colab --skip-local --kaggle-wait 60 --colab-wait 15 --local-provider <이름> --no-browser`.
