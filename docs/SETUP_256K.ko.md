# 256K 컨텍스트 설정 지시서 — Kaggle(Qwen4) + Google Colab(Inkling-2-Mini)

[English](SETUP_256K.md) | **한국어**

이 지시서는 **262,144 토큰(256K) 컨텍스트 윈도우** 기준으로 무료 GPU 두 경로를 모두 세팅합니다.

| 플랫폼 | GPU / RAM | 서빙 모델 | 실행 컨텍스트 | 상태 (2026-12-26) |
|---|---|---|---|---|
| **Kaggle Notebooks(무료)** | Tesla T4 15 GiB VRAM 1장(`--gpu 0`, 2장 중 1장 사용) + RAM 약 29GB | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` (다운로드 약 36GB) | `--context 256k` | 커널 기본값 갱신 완료, 벤치 진행 중 |
| **Google Colab(무료, compute unit 0)** | Tesla T4 15 GiB VRAM + RAM 12 GiB | Inkling-2-Mini `SQ-10` (`.strata` 10.47GB) | `--context 256k` | **검증 완료** — 20.4–20.6 tok/s, TTFT 약 1초 |

> Kaggle 기본 지시서는 [README.ko.md](../README.ko.md)([English](../README.md), [日本語](../README.ja.md), [繁體中文](../README.zh-TW.md), [简体中文](../README.zh-CN.md))를 보세요. 이 문서는 **256K 설정**과 **Colab 경로**만 다룹니다.
>
> **하나씩 단독으로:** GPU 세션/벤치는 한 번에 하나만. Kaggle 커널을 시작하기 전에 Colab(`colab stop -s strata-t4`)을 내리고, 두 모델 서버를 동시에 켜 두지 마세요.

---

## 1. 256K 메모리 계획

아래 숫자는 Strata Terminal 0.1.95 자체 플래너(`strata_control/inkling_fit.py`, `strata_control/qwen4_fit.py`)를 Colab T4 런타임에서 직접 구한 값입니다.

### 1.1 Colab — Inkling-2-Mini `SQ-10`

| 항목 | 32K(기준) | **256K** |
|---|---|---|
| DSpark 드래프터 KV(`dspark_gb`, FP16) | 0.244 GB | **1.184 GB** |
| KV + SWA-1024 + ShortConv(`kv_cache_gb`, FP8) | 0.625 GB | **4.383 GB** |
| 전역 KV 풀(`global_kv_total_gb`, FP8) | 0.537 GB | **4.295 GB** |
| KV 배치(`compute(...)`) | 전부 VRAM | **호스트 KV 오프로드(`--kv-offload auto`), 호스트 RAM 4.29 GiB 고정** |
| 전문가 가중치(`SQ-10` footprint) | 10.47GB, VRAM 100% | 10.47GB, VRAM 100% |
| 플래너 판정(`context_check`) | fits | **`{'fits': True, 'refuse': False}`** |
| 로딩 중 실측 GPU 사용 | 약 12.7 GiB / 15 GiB | **12.7 GiB(12,999 MiB) / 15 GiB** (엔진: `--max-context 262144 --vram-experts-gb 8.06`) |
| 로딩 중 실측 호스트 메모리 | — | 총 12,975 MiB, 사용 2,899 MiB, buff/cache 10,334 MiB, **가용 10,076 MiB**(43K 토큰 프로브 후) |
| 실측 속도(터널 스트리밍) | 20.1–21.8 tok/s | **20.37–20.58 tok/s** |

- Inkling 컨텍스트 메뉴는 `8K, 32K, 64K, 128K, 256K`; `--context 256k`가 허용됩니다.
- CUDA는 **FP8 KV**를 자동 사용하고 전역 KV 풀을 호스트 RAM으로 오프로드합니다. T4는 RAM 12 GiB뿐이라 256K에서는 약 **4.3 GiB가 고정(pinned)** 됩니다. 런타임에 다른 일을 하지 마세요.
- 호스트 KV 할당 실패/OOM이면 `CONTEXT="128k"`로 낮춰 다시 실행하세요. 저장소의 런처는 기본 256K입니다.

Colab에서 플래너 결과를 재현하려면:

```python
from strata_control import inkling_fit
print(inkling_fit.context_check("SQ-10", 262144, 15.0, 12.0, backend="cuda"))
print(inkling_fit.compute("SQ-10", 15.0, 12.0, ctx=262144, backend="cuda", dspark=True))
```

### 1.2 Kaggle — Qwen4-35B-A3B `GSQ-RCO-IQ2_S`

| 항목 | 32K(기준) | **256K** |
|---|---|---|
| K/V + 인덱서 + GDN 상태(`kv_gib(..., kv="int8")`) | 0.42 GiB | **2.949 GiB** |
| K/V 배치(`kv_spill_plan(15, 29, 262144, kv="int8")`) | 전부 VRAM | **VRAM에 32,768 토큰 윈도우(0.693 GiB) 유지, 나머지 2.578 GiB를 호스트 RAM으로 오프로드** |
| 사유 | `within_budget` | `hot_expert_floor` |
| 필요 호스트 RAM | 약 0 | 하이브리드 전문가 배치 위에 **+2.6 GiB** |
| 실측 속도(터널 스트리밍) | 약 68 tok/s | [§5](#5-실측-결과-2026-12-26) 참조(벤치 진행 중) |

- Kaggle `NvidiaTeslaT4` 세션은 T4가 2장 노출되지만 커널은 의도적으로 **1장만**(`--gpu 0 --parallel 1 --vision off`) 사용합니다. 두 번째는 꺼져 있습니다.
- 이 저장소의 커널 기본값은 `CONTEXT = "256k"`입니다(`kernels/kaggle-strata-qwen4/serve_strata.py`).
- 무료 Kaggle 워커에서 256K 시작이 메모리 부족으로 실패하면, `--kv q4_0`(KV가 5,760 + 1,280 바이트/토큰으로 256K에서 약 1.72 GiB로 절반) 또는 `128k`로 낮추세요. `kaggle kernels logs <owner/slug>`(끝에 `-f` 없이)로 원인을 확인하세요.

---

## 2. Kaggle — Qwen4-35B-A3B 256K (PowerShell)

전제는 메인 README와 동일합니다: GPU 사용이 활성화된 무료 Kaggle 계정, `~/.kaggle/kaggle.json`, Python 3.10+.

```powershell
git clone <repo-url> kaggle-strata-opencode
cd kaggle-strata-opencode
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle

New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.kaggle" | Out-Null
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"

$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe whoami
.\.venv\Scripts\kaggle.exe quota
```

### 2.1 컨텍스트 기본값 확인

```powershell
Select-String -Path .\kernels\kaggle-strata-qwen4\serve_strata.py -Pattern 'CONTEXT ='
# -> CONTEXT = os.environ.get("CONTEXT", "256k")
```

커널 내부 실행 라인은 다음과 같습니다.

```bash
~/.local/bin/strata launch \
  --family qwen4-35b-a3b --model GSQ-RCO-IQ2_S \
  --gpu 0 --parallel 1 --vision off --context 256k \
  --access cloudflare --port 8080 \
  --new-key --yes --no-tui
```

컨텍스트를 바꾸려면(`128k` 등) `serve_strata.py` 30행의 기본값을 고치세요. KV 형식을 지정하려면 실행 목록에 `--kv q4_0`(또는 `--kv fp16`)를 추가하세요.

### 2.2 푸시와 감시

**하나씩만:** 기존 GPU 커널이 있으면 먼저 삭제하세요(종료 명령이 없어 삭제가 종료입니다).

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 10
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y   # 남아 있으면

.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4

# 별도 터미널/백그라운드: QUEUED -> RUNNING 감시 + 로그 따라가기
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4-256k -MaxMinutes 75
```

- `QUEUED` 대기 시간은 쿼터(주 30시간)에 차감되지 않지만 30–60분 넘게 걸릴 수 있습니다. 다시 푸시해도 순서는 앞당겨지지 않습니다.
- 감시는 `BENCH ...` 또는 오류에서 멈추고 `out\qwen4-256k\follow.txt`에 로그를 씁니다.

### 2.3 엔드포인트 확인, 256K 검증, 벤치

```powershell
Select-String -Path out\qwen4-256k\follow.txt -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH|heartbeat' | Select-Object -First 8

$url = '<로그에서 본 PUBLIC_URL>'
$key = '<로그에서 본 API_KEY>'

curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  "$url/v1/models" -H "Authorization: Bearer $key"
# 기대: "max_model_len": 262144, "context_length": 262144, "n_ctx": 262144

.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s `
  "Write a clear explanation of how GPU memory bandwidth affects LLM token generation speed. About 400 words." 700

# 32K 한도를 넘는 약 36K 토큰 프롬프트: 시작 부분의 비밀 문구를 회상하는지 확인
.\.venv\Scripts\python.exe tools\long_context_probe.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s 3600 64
```

`long_context_probe.py`의 `OK=True`는 `prompt_tokens > 32768` **그리고** 답에 비밀 문구가 있어야 합니다.

> Qwen4는 기본적으로 thinking 모드입니다. `"chat_template_kwargs": {"enable_thinking": false}` 또는 `"reasoning_effort": "low"`를 요청 본문에 넣어 reasoning 토큰을 줄이세요(`examples/chat-thinking-off.example.json` 참조).

### 2.4 OpenCode 연결 후 종료

```powershell
.\.venv\Scripts\python.exe tools\update_opencode_provider.py $url $key qwen4-35b-a3b-gsq-rco-iq2_s
# -> kaggle-qwen4 제공자 갱신, 컨텍스트 한도 262144, opencode.json 백업, /v1/models 검증

# 끝낼 때 (커널/터널/키 종료)
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y
```

---

## 3. Google Colab 무료 T4 — Inkling-2-Mini `SQ-10` 256K

### 3.1 요구 사항과 설치

| 항목 | 비고 |
|---|---|
| Google 계정 | 무료 계정, **compute unit 0**에서도 `--gpu T4` 할당 확인됨 |
| CLI | 공식 `google-colab-cli` 0.8.1(`pip install google-colab-cli`, Apache-2.0; <https://github.com/googlecolab/google-colab-cli>) |
| OS | 공식 지원은 Linux/macOS; **Windows 11은 실험적으로 동작**(Python 3.14 venv, OAuth 토큰은 Windows 자격 증명 관리자) |
| 브라우저 | OAuth 동의 + Colab 이용 약관 수락에 1회 필요 |

```powershell
cd kaggle-strata-opencode
python -m venv .venv-colab
.\.venv-colab\Scripts\python.exe -m pip install --upgrade pip google-colab-cli
.\.venv-colab\Scripts\colab.exe version        # Version: 0.8.1
```

`tools/*.py`는 `.venv`, `colab.exe`는 `.venv-colab`을 사용하세요.

### 3.2 최초 OAuth (브라우저 1회 승인)

기본 `oauth2` 흐름은 **원격 복사-붙여넣기** 방식입니다: Google URL을 출력하고 `Enter the authorization code:`에서 기다리며, 토큰은 OS 키링에 저장합니다.

**방법 A — 대화형 터미널(가장 간단):**

```powershell
.\.venv-colab\Scripts\colab.exe sessions
# 출력된 https://accounts.google.com/... URL을 브라우저에서 열어
# 로그인/승인(필요하면 Advanced -> Go to ...)한 뒤 표시되는 코드를 붙여넣기
```

**방법 B — 스크립트/에이전트용 헬퍼(Windows 친화적):**

```powershell
# 터미널 1: 헬퍼가 CLI를 구동; URL은 colab-auth\url.txt에 저장
.\.venv-colab\Scripts\python.exe .\colab\colab_auth_helper.py colab-auth .\.venv-colab\Scripts\colab.exe sessions

# 터미널 2: 대기 중(최대 15분)
Get-Content .\colab-auth\url.txt          # 브라우저에서 열어서 승인
# 표시된 authorization code를 colab-auth\code.txt에 한 줄로 저장
Set-Content -Path .\colab-auth\code.txt -Value '<authorization-code>' -Encoding ascii

# 터미널 1이 "No active sessions found on server." 또는 세션 목록으로 끝나고 colab-auth\done.txt에 exit=0 기록
.\.venv-colab\Scripts\colab.exe whoami     # 이메일 + 스코프 + 만료 표시
```

- 토큰은 OS 키링(Windows: 자격 증명 관리자)에 저장됩니다. 저장소에는 토큰 파일이 생기지 않습니다.
- `colab-auth/`(URL/코드)와 `.venv-colab/`은 절대 커밋하지 마세요(`.gitignore`에 포함됨).
- 인증 실패/만료 시 `colab-auth/code.txt`를 지우고 다시 실행해 새 URL을 받으세요.

### 3.3 무료 T4 런타임 시작과 프로브

```powershell
$env:PYTHONIOENCODING = 'utf-8'
$colab = ".\.venv-colab\Scripts\colab.exe"

& $colab whoami
& $colab usage                          # 무료: Current balance: 0.00 compute units
& $colab new -s strata-t4 --gpu T4      # -> Session READY (T4 여유가 없으면 실패 가능)
& $colab status -s strata-t4            # Hardware: T4 | Variant: GPU | Status: IDLE

& $colab exec -s strata-t4 -f .\colab\colab_probe.py
```

무료 T4 런타임의 기대 프로브 출력:

```
Tesla T4, 15360 MiB, 0 MiB, 580.82.07
Mem: 12Gi total ... (~11Gi available), Swap: 0B
overlay 113G ... /content
python: 3.13.x | cpu: 2 | curl: /usr/bin/curl | strata: None
```

- `colab usage`는 무료 플랜에서 **0.00 compute units**입니다. 여유가 있으면 T4가 즉시 할당됩니다.
- 무료 Colab GPU 가용성은 보장되지 않습니다. `colab new --gpu T4`가 CPU 전용 런타임이거나 실패하면 `colab stop -s strata-t4`로 내리고 나중에 다시 시도하세요.
- **Colab VM에서 8080 포트는 `node` 프로세스가 이미 점유**합니다(`ss -ltnp`에서 `*:8080` `node`). Strata가 코드 6("address already in use")으로 종료되므로 스크립트는 기본 **8081 포트**를 씁니다.

### 3.4 256K 컨텍스트로 Strata 실행

`colab/serve_strata_colab.py`는 Kaggle 커널과 같은 일을 합니다.

1. `cloudflared`(Linux amd64)를 `/content/strata-work/`에 다운로드,
2. 공식 `install.sh`로 Strata Terminal 설치(관리자 불필요; `~/.local/bin/strata`),
3. `strata launch --family inkling-2-mini --model SQ-10 --gpu 0 --parallel 1 --vision off --context 256k --access cloudflare --port 8081 --new-key --yes --no-tui` 실행,
4. `strata launch --show-key`로 `API_KEY` 추출, 실행 로그에서 터널 URL 파싱,
5. 로컬 `/v1/models`(Bearer 인증) 대기 → `MODELS:` 출력 → 스트리밍 `BENCH` → 서버 응답 유지 시 60초마다 heartbeat.

`colab exec`는 짧은 커널 셀 한 번이므로, 실제 서버는 `colab/colab_launch_server.py`가 **분리(detached)** 방식으로 띄웁니다(`start_new_session=True`). 로그는 `/content/strata-colab.log`(래퍼)와 `/content/strata-work/strata-launch.log`(Strata)입니다.

```powershell
$colab = ".\.venv-colab\Scripts\colab.exe"

# 1) 런처가 경로로 실행하므로 /content/serve_strata_colab.py에 업로드
& $colab upload -s strata-t4 .\colab\serve_strata_colab.py /content/serve_strata_colab.py

# 2) 분리 실행 (즉시 "launched pid ... log /content/strata-colab.log" 반환)
& $colab exec -s strata-t4 -f .\colab\colab_launch_server.py

# 3) PUBLIC_URL / API_KEY / MODELS / BENCH가 나타날 때까지 폴링 (콜드 스타트 약 6–7분, 웜 재시작 약 4분)
& $colab exec -s strata-t4 -f .\colab\colab_poll.py
```

약 15–20초마다 폴링하세요:

```powershell
for ($i = 0; $i -lt 20; $i++) {
  Start-Sleep -Seconds 15
  $o = & $colab exec -s strata-t4 -f .\colab\colab_poll.py 2>&1 | Out-String
  Write-Output "===== $(Get-Date -Format 'HH:mm:ss') poll $i ====="
  Write-Output $o
  if ($o -match 'PUBLIC_URL=http|BENCH failed|Traceback|RuntimeError|already in use|refus|cannot be loaded') { break }
}
```

준비 완료 시 로그:

```
PUBLIC_URL=https://<random-words>.trycloudflare.com
OPENAI_BASE_URL=https://<random-words>.trycloudflare.com/v1
API_KEY=sk-strata-...
MODELS: {..., 'id': 'inkling-2-mini-sq-10', 'max_model_len': 262144, 'context_length': 262144, 'n_ctx': 262144, 'limit': {'context': 262144, 'output': 262136} ...}
BENCH chunks=18 seconds=1.3 TOK_S=13.79
heartbeat: serving
```

- `colab status -s strata-t4`가 `Status: IDLE`로 나와도 정상입니다. 커널이 호출 사이에서 idle인 것이지, 분리된 서버가 멈춘 것이 아닙니다.
- 기본값은 `colab/colab_launch_server.py`에서 바꿉니다: `STRATA_FAMILY=inkling-2-mini`, `STRATA_MODEL=SQ-10`, `CONTEXT=256k`, `PORT=8081`.
- 새 VM 첫 실행: cloudflared 약 39MB + Terminal 약 92MB + Inkling 엔진 약 467MB + 모델 10.5GB → 드래프팅 프로브 포함 약 6–7분. 웜 재시작은 약 4분.

### 3.5 확인, 벤치, 장문 컨텍스트 프로브

```powershell
$url = '<폴링에서 본 PUBLIC_URL>'
$key = '<폴링에서 본 API_KEY>'

curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  "$url/v1/models" -H "Authorization: Bearer $key"

.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key inkling-2-mini-sq-10 `
  "Count from 1 to 20, one number per line." 200
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key inkling-2-mini-sq-10 `
  "Write a clear explanation of how GPU memory bandwidth affects LLM token generation speed. About 400 words." 700

# 약 36K 토큰 프롬프트: 32K 한도를 넘어야 하고 시작 부분의 비밀 문구를 회상해야 함
.\.venv\Scripts\python.exe tools\long_context_probe.py "$url/v1" $key inkling-2-mini-sq-10 3600 64
```

- Inkling-2-Mini도 기본 thinking 모드라(`reasoning_content` + `content` 스트림) 짧은 프롬프트에도 reasoning 토큰을 약 70개 쓸 수 있습니다.
- 비스트리밍 요청은 Cloudflare quick tunnel의 약 100초 제한에 걸릴 수 있습니다. 항상 `"stream": true`로 테스트하세요.

### 3.6 OpenCode 연결

```powershell
.\.venv\Scripts\python.exe .\colab\update_opencode_colab.py $url $key inkling-2-mini-sq-10
# -> 제공자 "colab-inkling", 별칭 "inkling-2-mini" -> modelID inkling-2-mini-sq-10
#    baseURL <url>/v1, apiKey <key>, reasoningField reasoning_content, 컨텍스트 한도 262144
#    ~/.config/opencode/opencode.json 백업 후 GET /v1/models 검증
```

또는 [`examples/opencode-provider-colab.example.json`](../examples/opencode-provider-colab.example.json) 구조를 복사하세요. 재시작마다 터널 URL/키가 바뀔 수 있으니 매번 스크립트를 다시 실행하세요.

### 3.7 재시작과 종료

```powershell
$colab = ".\.venv-colab\Scripts\colab.exe"

# 같은 런타임에서 서버 재시작 (현재 Strata 정지 후 256K 재실행, 새 URL/키 폴링)
& $colab exec -s strata-t4 -f .\colab\colab_stop_server.py
& $colab exec -s strata-t4 -f .\colab\colab_launch_server.py
& $colab exec -s strata-t4 -f .\colab\colab_poll.py

# 끝낼 때 전부 종료 (GPU 해제)
& $colab exec -s strata-t4 -f .\colab\colab_stop_server.py
& $colab stop -s strata-t4
& $colab sessions
```

`colab stop`을 잊으면 무료 T4가 세션에 붙은 채로 남아 있습니다. Colab이 회수할 때까지 기다리거나 명시적으로 내리세요.

---

## 4. Google Colab 무료 요금제 약관 주의 (의존 전에 반드시)

Google Colab FAQ는 무료/무료 compute unit 런타임에서 금지된 사용을 규정합니다. 위반 또는 의심되면 런타임이 **사전 경고 없이 종료**될 수 있습니다. 문서화된 예:

- 노트북 UI를 우회해 주로 웹 UI로 상호작용,
- SSH 셸/원격 데스크톱 같은 원격 제어,
- 대화형 계산과 무관한 파일 호스팅/미디어 서빙/웹 서비스 제공,
- 원격 프록시 연결, 한도 우회를 위한 다중 계정.

공식 CLI를 써도 무료 요금제 제한은 그대로 적용됩니다. Colab GPU 종류·유휴 타임아웃·쿼터는 공개되지 않고 바뀔 수 있습니다. Colab 경로는 **짧은 대화형/실험용**으로 다루고, 상시 24/7 OpenCode 백엔드로 의존하지 마세요. 지속 서빙에는 Kaggle(주 30시간 공개, 커널 API, RAM 약 29GB)이 더 안정적입니다.

---

## 5. 실측 결과 (2026-12-26)

모두 Cloudflare quick tunnel 경유 스트리밍 측정입니다.

| 플랫폼 | 모델 | 컨텍스트 | 테스트 | TTFT | 총 시간 | 완료 토큰 | 속도 |
|---|---|---|---|---|---|---|---|
| Colab T4 | Inkling-2-Mini `SQ-10` | 32K | 1–20 세기 / 700 토큰 설명 | 0.94–1.02초 | 4.17–4.39초 / 33.0–34.3초 | 117 / 700 | 20.1–21.8 tok/s |
| **Colab T4** | **Inkling-2-Mini `SQ-10`** | **256K** | 로딩 직후 내부 프로브 | — | 1.3초 | 18 chunks | 13.79 tok/s |
| **Colab T4** | **Inkling-2-Mini `SQ-10`** | **256K** | 1–20 세기(`max_tokens 200`) | **0.96초** | **4.42초** | 117 (reasoning 73 + content 44) | **20.58 tok/s** (content delta; usage 26.5) |
| **Colab T4** | **Inkling-2-Mini `SQ-10`** | **256K** | 약 400단어 설명(`max_tokens 700`) | **0.98초** | **33.87초** | 700 (reasoning 284 + content 416) | **20.37 tok/s** (usage 20.67) |
| **Colab T4** | **Inkling-2-Mini `SQ-10`** | **256K** | 43,265 토큰 비밀 문구 회상(`long_context_probe.py`) | **113.49초** (프리필 약 381 tok/s) | 116.72초 | 62 (reasoning 48 + content 14) | OK=True — 비밀 문구 회상 성공 |
| Kaggle T4 | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | 32K | 이전 실행 기준선 | 0.5–1.3초 | 12.36초 | 840 | **약 68 tok/s** |
| **Kaggle T4** | **Qwen4-35B-A3B `GSQ-RCO-IQ2_S`** | **256K** | 04:13 기준 75분+ QUEUED(무료 T4 워커 대기열; 쿼터 소모 없음) — 벤치 완료 후 이 표에 기록 | _pending_ | _pending_ | _pending_ | _pending_ |

- **Colab 32K vs 256K:** 짧은/700 토큰 생성 속도는 사실상 동일합니다(20.1–21.8 → 20.37–20.58 tok/s). 컨텍스트는 262,144 토큰으로 설정됩니다(`max_model_len: 262144`, `n_ctx: 262144`); 플래너는 KV 약 4.3 GiB를 호스트 RAM으로 오프로드합니다.
- **256K 드래프팅 프로브(Colab):** `1.65x with drafting (code 2.50x, chat 1.09x) (plain decoding 19 tok/s)`.

---

## 6. 문제 해결

| 증상 | 해결 |
|---|---|
| Colab: `strata launch`가 코드 6 / "address already in use"로 종료 | Colab VM에서 8080은 `node`가 점유. 스크립트는 8081을 기본 사용합니다. 바꿨다면 `colab/colab_launch_server.py`에서 `PORT=8081`로 |
| Colab: `colab exec -f`에서 `SyntaxError: invalid non-printable character U+FEFF` | 로컬 스크립트가 **BOM 포함** UTF-8로 저장됨(Windows PowerShell 5.1 `Set-Content -Encoding UTF8`의 습관). 에디터/파이썬으로 BOM 없는 UTF-8로 저장하세요 |
| Colab: 최초 `colab sessions` / `colab new`이 "Enter the authorization code:"에서 멈춤 | OAuth 원격 복사-붙여넣기 흐름. URL을 열고 승인 후 코드 붙여넣기, 또는 `colab/colab_auth_helper.py` 사용(§3.2). 코드는 빨리 만료되니 새 URL을 받으세요 |
| Colab: `colab new --gpu T4`가 CPU 전용 런타임/오류 | 무료 T4 여유 없음 또는 계정/자격 제한. `colab status -s strata-t4`와 `colab exec -f colab/colab_probe.py`로 `nvidia-smi` 확인; 내리고 나중에 재시도 |
| Colab: 256K 시작 중 OOM/런타임 사망 | RAM 12 GiB에 256K에서 호스트 KV 약 4.3 GiB 고정. 런타임의 다른 일을 정리하고 새 세션으로, 그래도 안 되면 `colab_launch_server.py`에서 `CONTEXT="128k"`로 폴백 |
| Colab: `colab exec`가 세션 IDLE 표시 | 호출 사이 정상. 분리된 서버는 계속 돕니다. `colab_poll.py`와 `/v1/models`로 확인 |
| Colab: Windows 키링/CLI 문제 | `google-colab-cli` 공식 지원은 Linux/macOS만입니다. Windows 11 + Python 3.14 venv는 테스트에서 동작했습니다. OAuth 토큰 저장에 문제가 있으면 WSL/Linux/macOS 사용 |
| Kaggle이 `QUEUED`에 머무름 | 무료 T4 워커 대기열; 30–60분 넘게 정상. 쿼터 차감 없음; 다시 푸시해도 순서 앞당겨지지 않음 |
| Kaggle 256K 커널 시작 오류/OOM | `kaggle kernels logs <owner/slug>`(끝에 `-f` 없이) 확인. 실행 목록에 `--kv q4_0` 시도(KV 약 1.72 GiB), 또는 `CONTEXT="128k"`로 폴백 |
| `403 forbidden ... DNS rebinding protection` | API 키 없이 실행함. `--new-key` 사용하고 모든 `/v1/*`에 `Authorization: Bearer <key>` 전송 |
| `401 Unauthorized` | 키 누락/오류. 재시작마다 키가 바뀌므로 로그 또는 `strata launch --show-key`에서 다시 읽으세요 |
| 비스트리밍 요청 타임아웃(524) | Cloudflare quick tunnel 약 100초 유휴 제한; `"stream": true` 사용 |
| 터널 HTTP 530 | 세션/커널 종료 또는 만료(Kaggle 12시간, Colab 런타임 종료/회수). 재실행 후 OpenCode 갱신 |
| `long_context_probe.py`가 `OK=False` | `prompt_tokens` 확인. 32,768 이하면 256K가 아닌 서버임. `/v1/models`에 `max_model_len: 262144`인지 확인하고 `CONTEXT` 수정 후 재시작 |

---

## 7. 보안

- `PUBLIC_URL` + `API_KEY`는 재시작마다 바뀝니다. 비밀 취급하고, 로그에 든 URL/키를 커밋하지 마세요.
- `~/.kaggle/kaggle.json`, `~/.config/opencode/opencode.json`(백업 포함), `colab-auth/`, `out/`, `colab-output/`은 비밀/로컬 상태입니다 — `.gitignore`에 제외됨.
- Colab OAuth 토큰은 OS 키링에 저장됩니다. `colab-auth/code.txt`는 일회용이므로 사용 후 삭제하세요.
- 키 없이 trycloudflare URL을 공유하지 말고, `kernel-metadata.json`의 `is_private: true`를 유지하세요.

---

## 8. 저장소 레이아웃 추가

```
kaggle-strata-opencode/
├─ docs/
│  ├─ SETUP_256K.md          ← 영문 지시서
│  └─ SETUP_256K.ko.md       ← 이 문서 (한국어)
├─ colab/
│  ├─ serve_strata_colab.py  Strata + cloudflared 런너 (256K, 포트 8081)
│  ├─ colab_launch_server.py 분리 실행 런처 (기본: inkling-2-mini / SQ-10 / 256k / 8081)
│  ├─ colab_stop_server.py   서버 정지 (strata launch --stop + 정리)
│  ├─ colab_poll.py          실행/서버 로그, 프로세스, GPU 폴링
│  ├─ colab_probe.py         런타임 GPU/RAM/디스크 프로브
│  ├─ colab_auth_helper.py   OAuth 복사-붙여넣기 헬퍼
│  └─ update_opencode_colab.py  OpenCode 제공자 "colab-inkling" 추가/갱신
├─ tools/
│  └─ long_context_probe.py  32K를 넘는 프롬프트 + 비밀 문구 회상 테스트
└─ kernels/
   ├─ kaggle-strata-qwen4/    CONTEXT 기본값 256k
   └─ kaggle-strata-inkling/  CONTEXT 기본값 256k
```
