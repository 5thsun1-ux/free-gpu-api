# Kaggle 무료 GPU + Strata + OpenCode

[English](README.md) | **한국어** | [日本語](README.ja.md) | [繁體中文](README.zh-TW.md) | [简体中文](README.zh-CN.md)


Kaggle 무료 T4 GPU에서 **Strata** 엔진으로 **Qwen4-35B-A3B**(MoE)를 서빙하고,
내장 Cloudflare 터널을 지나 **OpenCode**에 OpenAI 호환 API로 연결하는 전체 지시서입니다.
검증 결과(2026-12-26): **약 68 tok/s**, 첫 토큰 0.5–1.3초.


## 📋 이 저장소에 들어 있는 것

이 저장소는 4개 계열로 구성되어 있다. 모든 API 계열 지시서는 맨 앞에
**데이터 조건(프롬프트 학습 / 보존)**과 **OpenCode 데이터 조건**을 적는다.

### 무료 API 계열

1. **제미니(무료 API)** — [docs/RUN_GEMINI.ko.md](docs/RUN_GEMINI.ko.md)
2. **엔비디아 NIM(무료 개발자)** — [docs/RUN_NVIDIA.ko.md](docs/RUN_NVIDIA.ko.md)
3. **Groq(무료)** — [docs/RUN_GROQ.ko.md](docs/RUN_GROQ.ko.md)
4. **OpenRouter(무료 모델)** — [docs/RUN_OPENROUTER.ko.md](docs/RUN_OPENROUTER.ko.md)
5. **Cloudflare Workers AI(무료)** — [docs/RUN_CLOUDFLARE.ko.md](docs/RUN_CLOUDFLARE.ko.md)
6. **딥시크(웹 채팅 API 우회)** — [5thsun1-ux/ds-free-api](https://github.com/5thsun1-ux/ds-free-api) · [docs/DEEPSEEK.ko.md](docs/DEEPSEEK.ko.md)
7. **엑사원(무료 API)** — [docs/RUN_EXAONE.ko.md](docs/RUN_EXAONE.ko.md)

### 임대 계열 (무료 임대 GPU/TPU)

1. **Kaggle(무료 임대 GPU)** — [README (이 파일)](#2-초기-설정-한-번) · [docs/INSTALL_AND_USE_256K.ko.md](docs/INSTALL_AND_USE_256K.ko.md)
2. **Kaggle TPU v5e-8(무료 임대 TPU)** — [docs/KAGGLE_TPU.ko.md](docs/KAGGLE_TPU.ko.md) · `kernels/kaggle-tpu-v5e8/`
3. **Colab(무료 임대 GPU)** — [docs/RUN_COLAB.ko.md](docs/RUN_COLAB.ko.md)

### 모델 자동 세팅 계열 (로컬)

1. **언어 모델** — [local-ai/LOCAL_AI_AGENT_GUIDE.ko.md](local-ai/LOCAL_AI_AGENT_GUIDE.ko.md)
2. **이미지 모델** — [universal-guides/image-studio.md](universal-guides/image-studio.md)
3. **동영상 모델** — [universal-guides/video-studio.md](universal-guides/video-studio.md)
4. **음성 모델** — [universal-guides/tts.md](universal-guides/tts.md)
5. **음악 모델** — [universal-guides/ace-music.md](universal-guides/ace-music.md)

### 자동실행 런처 계열

1. **원클릭 런처** — [docs/LAUNCHER.ko.md](docs/LAUNCHER.ko.md) · `tools/api_buttons.py` · `tools/launch_all.py`
2. **오케스트레이션 런처(Pool Gateway + GUI)** — [docs/POOL_GATEWAY.ko.md](docs/POOL_GATEWAY.ko.md) · [docs/MULTI_AGENT_PLAN.ko.md](docs/MULTI_AGENT_PLAN.ko.md) · `tools/pool_gateway.py` · `tools/pool_dashboard.py` · `tools/pool_config.json` · `examples/test_google_set.mjs`

### 🤖 에이전트에게 이 저장소를 주면

에이전트(OpenCode 등)가 이 저장소를 받으면, **먼저 무엇을 설정할지 고르게 하거나
전체를 선택할 수 있게** 물어보고, 고른 것만 설정합니다:

> "이 저장소에는 1. 제미니(무료 API) 2. 엑사원(무료 API) 3. Kaggle(무료 임대 GPU)
> 4. Colab(무료 임대 GPU) 5. 딥시크(채팅 API 우회) 6. 로컬 언어모델 세팅
> 7. 로컬 그림모델 세팅 8. 로컬 영상모델 세팅 9. 로컬 음성모델 세팅
> 10. 로컬 음악모델 세팅 11. 원클릭 런처가 저장되어 있습니다. 무엇을 설정할까요? 번호를 고르거나
> '전체'를 선택하세요."

에이전트 규칙: **한 번에 하나씩** 설정하고, 자동화 가능한 것은 자동화하고,
나머지는 링크된 가이드를 따라 사용자 몫(API 키·OAuth·계정)을 보고합니다.
딥시크 웹 채팅 API 우회는 **전용 계정만** 사용합니다(차단 위험). 키·토큰은 커밋하지 않습니다.
무료 API(제미나이 등)는 모델별 **RPM·TPM·RPD 스펙 안에서만** 호출하고, 429면 안내된 재시도 시간만큼 기다린 뒤 다음 모델로 전환합니다.

> **256K 컨텍스트(Kaggle + Colab):** 커널 기본값은 `--context 256k`이며 Colab 스크립트도 포함됩니다. [docs/SETUP_256K.ko.md](docs/SETUP_256K.ko.md) 참고(메모리 계획·벤치·약관 주의 포함). 아래 Kaggle 절차는 그대로 유효하며 256K로 실행됩니다.
>
> **처음부터 설치:** [docs/INSTALL_AND_USE_256K.ko.md](docs/INSTALL_AND_USE_256K.ko.md)는 초기 설치, Google 무료 T4에 맞는 모델 선정, OpenCode와 API 사용법을 다룹니다.

## 0. 한눈에 보기

```
[내 PC]                         [Kaggle 무료 GPU 워커]                [인터넷]
Python venv + kaggle CLI  push   serve_strata.py (T4 1장, 12h 세션)
~/.kaggle/kaggle.json  ────────▶  ├ Strata Terminal 자동 설치 (sudo 불필요)
OpenCode                          ├ Qwen4 GGUF 다운로드/로드 (~36 GB)
~/.config/opencode/opencode.json  ├ strata launch --access cloudflare ──▶ https://<random>.trycloudflare.com
  (kaggle-qwen4 provider)  ◀──────┤  + --new-key (API 키 필수)
                                   └ /v1/models, /v1/chat/completions (Bearer 인증)
```

- GPU: Kaggle 무료 `NvidiaTeslaT4` 중 **1장만 사용**(`--gpu 0 --parallel 1`, 16 GB VRAM).
- 엔진: Strata Terminal v0.2.42 / engine 0.1.94 (MIT). 커널이 설치부터 실행까지 자동 처리.
- 모델: `qwen4-35b-a3b` 계열 `GSQ-RCO-IQ2_S` (2.75 bpw, VRAM 최소 14 GiB, 컨텍스트 **256K**).
- 터널: Strata 내장 `--access cloudflare` (cloudflared quick tunnel) + API 키.
- 주간 쿼터: GPU 30시간/주. **QUEUED 대기 시간은 차감되지 않음.**
- 가장 큰 변수: **Kaggle T4 워커 큐**. 시작까지 30–60분 이상 걸릴 수 있음.

## 1. 준비물

| 항목 | 내용 |
|---|---|
| Kaggle 계정 | 무료. GPU 사용이 가능한 상태여야 함 |
| Kaggle API 토큰 | Kaggle → Settings → API → **Create New Token** → `kaggle.json` 다운로드 |
| PC | Windows PowerShell 기준(리눅스/macOS는 경로만 바꾸면 됨) |
| Python | 3.10+ (venv 사용) |
| 디스크(PC) | 수십 MB (모델은 Kaggle이 받음) |

> 커널이 받는 엔진+모델(~36 GB)은 Kaggle 컨테이너 디스크에 저장됩니다.

## 2. 초기 설정 (최초 1회)

```powershell
git clone <repo-url> kaggle-strata-opencode
cd kaggle-strata-opencode
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle
```

Kaggle 자격증명 배치:

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.kaggle" | Out-Null
Copy-Item "<다운로드>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 5
.\.venv\Scripts\kaggle.exe quota
```

- `~/.kaggle/kaggle.json` 은 비밀번호급 자격증명입니다. 절대 커밋/공유하지 마세요.
- PowerShell에서 한글/특수문자 오류가 나면 항상 먼저 `$env:PYTHONIOENCODING='utf-8'` 를 설정하세요. (cp949 크래시 방지)
- `kernel-metadata.json` 의 `id`/`title` 과 아래 명령의 `your-kaggle-username` 은 이 저장소 작성자 기준입니다.
  다른 Kaggle 계정을 쓴다면 `kernels/*/kernel-metadata.json` 의 `id`/`title` 을 `내아이디/<slug>` 로 바꾸세요.

## 3. 서버 커널 올리기 (Qwen4)

### 3.1 동시 세션 확인

Kaggle 무료 계정은 **동시 GPU 세션 2개**까지입니다. 벤치는 **하나씩 단독**으로 올리는 것을 권장합니다.

```powershell
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 10
```

> 이미 2개가 활성이면 push 시 `Maximum batch GPU session count of 2 reached` 오류가 납니다.
> 안 쓰는 커널은 `kaggle kernels delete <owner/slug> -y` 로 삭제하세요.

### 3.2 Push

```powershell
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4
.\.venv\Scripts\kaggle.exe kernels status your-kaggle-username/kaggle-strata-qwen4
```

### 3.3 RUNNING + 로그 감시

`kaggle kernels logs -f` 는 **서버가 살아있는 동안 끝나지 않습니다**(60초 heartbeat).
또 QUEUED 중에는 로그 API가 400을 반환합니다. `tools/watch_kernel.ps1` 이 두 가지를 처리합니다.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60
```

- `BENCH ...` 또는 `Traceback`/`RuntimeError` 가 로그에 나오면 종료됩니다. 백그라운드로 돌려도 됩니다.
- 상태 변화: `out\qwen4\status.txt`, 로그 원문: `out\qwen4\follow.txt`.
- **QUEUED가 30–60분 이상 걸릴 수 있습니다.** 기다리는 동안 GPU 쿼터는 소모되지 않으며, 재push해도 새치기는 되지 않습니다.
- 상태는 `kaggle kernels status <owner/slug>` 로 언제든 확인 가능: `QUEUED → RUNNING → COMPLETE/ERROR`.

### 3.4 로그에서 확인할 값

커널은 시작되면 자동으로 cloudflared와 Strata Terminal을 설치하고, 엔진+모델을 다운로드한 뒤
서버와 터널을 띄우고 다음을 출력합니다(모델 첫 로드 ~60초).

```
PUBLIC_URL=https://<random-words>.trycloudflare.com
OPENAI_BASE_URL=https://<random-words>.trycloudflare.com/v1
API_KEY=sk-strata-...
MODELS: {'object': 'list', 'data': [{'id': 'qwen4-35b-a3b-gsq-rco-iq2_s', ...}]}
BENCH chunks=... seconds=... TOK_S=...
heartbeat: serving
```

```powershell
Select-String -Path out\qwen4\follow.txt -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH'
```

- **`PUBLIC_URL` 과 `API_KEY` 는 커널을 새로 올릴 때마다 바뀝니다.** 매번 3.5와 5단계를 다시 하세요.

### 3.5 터널/API 동작 확인과 속도 측정

```powershell
curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  <PUBLIC_URL>/v1/models -H "Authorization: Bearer <API_KEY>"

$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
# 선택 인자: "<프롬프트>" <max_tokens>
```

## 4. OpenCode 연결

### 4.1 자동 설정 (권장)

```powershell
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <PUBLIC_URL> <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
```

이 스크립트가 하는 일:
1. `~/.config/opencode/opencode.json` 을 타임스탬프 백업
2. `providers["kaggle-qwen4"]` 의 `baseURL`/`apiKey`/모델 ID 갱신
3. 최상위 기본 모델을 `kaggle-qwen4/qwen4-35b-a3b` 로 설정
4. 새 `baseURL` 의 `/v1/models` 를 호출해 HTTP 200과 모델 ID 존재를 검증

### 4.2 수동 설정 예시

`~/.config/opencode/opencode.json` 의 `providers` 안에 추가:

```json
"kaggle-qwen4": {
  "name": "Kaggle GPU Qwen4 35B-A3B MoE (free T4, Strata + trycloudflare)",
  "package": "@opencode/ai/providers/openai-compatible",
  "settings": {
    "baseURL": "<PUBLIC_URL>/v1",
    "apiKey": "<API_KEY>"
  },
  "compatibility": {
    "reasoningField": "reasoning_content"
  },
  "models": {
    "qwen4-35b-a3b": {
      "modelID": "qwen4-35b-a3b-gsq-rco-iq2_s",
      "name": "Qwen4 35B-A3B MoE (Kaggle T4, Strata IQ2_S, 256K)",
      "capabilities": {
        "tools": true,
        "input": ["text"],
        "output": ["text"],
        "reasoning": { "supported": true, "effort": ["low", "medium", "high"] }
      },
      "limit": { "context": 262144, "input": 262144, "output": 8192 }
    }
  }
}
```

전체 예시는 [`examples/opencode-provider.example.json`](examples/opencode-provider.example.json) 참고.
최상위 `"model": "kaggle-qwen4/qwen4-35b-a3b"` 도 함께 설정합니다.
JSON 유효성 확인:

```powershell
.\.venv\Scripts\python.exe -c "import json,os; json.load(open(os.path.expanduser('~/.config/opencode/opencode.json'),encoding='utf-8')); print('ok')"
```

### 4.3 종단 검증

```powershell
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s "Reply with exactly: OPENCODE_KAGGLE_OK" 200
```

이후 OpenCode에서 `kaggle-qwen4/qwen4-35b-a3b` 모델을 선택해 대화합니다.

## 5. 사용 특성과 실측 성능 (2026-12-26)

| 모델 | Strata family / model | 결과 |
|---|---|---|
| Muse Glimmer 1.5 30B (llama.cpp IQ2_XS, 참고) | — | 1–2 tok/s (너무 느려 폐기) |
| **Qwen4-35B-A3B** | `qwen4-35b-a3b` / `GSQ-RCO-IQ2_S` | **840토큰/12.36초 ≈ 68 tok/s**, TTFT 0.5–1.3s |
| Muse Glimmer 1.5 30B (Strata) | `glimmer` / `GSQ-RCO-IQ2_XS` | GPU 큐 대기 44분 후 포기, 미측정 |
| Qwen3.8-Flash-Next | `qwen` / `Q2_0` | 커널 준비됨, 벤치 예정 |
| Inkling-2-Mini | `inkling-2-mini` / `SQ-10` | 커널 준비됨, 벤치 예정 |

- **Qwen4 기본은 추론(thinking) 모드**라 짧은 질문에도 추론 토큰을 수백 개 씁니다.
  - 끄기: 요청 body에 `"chat_template_kwargs": {"enable_thinking": false}` (검증: 4토큰 응답)
  - 줄이기: `"reasoning_effort": "low"` (Strata 지원). 예시: [`examples/chat-thinking-off.example.json`](examples/chat-thinking-off.example.json)
  - OpenCode에서 기본으로 끄려면 provider에 `"body": {"chat_template_kwargs": {"enable_thinking": false}}` 추가 (현재 기본은 켜짐)
- 서버 컨텍스트: `262144` 토큰. OpenCode provider limit: context 262144, output 8192.
- Cloudflare quick tunnel은 약 100초 무응답 시 524를 냅니다. OpenCode는 스트리밍을 쓰므로 괜찮지만,
  테스트는 항상 `"stream": true` 로 하세요.

## 6. 세션 운영

- 커널 최대 실행 시간 **12시간**. 끝나면 터널과 키도 죽습니다.
- GPU 쿼터 주 30시간 (`kaggle quota` 의 `refreshAt` 확인). QUEUED 대기는 차감되지 않음.
- 무료 동시 GPU 세션 **2개**. 벤치는 하나씩 단독으로.

### 재시작(터널 URL/키 회전)

```powershell
# 1) 기존 커널 정지 (CLI에 stop이 없어 delete가 세션을 종료; 터널은 HTTP 530이 됨)
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y
# 2) 다시 push
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4
# 3) 감시
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60
# 4) 새 PUBLIC_URL/API_KEY로 OpenCode 갱신
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <새 PUBLIC_URL> <새 API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
```

> 삭제한 슬러그 재사용이 거부되면 `kernel-metadata.json` 의 `id`/`title` 을 새 이름으로 바꾸세요.

## 7. 다른 모델로 바꾸기

`kernels/` 의 다른 폴더를 그대로 쓰면 됩니다. **한 번에 하나만**: 이전 커널 삭제 → 다음 커널 push.

| 모델 | 폴더 | family / model | 크기·요구 | 비고 |
|---|---|---|---|---|
| Qwen4-35B-A3B | `kaggle-strata-qwen4` | `qwen4-35b-a3b` / `GSQ-RCO-IQ2_S` | ~36 GB, VRAM 최소 14 GiB | **검증, 68 tok/s** |
| Qwen3.8-Flash-Next | `kaggle-strata-qwen38` | `qwen` / `Q2_0` | 다운로드 66.4 GB, arena 34 GB, 권장 RAM 48 GB | Kaggle 디스크/RAM 부족 시 `coder`/`IQ1_M`(58.4 GB) 또는 `gyro`/`Gyro-S`(58.5 GB) 시도 |
| Inkling-2-Mini | `kaggle-strata-inkling` | `inkling-2-mini` / `SQ-10` | 10.47 GB `.strata` | 12 GiB 카드 100% VRAM 빌드, DFlash2 포함. `SQ-15`(14.35 GB)는 T4에서 경계선 |
| Muse Glimmer 1.5 30B | `kaggle-strata-glimmer` | `glimmer` / `GSQ-RCO-IQ2_XS` | ~10 GiB | 덴스 30B |

새 모델 커널을 만들려면 폴더를 복사한 뒤 세 곳을 바꿉니다.
1. `serve_strata.py` 의 `STRATA_FAMILY` 기본값
2. `serve_strata.py` 의 `STRATA_MODEL` 기본값
3. `kernel-metadata.json` 의 `id` 와 `title`

Qwen4 대안 빌드: `GSQ-RCO-Q3_K_XXS`(15 GiB), `GSQ-RCO-Q2_K_XL`(15 GiB), `UD-IQ3_XXS`(16 GiB).
T4 16GB에서는 빠듯하거나 느려질 수 있어 `GSQ-RCO-IQ2_S` 가 기본입니다.

### 커널이 실제로 실행하는 명령

```bash
~/.local/bin/strata launch \
  --family <FAMILY> --model <MODEL> \
  --gpu 0 --parallel 1 --vision off --context 256k \
  --access cloudflare --port 8080 \
  --new-key --yes --no-tui
```

- `--access cloudflare` 가 cloudflared를 찾아 quick tunnel을 띄웁니다(`STRATA_CLOUDFLARED` 로 경로 지정).
- `--new-key` 필수: 키가 없으면 터널 호스트가 DNS rebinding 보호에 막혀 `403 forbidden ... DNS rebinding protection` 이 납니다.
  키가 있으면 이 검사가 꺼지고, 대신 모든 요청에 `Authorization: Bearer <key>` 가 필요합니다.
- 키 확인: `strata launch --show-key`.
- `--no-tui` 실행이 끝나도 서버는 백그라운드에서 계속 돕니다. 커널 스크립트가 60초마다 heartbeat를 찍습니다.

## 8. 트러블슈팅

| 증상 | 원인 / 해결 |
|---|---|
| 계속 `QUEUED` | Kaggle 무료 T4 워커 대기. 30–60분+ 걸릴 수 있고 쿼터는 차감 안 됨. 재push해도 새치기 안 됨 |
| `logs -f` 가 타임아웃처럼 안 끝남 | 서버가 살아있는 동안 계속 스트리밍하는 게 정상. `watch_kernel.ps1` 처럼 `BENCH` 패턴에서 빠져나오게 할 것 |
| QUEUED 중 로그 파일이 비어 있음 / `400 Bad Request ... /logs/stream` | QUEUED 중에는 로그 스트림 API가 400을 반환. RUNNING 이후에만 로그를 따라갈 것 |
| `403 forbidden ... DNS rebinding protection` | `--no-api-key` 로 띄운 경우. `--new-key` 로 띄우고 Bearer 키 사용 |
| `401 Unauthorized` (키 발급 후 로컬 `/v1/models` 실패) | 키 설정 후에는 로컬 폴링/벤치에도 `Authorization: Bearer <key>` 필요 (최신 `serve_strata.py` 는 헤더 포함) |
| `Maximum batch GPU session count of 2 reached` | 동시 GPU 세션 2개 초과. 안 쓰는 커널을 `kaggle kernels delete <owner/slug> -y` 로 삭제 |
| `'cp949' codec can't encode character ...` | PowerShell 인코딩. `$env:PYTHONIOENCODING='utf-8'` 설정 후 재실행 |
| 터널 `HTTP 530` | 커널 종료 또는 12시간 세션 만료. 재시작 절차 수행 |
| 비스트리밍 요청이 524/타임아웃 | Cloudflare quick tunnel 100초 제한. `"stream": true` 사용 |
| `kaggle kernels status ... 404 Not Found` | 슬러그 오타 또는 삭제된 커널. `kaggle kernels list --mine` 으로 확인 |
| 커널이 `ERROR` | 완료된 커널은 `kaggle kernels logs <owner/slug>` (without `-f`) 로 전체 로그 확인. 다운로드 실패/디스크 부족 확인 |
| Qwen3.8 Q2_0 다운로드/로드 실패 | Kaggle 디스크/RAM 한계 가능. `serve_strata.py` 의 `STRATA_MODEL`/`STRATA_FAMILY` 를 `IQ1_M`/`coder` 또는 `Gyro-S`/`gyro` 로 변경 |
| OpenCode가 옛 URL을 호출 | 재시작 시 URL/키가 회전. `update_opencode_provider.py` 재실행 후 OpenCode 재시작 |

## 9. 보안 주의

- `~/.kaggle/kaggle.json`, `~/.config/opencode/opencode.json`(API 키 포함), 커널 로그의 `API_KEY` 는 비밀값입니다. 저장소/외부에 공유하지 마세요.
- Strata API 키는 터널이 살아있는 동안만 유효합니다. 커널을 내리면 폐기되고, 재시작 시 새 키가 발급됩니다.
- 터널은 공개 URL이지만 Bearer 키 없이는 `/v1/*` 이 열리지 않습니다. 키 노출 시 커널을 삭제·재시작해 회전하세요.
- `kernel-metadata.json` 의 `is_private: true` 를 유지하세요.
- 이 저장소에는 비밀값이 없습니다. 로그/백업/`kaggle.json`/`.venv` 는 `.gitignore` 로 제외됩니다.

## 10. 복사-붙여넣기 체크리스트

```powershell
cd <저장소 폴더>
$env:PYTHONIOENCODING='utf-8'

# (최초 1회)
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle
Copy-Item "<다운로드>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 5

# 서버 push
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4

# RUNNING + BENCH 감시 (별도 터미널 권장)
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60

# 로그에서 확인
Select-String -Path out\qwen4\follow.txt -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH'

# OpenCode 연결 + 검증
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <PUBLIC_URL> <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s

# 실측
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s

# 종료
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y
```

## 11. 저장소 구성

```
kaggle-strata-opencode/
├─ README.md / README.ko.md / README.ja.md / README.zh-TW.md / README.zh-CN.md
├─ docs/
│  ├─ INSTALL_AND_USE_256K.md    처음부터 설치 + OpenCode/API 지시서 (영문)
│  ├─ INSTALL_AND_USE_256K.ko.md 처음부터 설치 지시서 (한국어)
│  ├─ SETUP_256K.md              Kaggle + Colab 256K 설정 지시서 (영문)
│  └─ SETUP_256K.ko.md           256K 설정 지시서 (한국어)
├─ kernels/
│  ├─ kaggle-strata-qwen4/     Qwen4-35B-A3B (qwen4-35b-a3b / GSQ-RCO-IQ2_S) — 기본, CONTEXT 256k
│  ├─ kaggle-strata-qwen38/    Qwen3.8-Flash-Next (qwen / Q2_0)
│  ├─ kaggle-strata-inkling/   Inkling-2-Mini (inkling-2-mini / SQ-10) — CONTEXT 256k
│  └─ kaggle-strata-glimmer/   Muse Glimmer 1.5 (glimmer / GSQ-RCO-IQ2_XS)
├─ colab/
│  ├─ serve_strata_colab.py / colab_launch_server.py / colab_stop_server.py
│  ├─ colab_poll.py / colab_probe.py / colab_auth_helper.py
│  └─ update_opencode_colab.py
├─ tools/
│  ├─ watch_kernel.ps1             QUEUED→RUNNING 감시 + 로그 tail
│  ├─ measure_stream.py            스트리밍 tok/s · TTFT · usage 측정
│  ├─ long_context_probe.py        32K 초과 프롬프트 + 비밀 문구 회상 테스트
│  └─ update_opencode_provider.py  OpenCode provider 갱신/백업/검증
├─ examples/
│  ├─ opencode-provider.example.json
│  ├─ opencode-provider-colab.example.json
│  └─ chat-thinking-off.example.json
├─ .gitignore
└─ LICENSE
```

## 12. 참고 / 라이선스

- Strata Terminal/engine: MIT — <https://github.com/Niko1221/Strata> (이 저장소는 Strata를 설치·실행만 하며 그 코드를 포함하지 않습니다.)
- Qwen4-35B-A3B, Glimmer, Qwen3.8-Flash-Next, Inkling-2-Mini 가중치의 라이선스는 각 모델/배포처를 따릅니다.
- 이 저장소의 스크립트와 문서: MIT ([`LICENSE`](LICENSE)).
