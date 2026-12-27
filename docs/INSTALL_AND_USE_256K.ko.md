# 설치 & 사용 — Kaggle + Google Colab에서 Strata 256K (OpenCode + API)

[English](INSTALL_AND_USE_256K.md) | **한국어**

처음 설치부터: **Strata** 엔진으로 Google 무료 GPU에서 **256K 컨텍스트** 모델을 서빙하고,
**OpenCode** 또는 어떤 **OpenAI 호환 API** 클라이언트에서든 사용하는 전체 지시서입니다. 검증된 두 경로:

| 경로 | 무료 하드웨어 (2026-12-26) | 모델 | 컨텍스트 | 실측 |
|---|---|---|---|---|
| **Kaggle** | Tesla T4 15 GiB VRAM 2장, RAM 약 29GB (**1장만** 사용) | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | **256K** | 32K 기준선 **약 68 tok/s**; 256K 커널은 무료 T4 대기열로 75분+ QUEUED, 벤치 대기 중 |
| **Colab** | Tesla T4 15 GiB VRAM, **RAM 12 GiB** | Inkling-2-Mini `SQ-10` | **256K** | **20.37–20.58 tok/s**, TTFT 약 1초, 43,265 토큰 회상 OK |

> 문제 해결·메모리 계획 상세: [`SETUP_256K.ko.md`](SETUP_256K.ko.md) / [`SETUP_256K.md`](SETUP_256K.md). Kaggle 기본 지시서: [`../README.ko.md`](../README.ko.md).
>
> **하나씩 단독으로:** GPU 세션/벤치는 한 번에 하나만. Colab을 시작하기 전에 Kaggle 커널을 내리고, 그 반대로도 마찬가지입니다.

---

## 0. 무엇을 얻게 되는가

```
[내 PC]                          [무료 GPU 워커]                 [인터넷]
Python venv + kaggle CLI  push    Kaggle 커널 / Colab 런타임      Cloudflare quick tunnel
~/.kaggle/kaggle.json ─────────▶  ├ Strata Terminal (sudo 불필요) ─▶ https://<random>.trycloudflare.com
google-colab-cli OAuth        ──▶  ├ strata launch --context 256k
OpenCode (~/.config/opencode) ◀──┤  └ /v1/models, /v1/chat/completions (Bearer 키)
  kaggle-qwen4 / colab-inkling
```

- 모든 요청에 `Authorization: Bearer <API_KEY>` 필요 (Strata `--new-key`).
- 터널 URL **과** 키는 재시작마다 바뀝니다 — 매번 로그에서 새로 읽으세요.
- 항상 `"stream": true`로 테스트하세요 (Cloudflare quick tunnel은 비스트리밍 요청을 약 100초 유휴 시 끊습니다).

---

## 1. Google 무료 하드웨어에 맞는 모델 선정 근거

Google 무료 요금제는 현재 **Tesla T4**(VRAM 15 GiB)를 제공합니다. 두 플랫폼의 차이는 주로 호스트 RAM이라 모델이 갈립니다.

| | Colab 무료 | Kaggle 무료 |
|---|---|---|
| VRAM | T4 15 GiB | T4 15 GiB 2장 (커널은 **1장만**) |
| RAM | **12 GiB** | **약 29GB** |
| 디스크 | 약 113 GB | 넉넉함 |

Strata 자체 플래너(Terminal 0.1.95, `strata_control/inkling_fit.py`, `qwen4_fit.py`) 기준:

- **Inkling-2-Mini `SQ-10`** (`.strata` 10.47GB, 전문가 100% VRAM) → Colab에 적합:
  256K에서 전역 KV 풀 **4.295 GB(FP8)**를 호스트 RAM 오프로드(`--kv-offload auto`, 4.29 GiB 고정); 플래너 판정 `fits: True, refuse: False`.
  실측: GPU 12,999 MiB / 15,360 MiB, 호스트 RAM 가용 10,076 MiB.
- **Qwen4-35B-A3B `GSQ-RCO-IQ2_S`** (다운로드 약 36GB, VRAM+RAM 하이브리드, VRAM 최소 14 GiB) → Kaggle에 적합:
  256K에서 KV/상태 **2.949 GiB**(int8); 엔진은 VRAM에 32,768 토큰 윈도우(0.693 GiB)를 유지하고 **2.578 GiB**를 호스트 RAM으로 오프로드(`kv_spill_plan` → `hot_expert_floor`). Colab 12 GiB RAM에서는 빠듯합니다.
- **Qwen3.8-Flash-Next `Q2_0`**는 RAM 48GB/arena 34GB 권장 → **무료 요정에서 제외** (커널은 참고용 포함; 폴백 `coder/IQ1_M`, `gyro/Gyro-S`).

실행 라인(두 플랫폼 공통, family/model/port만 다름):

```bash
~/.local/bin/strata launch \
  --family <FAMILY> --model <MODEL> \
  --gpu 0 --parallel 1 --vision off --context 256k \
  --access cloudflare --port <8080|8081> \
  --new-key --yes --no-tui
```

- `--context 256k` = 262,144 토큰 (두 family 모두 컨텍스트 메뉴에 256K 포함).
- Colab VM은 **8080 포트를 `node` 프로세스가 이미 점유** → Colab에서는 **8081** 사용.
- `--new-key`는 필수: 키가 없으면 터널 호스트명이 Strata의 DNS rebinding 검사에서 실패합니다(`403 forbidden … DNS rebinding protection`).

---

## 2. 준비물

| 항목 | 비고 |
|---|---|
| Kaggle 계정 | 무료, GPU 활성화(휴대폰 인증) |
| Google 계정 | 무료, 최초 OAuth 시 브라우저에서 Colab 이용 약관 수락 |
| PC | Windows 11 + PowerShell(테스트됨) 또는 Linux/macOS(경로만 조정) |
| Python | 3.10+ (Windows에서 3.14 테스트) |
| 로컬 디스크 | 수백 MB(venv); 모델은 원격 워커에만 다운로드됨 |

## 3. 최초 설치 (한 번만)

```powershell
git clone <repo-url> kaggle-strata-opencode
cd kaggle-strata-opencode

# 두 환경 분리: Kaggle/도구 vs Colab CLI
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle

python -m venv .venv-colab
.\.venv-colab\Scripts\python.exe -m pip install --upgrade pip google-colab-cli
.\.venv-colab\Scripts\colab.exe version          # Version: 0.8.1
```

### 3.1 Kaggle 인증

Kaggle → **Settings → API → Create New Token** → `kaggle.json` 다운로드.

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.kaggle" | Out-Null
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"

$env:PYTHONIOENCODING = 'utf-8'   # Windows cp949 인코딩 크래시 방지
.\.venv\Scripts\kaggle.exe whoami
.\.venv\Scripts\kaggle.exe quota   # 무료: GPU 주 30.00시간
```

`~/.kaggle/kaggle.json`은 비밀번호급 비밀입니다 — 절대 커밋/공유하지 마세요.

### 3.2 Colab CLI 최초 OAuth (브라우저 1회 승인)

기본 `oauth2` 흐름은 **원격 복사-붙여넣기** 방식입니다(URL 출력 → `Enter the authorization code:`에서 코드 입력; 토큰은 OS 키링에 저장).

```powershell
# 가장 간단: 대화형 터미널
.\.venv-colab\Scripts\colab.exe sessions
# 출력된 https://accounts.google.com/... URL을 브라우저에서 열어 로그인/승인
# ("unverified app"이면 Advanced -> Go to ...) 후 코드를 붙여넣기
```

또는 헬퍼 사용(스크립트/에이전트 친화적):

```powershell
# 터미널 1: CLI 구동, URL은 colab-auth\url.txt에 저장 (최대 15분 대기)
.\.venv-colab\Scripts\python.exe .\colab\colab_auth_helper.py colab-auth .\.venv-colab\Scripts\colab.exe sessions

# 터미널 2: 대기 중
Get-Content .\colab-auth\url.txt
Set-Content -Path .\colab-auth\code.txt -Value '<authorization-code>' -Encoding ascii

.\.venv-colab\Scripts\colab.exe whoami   # 이메일 + 스코프 + 만료
.\.venv-colab\Scripts\colab.exe usage    # 무료: Current balance: 0.00 compute units
```

- 토큰은 OS 키링(Windows: 자격 증명 관리자)에 저장됩니다. 저장소에는 토큰 파일이 생기지 않습니다.
- `colab-auth/`와 `.venv-colab/`은 `.gitignore`에 포함됩니다.
- 공식 지원은 Linux/macOS만; Windows 11 + Python 3.14 venv는 테스트에서 동작했습니다.

---

## 4. Kaggle — Qwen4-35B-A3B 256K

### 4.1 푸시와 감시

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 10
# 하나씩만: 기존 GPU 커널이 있으면 먼저 삭제 (삭제 = 종료; 종료 명령 없음)
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y   # 있으면

# kernels/kaggle-strata-qwen4/serve_strata.py 기본값 CONTEXT="256k"
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4

# 별도 터미널/백그라운드: QUEUED -> RUNNING 감시 + 로그 따라가기
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4-256k -MaxMinutes 240
```

- `QUEUED` 대기 시간은 쿼터에 차감되지 않지만 무료 T4 워커 대기열은 75분을 넘길 수 있습니다(2026-12-26 실측). 다시 푸시해도 순서는 앞당겨지지 않습니다.
- 감시는 `BENCH ...` 또는 오류에서 멈추고 `out\qwen4-256k\follow.txt`에 로그를 씁니다.

### 4.2 엔드포인트 확인과 256K 검증

```powershell
Select-String -Path out\qwen4-256k\follow.txt -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH|heartbeat' | Select-Object -First 8

$url = '<로그에서 본 PUBLIC_URL>'
$key = '<로그에서 본 API_KEY>'

curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  "$url/v1/models" -H "Authorization: Bearer $key"
# 기대: "max_model_len": 262144, "context_length": 262144, "n_ctx": 262144
```

### 4.3 벤치

```powershell
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s `
  "Write a clear explanation of how GPU memory bandwidth affects LLM token generation speed. About 400 words." 700

# 약 36K 토큰 프롬프트: 32K 한도를 넘어야 하고 시작 부분의 비밀 문구를 회상해야 함
.\.venv\Scripts\python.exe tools\long_context_probe.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s 3600 64
```

`long_context_probe.py`는 `prompt_tokens > 32768` **그리고** 답에 비밀 문구가 있을 때만 `OK=True`입니다.

### 4.4 OpenCode 연결

```powershell
.\.venv\Scripts\python.exe tools\update_opencode_provider.py $url $key qwen4-35b-a3b-gsq-rco-iq2_s
# 제공자 kaggle-qwen4, 별칭 qwen4-35b-a3b -> modelID qwen4-35b-a3b-gsq-rco-iq2_s
# baseURL <url>/v1, apiKey, reasoningField reasoning_content, 컨텍스트 한도 262144
# ~/.config/opencode/opencode.json 백업 후 GET /v1/models 검증
```

수동 대안: [`examples/opencode-provider.example.json`](../examples/opencode-provider.example.json).

### 4.5 재시작 / 종료 / 로그아웃

```powershell
# 재시작 (URL/키 회전): 삭제 -> 푸시 -> 감시 -> update_opencode_provider.py 재실행
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y

# 로그아웃: CLI 인증 비활성화 (다시 로그인하려면 파일명을 kaggle.json으로 되돌리면 됨)
Move-Item "$env:USERPROFILE\.kaggle\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json.disabled" -Force
```

---

## 5. Google Colab — Inkling-2-Mini `SQ-10` 256K

### 5.1 무료 T4 런타임 시작과 프로브

```powershell
$colab = ".\.venv-colab\Scripts\colab.exe"
& $colab new -s strata-t4 --gpu T4      # -> Session READY (무료, 0.00 compute units)
& $colab status -s strata-t4            # Hardware: T4 | Variant: GPU | Status: IDLE
& $colab exec -s strata-t4 -f .\colab\colab_probe.py
```

기대 프로브: `Tesla T4, 15360 MiB`, `Mem: 12Gi`, 디스크 `113G`, Python 3.13,
`strata: None`, `cloudflared: None`. CPU 전용 런타임이 나오면 내리고 나중에 다시 시도하세요 — 무료 T4 가용성은 보장되지 않습니다.

### 5.2 256K 컨텍스트로 Strata 실행

`colab/serve_strata_colab.py`는 cloudflared를 다운로드하고 Strata Terminal을 설치한 뒤
`strata launch … --context 256k --port 8081 --new-key …`를 실행하고, `strata launch --show-key`로
`API_KEY`를 추출한 뒤 `/v1/models` 대기를 거쳐 `MODELS:`/`BENCH`를 출력하고 60초마다 heartbeat합니다.
런처는 서버를 **분리(detached)** 방식으로 띄웁니다(로그: `/content/strata-colab.log`,
`/content/strata-work/strata-launch.log`).

```powershell
# 런처가 경로로 실행하므로 /content/serve_strata_colab.py에 업로드
& $colab upload -s strata-t4 .\colab\serve_strata_colab.py /content/serve_strata_colab.py

# 분리 실행 (즉시 반환: "launched pid ... log /content/strata-colab.log")
& $colab exec -s strata-t4 -f .\colab\colab_launch_server.py

# PUBLIC_URL / API_KEY / MODELS / BENCH가 나타날 때까지 폴링 (콜드 스타트 약 6–7분, 웜 약 4분)
& $colab exec -s strata-t4 -f .\colab\colab_poll.py
```

호출 사이 `colab status`가 `IDLE`로 나와도 정상입니다 — 분리된 서버는 계속 돕니다.

### 5.3 확인, 벤치, 장문 컨텍스트 프로브

```powershell
$url = '<폴링에서 본 PUBLIC_URL>'
$key = '<폴링에서 본 API_KEY>'

curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  "$url/v1/models" -H "Authorization: Bearer $key"
# 기대: id inkling-2-mini-sq-10, max_model_len / context_length / n_ctx = 262144

.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key inkling-2-mini-sq-10 `
  "Count from 1 to 20, one number per line." 200
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key inkling-2-mini-sq-10 `
  "Write a clear explanation of how GPU memory bandwidth affects LLM token generation speed. About 400 words." 700
.\.venv\Scripts\python.exe tools\long_context_probe.py "$url/v1" $key inkling-2-mini-sq-10 3600 64
```

256K 검증 결과(2026-12-26): 20.58 tok/s(TTFT 0.96초), 20.37 tok/s(TTFT 0.98초);
장문 프로브: prompt 43,265 토큰, TTFT 113.49초(프리필 약 381 tok/s), 비밀 문구 회상 `OK=True`.

### 5.4 OpenCode 연결

```powershell
.\.venv\Scripts\python.exe .\colab\update_opencode_colab.py $url $key inkling-2-mini-sq-10
# 제공자 colab-inkling, 별칭 inkling-2-mini -> modelID inkling-2-mini-sq-10
# baseURL <url>/v1, apiKey, reasoningField reasoning_content, 컨텍스트 한도 262144
```

수동 대안: [`examples/opencode-provider-colab.example.json`](../examples/opencode-provider-colab.example.json).

### 5.5 재시작 / 종료 / 로그아웃

```powershell
# 같은 런타임에서 재시작 (현재 Strata 정지 후 256K 재실행, 새 URL/키 폴링)
& $colab exec -s strata-t4 -f .\colab\colab_stop_server.py
& $colab exec -s strata-t4 -f .\colab\colab_launch_server.py
& $colab exec -s strata-t4 -f .\colab\colab_poll.py

# 전부 종료 (GPU 해제) 후 로그아웃
& $colab exec -s strata-t4 -f .\colab\colab_stop_server.py
& $colab stop -s strata-t4
& $colab sessions
& $colab logout          # 로컬 OAuth2 토큰 제거
```

---

## 6. API 사용 (두 플랫폼 공통)

Base URL: `https://<random-words>.trycloudflare.com/v1` · 헤더: `Authorization: Bearer <API_KEY>`

### 6.1 모델 목록

```powershell
curl.exe -s -m 30 <BASE_URL>/models -H "Authorization: Bearer <API_KEY>"
```

### 6.2 채팅 완성 (스트리밍 권장)

```powershell
curl.exe -s -m 300 <BASE_URL>/chat/completions -H "Authorization: Bearer <API_KEY>" -H "Content-Type: application/json" -d '{
  "model": "qwen4-35b-a3b-gsq-rco-iq2_s",
  "messages": [{"role": "user", "content": "Reply with exactly: OK"}],
  "max_tokens": 200,
  "temperature": 0.1,
  "stream": true,
  "stream_options": {"include_usage": true}
}'
```

플랫폼에 맞는 모델 ID를 쓰세요(Colab은 `inkling-2-mini-sq-10`). 응답은 SSE `data: {...}` 청크로 스트리밍되며,
`stream_options.include_usage`를 켜면 마지막 청크에 `usage`가 포함됩니다.

### 6.3 Thinking 제어

두 모델 모두 기본적으로 thinking 모드라(`reasoning_content` 청크가 `content`보다 먼저 옴) 짧은 프롬프트에 reasoning 토큰을 많이 씁니다. 줄이려면:

```json
"chat_template_kwargs": {"enable_thinking": false}
```

또는 강도 낮추기:

```json
"reasoning_effort": "low"
```

예시: [`examples/chat-thinking-off.example.json`](../examples/chat-thinking-off.example.json).
OpenCode에서는 제공자에 `"body": {"chat_template_kwargs": {"enable_thinking": false}}`를 넣어 기본 비활성화할 수 있습니다(예시에서는 기본 활성 상태로 둠).

### 6.4 실용적 한도

- 입력 컨텍스트: **262,144 토큰** (OpenCode 예시의 `limit.input`).
- 출력: 서버는 최대 262,136 토큰까지 보고하지만, 현실적으로 200–4,096을 쓰세요
  (생성 속도: Colab 약 20 tok/s, Kaggle 32K 기준선 약 68 tok/s).
- 장문 프롬프트: 256K에서 T4 프리필은 느립니다(Colab 실측 43K 토큰 약 381 tok/s; 호스트 KV 오프로드는 PCIe 비용). 32K를 넘는 프롬프트에는 몇 분을 감안하세요.

### 6.5 흔한 오류

| 증상 | 원인 / 해결 |
|---|---|
| `401 Unauthorized` | Bearer 키 누락/오류. 키는 재시작마다 바뀌므로 로그 또는 `strata launch --show-key`에서 다시 읽으세요 |
| `403 … DNS rebinding protection` | `--new-key` 없이 실행됨. `--new-key`로 재실행하고 모든 요청에 Bearer 키를 보내세요 |
| `524` / 타임아웃 (비스트리밍) | Cloudflare quick tunnel 약 100초 제한. `"stream": true` 사용 |
| `HTTP 530` | 세션/커널 종료 또는 만료(Kaggle 12시간; Colab 런타임 종료/회수). 재실행 후 OpenCode 갱신 스크립트 재실행 |
| `max_model_len`이 32768 | 32K 실행 중. `--context 256k`(`CONTEXT="256k"`)로 재시작 |

---

## 7. OpenCode 사용

- 제공자 모델 선택: `kaggle-qwen4/qwen4-35b-a3b`(Kaggle) 또는 `colab-inkling/inkling-2-mini`(Colab). 갱신 스크립트가 기본 모델로 지정합니다.
- `~/.config/opencode/opencode.json`을 수정한 뒤 OpenCode를 재시작하세요.
- 터널 URL/키가 바뀌면 §4.4 / §5.4의 갱신 스크립트를 다시 실행하세요 — 옛 URL은 530, 옛 키는 401이 됩니다.
- 수동 편집 후 JSON 검증:

```powershell
.\.venv\Scripts\python.exe -c "import json,os; json.load(open(os.path.expanduser('~/.config/opencode/opencode.json'),encoding='utf-8')); print('ok')"
```

---

## 8. 실측 결과 (2026-12-26)

모두 Cloudflare quick tunnel 경유 스트리밍 측정입니다.

| 플랫폼 | 모델 | 컨텍스트 | 테스트 | TTFT | 총 시간 | 완료 토큰 | 속도 |
|---|---|---|---|---|---|---|---|
| Kaggle T4 | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | 32K | 기준선 | 0.5–1.3초 | 12.36초 | 840 | **약 68 tok/s** |
| Kaggle T4 | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | **256K** | 무료 T4 대기열로 75분+ QUEUED | _pending_ | _pending_ | _pending_ | _pending_ |
| Colab T4 | Inkling-2-Mini `SQ-10` | 32K | 짧은 / 700 토큰 | 0.94–1.02초 | 4.17–4.39초 / 33.0–34.3초 | 117 / 700 | 20.1–21.8 tok/s |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | 1–20 세기 | **0.96초** | **4.42초** | 117 | **20.58 tok/s** |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | 약 400단어 설명 | **0.98초** | **33.87초** | 700 | **20.37 tok/s** |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | 43,265 토큰 비밀 문구 회상 | **113.49초** | 116.72초 | 62 | OK=True |

- **Colab 32K → 256K:** 디코드 속도는 사실상 동일(약 20.5 tok/s); 비용은 프리필(호스트 KV 오프로드)과 호스트 RAM 고정 약 4.3 GiB.
- **Kaggle 256K:** 커널 기본값은 256K지만 2026-12-26 무료 T4 대기열에서 75분 넘게 `QUEUED`였습니다(대기 중에는 쿼터 미소모). 대기열이 짧을 때 `tools/watch_kernel.ps1`로 다시 푸시·감시하세요.

---

## 9. 문제 해결

| 증상 | 해결 |
|---|---|
| Kaggle이 `QUEUED`에 머무름 | 무료 T4 워커 대기열; 30–60분 넘게(실측 75분+) 정상. 쿼터 차감 없음; 다시 푸시해도 순서 앞당겨지지 않음 |
| Kaggle 256K 시작 시 OOM | `kaggle kernels logs <owner/slug>`(끝에 `-f` 없이) 확인. 실행 목록에 `--kv q4_0` 시도(KV 약 1.72 GiB), 또는 `CONTEXT="128k"`로 폴백 |
| Colab `strata launch`가 코드 6 / "address already in use"로 종료 | Colab VM에서 8080은 `node`가 점유. 스크립트는 **8081** 사용 |
| Colab `SyntaxError: invalid non-printable character U+FEFF` | 로컬 스크립트가 **BOM 포함** UTF-8로 저장됨(Windows PowerShell 5.1 `Set-Content -Encoding UTF8`). BOM 없는 UTF-8로 저장 |
| Colab 최초 `colab sessions`이 "Enter the authorization code:"에서 멈춤 | OAuth 원격 복사-붙여넣기 흐름. URL을 열어 승인 후 코드 붙여넣기 — 또는 `colab/colab_auth_helper.py` 사용(§3.2). 코드는 빨리 만료 |
| Colab `colab new --gpu T4`가 CPU 전용 런타임 | 무료 T4 여유 없음. `colab status -s strata-t4` + `colab exec -f colab/colab_probe.py`로 `nvidia-smi` 확인; 내리고 나중에 재시도 |
| Colab 256K 시작 시 OOM/런타임 사망 | RAM 12 GiB에 호스트 KV 약 4.3 GiB 고정. 새 세션으로; 그래도 안 되면 `colab_launch_server.py`에서 `CONTEXT="128k"`로 폴백 |
| `colab status`가 서버 실행 중에도 `IDLE` 표시 | 호출 사이 정상. 분리된 서버는 계속 돕니다. `colab_poll.py` / `/v1/models`로 확인 |
| `long_context_probe.py`가 `OK=False` | `prompt_tokens` 확인. 32,768 이하면 256K가 아닌 서버입니다. `/v1/models`에 `max_model_len: 262144`인지 확인하고 `CONTEXT` 수정 후 재시작 |

---

## 10. 보안 & Colab 무료 요금제 약관

- `PUBLIC_URL` + `API_KEY`, `~/.kaggle/kaggle.json`, `~/.config/opencode/opencode.json`
  (백업 포함), `colab-auth/`, `out/`, `colab-output/`은 비밀/로컬 상태입니다 — `.gitignore`에 제외됨.
  실제 URL/키가 든 로그를 절대 커밋하지 마세요.
- Colab OAuth 토큰은 OS 키링에 저장됩니다. `colab-auth/code.txt`는 일회용이므로 사용 후 삭제하세요.
- **Colab 무료 요금제(0 compute unit):** Google FAQ는 노트북 UI 우회로 주로 웹 UI 상호작용, SSH 셸/원격 데스크톱 같은 원격 제어, 대화형 계산과 무관한 파일 호스팅/미디어 서빙/웹 서비스, 원격 프록시 연결 등을 금지합니다. 위반 시 런타임이 **사전 경고 없이 종료**될 수 있습니다. Colab 경로는 짧은 대화형/실험용으로 쓰고, 상시 24/7 백엔드로 의존하지 마세요 — 지속 서빙에는 Kaggle(주 30시간 공개, 커널 API, RAM 약 29GB)이 안정적입니다.

---

## 11. 저장소 레이아웃

```
kaggle-strata-opencode/
├─ README.md / README.ko.md / README.ja.md / README.zh-TW.md / README.zh-CN.md
├─ docs/
│  ├─ INSTALL_AND_USE_256K.md    ← 이 지시서 (영문)
│  ├─ INSTALL_AND_USE_256K.ko.md ← 이 지시서 (한국어)
│  ├─ SETUP_256K.md              ← 256K 상세 지시서 (영문)
│  └─ SETUP_256K.ko.md           ← 256K 상세 지시서 (한국어)
├─ kernels/
│  ├─ kaggle-strata-qwen4/       Qwen4-35B-A3B (qwen4-35b-a3b / GSQ-RCO-IQ2_S) — CONTEXT 256k
│  ├─ kaggle-strata-inkling/     Inkling-2-Mini (inkling-2-mini / SQ-10) — CONTEXT 256k
│  ├─ kaggle-strata-qwen38/      Qwen3.8-Flash-Next (qwen / Q2_0) — RAM 48GB 필요
│  └─ kaggle-strata-glimmer/     Muse Glimmer 1.5 (glimmer / GSQ-RCO-IQ2_XS)
├─ colab/
│  ├─ serve_strata_colab.py      Strata + cloudflared 런너 (256K, 포트 8081)
│  ├─ colab_launch_server.py     분리 실행 런처 (inkling-2-mini / SQ-10 / 256k / 8081)
│  ├─ colab_stop_server.py       서버 정지
│  ├─ colab_poll.py / colab_probe.py / colab_auth_helper.py
│  └─ update_opencode_colab.py   OpenCode 제공자 "colab-inkling"
├─ tools/
│  ├─ watch_kernel.ps1           QUEUED -> RUNNING 감시 + 로그 따라가기
│  ├─ measure_stream.py          스트리밍 tok/s, TTFT, usage 측정
│  ├─ long_context_probe.py      32K 초과 프롬프트 + 비밀 문구 회상 테스트
│  └─ update_opencode_provider.py  OpenCode 제공자 "kaggle-qwen4"
├─ examples/
│  ├─ opencode-provider.example.json
│  ├─ opencode-provider-colab.example.json
│  └─ chat-thinking-off.example.json
├─ .gitignore
└─ LICENSE
```
