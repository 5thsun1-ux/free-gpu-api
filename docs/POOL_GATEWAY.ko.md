# Pool Gateway — 무료 API + 임대 GPU/TPU 멀티 에이전트

`tools/pool_gateway.py` + `tools/pool_dashboard.py` + `tools/pool_config.json`

저성능 PC에서도 **무료 API를 로컬 AI처럼** 쓰는 목적의 프로그램이다. OpenCode가
보는 안정적인 가상 모델(`pool/orchestrator`, `pool/worker`, `pool/verifier`,
`pool/quick`, `pool/burst`) 뒤에 Gemini 무료 티어 · 로컬 모델 · Kaggle/TPU/Colab
임대 GPU · DeepSeek 웹을 두고, 쿼터·장애·터널 회전에 따라 순위대로 내려간다.

## 빠른 시작

```powershell
cd tools
python pool_gateway.py install-opencode   # pool 프로바이더 + pool-* 에이전트 등록
python pool_gateway.py check              # GET /models 도달성 (쿼터 미사용)
python pool_gateway.py serve              # http://127.0.0.1:8095/v1
python pool_gateway.py status             # 체인별 active/쿼터/쿨다운
python pool_gateway.py probe              # 실제 호출 1회씩 (쿼터 사용)
```

GUI는 바탕화면 바로가기 **AI 풀 컨트롤.lnk** (`pythonw.exe pool_dashboard.py`).
바로가기 재생성:

```powershell
python -c "import pool_dashboard; pool_dashboard.make_desktop_shortcut()"
```

OpenCode에서: `/agent pool-orchestrator` (전체 큐) 또는 모델 `pool/quick`
(단발 질의응답). `pool-worker` / `pool-verifier`는 오케스트레이터가 띄우는
서브에이전트다.

## 라우트

| 라우트 | 체인 |
|---|---|
| `orchestrator` | Flash-Lite 4종(500 RPD씩) → Groq 3종 → NVIDIA NIM 3종 → OpenRouter 2종 → Cloudflare 2종 → Flash 10종(20 RPD씩, 어려운 계획 폴백) |
| `worker` | Flash-Lite 4종 → Gemma 31B → Gemma 26B → Groq / NVIDIA NIM / OpenRouter / Cloudflare → Kaggle GPU → Kaggle TPU → Colab → 로컬 → DeepSeek 웹 |
| `verifier` | Flash-Lite 4종 → Gemma 31B → Gemma 26B → Groq / NVIDIA NIM / OpenRouter / Cloudflare → Kaggle GPU → Kaggle TPU → Colab → 로컬 → DeepSeek 웹 |
| `quick` | Flash-Lite 4종만 (단발, 서브에이전트 없음) |
| `burst` | Kaggle GPU → Kaggle TPU → Colab → DeepSeek 웹 |

- 일일 카운터는 **태평양 자정(한국시간 17:00)** 리셋. 모델별 RPM/TPM/RPD를
  `pool_config.json`에 적고 게이트웨이가 간격·분당 토큰·일일 한도를 추적한다.
- 429 → `Retry-After`/`retry in`만큼 대기, 5xx·타임아웃 → 30초부터 점증
  쿨다운, 404 → 60분. 실패 시 즉시 다음 순위로 넘어간다.
- 로컬 업스트림은 30초, 클라우드는 5분마다 헬스 체크.
- `fromProvider` 업스트림(Kaggle/Colab/로컬/DeepSeek 웹)은 `baseURL`·`apiKey`를
  `~/.config/opencode/opencode.json`에서 매 요청 시 읽는다. 터널이 바뀌면
  `update_opencode_provider.py` 등으로 `opencode.json`만 갱신하면 되고,
  `pool_config.json`에는 비밀키를 저장하지 않는다.
- `gemini-decision-1/2`는 모델 목록에는 뜨지만 v1alpha/v1/v1beta
  `generateContent`와 OpenAI 채팅 모두 404라 채팅 라우트에서 제외했다.
  `gemini-transcribe-1`은 오디오 전용이라 별도 툴 엔드포인트가 필요하다.

## GUI (pool_dashboard.py)

- 상단: IP(`127.0.0.1` / `0.0.0.0` / LAN IP) · 포트 · ▶ 가동(게이트웨이 +
  OpenCode 등록) · ■ 정지 · OpenCode 등록 · 새로고침 · **60초 자동 새로고침
  (무인 작업용)** — 기본 꺼짐. 켜면 모든 API가 연결 확인될 때 핑을 멈추고,
  연결이 끊기면 팝업으로 사용자 확인 후에만 재확인한다.
- 1 오케스트레이션: Flash-Lite / Flash / 로컬 / DeepSeek(오픈코드)
- 2 워커: 판정 / 언어 모델 4계층(Gemma → 임대 → 로컬 → DeepSeek) / 미디어
  (전사 포함)
- 3 독립 검증 / 심판 체인: Flash-Lite(소진 시 31b/26b) → 임대 → DeepSeek → 로컬
- 4 하단 접속: Kaggle GPU · Colab · DeepSeek 웹 · TPU 카드. 각 카드의
  **접속 버튼은 토글**이다(1회 = 접속, 2회 = 접속 해제). 모드 선택:
  **언어 모델 / 미디어 모델**. 미디어 모드는 저장소 `universal-guides` 방식대로
  ComfyUI + 모델 다운로드 + 터널로 세팅한다.
- **3중 동시 큐**: Kaggle GPU + Colab + TPU를 동시에 신청하고, 맨 처음
  접속된 것만 남기고 나머지는 종료한다.

## 측정 결과 (2027-01-02)

- 오케스트레이션 → 워커 → 검증 세트(17 × 24): 전체 **98.2초** (Flash 우선,
  오케스트레이터 프리뷰 모델 병목: 12.3초 + 72.8초).
- Flash-Lite 우선으로 뒤집은 뒤 같은 세트: **3.1초** (오케스트레이터 1.8s,
  워커 0.7s, 검증 0.6s), 비용 0원.
- 결론: 가벼운 질의응답은 `pool/quick` 단독, 계획·검증·대량이 필요할 때만
  풀 오케스트레이션.

## 런타임 산출물 (커밋 금지)

`pool_state.json`, `pool-gateway.log`, `pool-gateway.out`, `pool-gateway.err`,
`ds-free-api.log`, `kernel-push/`, `pool-dashboard-shortcut.ps1`는 `.gitignore`에 있다.
