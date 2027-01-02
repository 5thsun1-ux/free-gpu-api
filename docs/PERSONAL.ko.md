# 개인용 vs 배포용 — 두 버전 분리 유지

**한국어** | [English](PERSONAL.md)

이 저장소는 **배포용** 버전으로 GitHub에 올린다. 딥시크 웹 채팅 우회
(`ds-free-api`, `deepseek-web` 업스트림, 18081 서버)는 **없다** — 무료 API가
충분하고, 우회는 약관·차단 위험이 있기 때문이다.

**개인용** 버전은 형제 작업본 `../free-gpu-tool/`에 있다(git 저장소가 아니며,
절대 push하지 않는다). 배포용 + 딥시크 웹 우회 오버레이 하나가 더해진 형태다.

## 동기화 방법

1. **이 저장소**에서 수정·커밋한다(배포용).
2. 저장소 루트에서 `python tools\sync_personal.py`를 실행한다. 다섯 파일
   (`pool_config.json`, `pool_dashboard.py`, `api_buttons.py`,
   `free_api_hub.py`, `pool_gateway.py`)을 `../free-gpu-tool/`로 복사한 뒤
   `../free-gpu-tool/personal-deepseek-web.patch`(개인 오버레이)를 적용하고,
   개인용에는 `deepseek-web`이 있고 배포용에는 없는지 검증한다.
3. 배포용 변경 후 패치가 안 맞으면, 배포용 HEAD와 개인 기준 커밋
   `d927915` 사이 diff로 패치를 다시 만든다:

   ```powershell
   git diff <배포용-HEAD> d927915 -- tools/pool_config.json `
       tools/pool_dashboard.py tools/api_buttons.py tools/free_api_hub.py `
       tools/pool_gateway.py > ..\free-gpu-tool\personal-deepseek-web.patch
   ```

   (바이트 그대로 저장할 것 — PowerShell `>`는 UTF-16으로 쓴다. Python으로
   `git show`/`git diff` 출력을 쓰면 된다.)

## 규칙

- `../free-gpu-tool/`에서 이 저장소로 파일을 되돌려 복사하지 않는다.
- `../free-gpu-tool/`에서 `git push`하지 않는다(git 저장소가 아닌 것이 설계다).
- 개인 오버레이 패치 파일 자체는 로컬 전용이며 커밋하지 않는다.
