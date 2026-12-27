# 安裝與使用 — Kaggle + Google Colab 的 Strata 256K（OpenCode + API）

[English](INSTALL_AND_USE_256K.md) | [한국어](INSTALL_AND_USE_256K.ko.md) | [日本語](INSTALL_AND_USE_256K.ja.md) | **繁體中文** | [简体中文](INSTALL_AND_USE_256K.zh-CN.md)

從頭安裝到使用：在 Google 免費 GPU 上用 **Strata** 引擎提供 **256K 上下文**模型，
並從 **OpenCode** 或任何 **OpenAI 相容 API** 用戶端使用。兩個已驗證的設定：

| 路徑 | 免費硬體（2026-12-26） | 模型 | 上下文 | 實測 |
|---|---|---|---|---|
| **Kaggle** | 2 張 Tesla T4 15 GiB VRAM、RAM 約 29 GB（只用 **1 張**） | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | **256K** | 32K 基線 **約 68 tok/s**；256K 核心在免費 T4 佇列中 QUEUED 75 分鐘以上，基準測試待完成 |
| **Colab** | Tesla T4 15 GiB VRAM、**RAM 12 GiB** | Inkling-2-Mini `SQ-10` | **256K** | **20.37–20.58 tok/s**，首個 token 約 1 秒，43,265 個 token 記憶測驗通過 |

> 詳細故障排除與記憶體規劃數字：[`SETUP_256K.md`](SETUP_256K.md) / [`SETUP_256K.ko.md`](SETUP_256K.ko.md)。Kaggle 基礎操作手冊：[`../README.md`](../README.md)。
>
> **一次只做一個：** GPU 工作階段 / 基準測試一次只跑一個。開始 Kaggle 核心前先停止 Colab，反之亦然。

---

## 0. 你會得到什麼

```
[你的 PC]                        [免費 GPU 工作節點]              [網際網路]
Python venv + kaggle CLI  push    Kaggle 核心 / Colab 執行階段     Cloudflare 快速通道
~/.kaggle/kaggle.json ─────────▶  ├ Strata Terminal（無需 sudo） ──▶ https://<random>.trycloudflare.com
google-colab-cli OAuth         ──▶  ├ strata launch --context 256k
OpenCode (~/.config/opencode)  ◀──┤  └ /v1/models、/v1/chat/completions（Bearer 金鑰）
  kaggle-qwen4 / colab-inkling
```

- 每個請求都需要 `Authorization: Bearer <API_KEY>`（Strata 的 `--new-key`）。
- 通道 URL **與** 金鑰在每次重啟時都會輪換 — 每次都要從日誌重新讀取。
- 請始終以 `"stream": true` 測試（Cloudflare 快速通道會在約 100 秒無資料時中斷非串流請求）。

---

## 1. 為什麼這些模型適合 Google 的免費硬體

Google 免費方案目前提供 **Tesla T4**（VRAM 15 GiB）。兩個平台的差異主要在主機 RAM，決定了模型選擇：

| | Colab 免費 | Kaggle 免費 |
|---|---|---|
| VRAM | T4 15 GiB | T4 15 GiB 2 張（核心只用 **1 張**） |
| RAM | **12 GiB** | **約 29 GB** |
| 磁碟 | 約 113 GB | 充裕 |

依 Strata 自身規劃器（Terminal 0.1.95，`strata_control/inkling_fit.py`、`qwen4_fit.py`）：

- **Inkling-2-Mini `SQ-10`**（`.strata` 10.47 GB，專家 100% 在 VRAM）→ 適合 Colab：
  在 256K 時全域 KV 池為 **4.295 GB（FP8）**，卸載到主機 RAM
  （`--kv-offload auto`，固定 4.29 GiB）；規劃器判定 `fits: True, refuse: False`。
  實測：GPU 12,999 MiB / 15,360 MiB，主機 RAM 可用 10,076 MiB。
- **Qwen4-35B-A3B `GSQ-RCO-IQ2_S`**（下載約 36 GB，VRAM + RAM 混合，最低 VRAM 14 GiB）→ 適合 Kaggle：
  在 256K 時 KV / 狀態為 **2.949 GiB**（int8）；引擎在 VRAM 中保留
  32,768 個 token 的視窗（0.693 GiB），並將 **2.578 GiB** 溢位到主機 RAM
  （`kv_spill_plan` → `hot_expert_floor`）。在 Colab 的 12 GiB RAM 上太緊張。
- **Qwen3.8-Flash-Next `Q2_0`** 建議 RAM 48 GB / arena 34 GB → 從免費方案中 **排除**
  （核心附作參考；備用方案為 `coder/IQ1_M`、`gyro/Gyro-S`）。

啟動指令（兩個平台共通，僅 family / model / port 不同）：

```bash
~/.local/bin/strata launch \
  --family <FAMILY> --model <MODEL> \
  --gpu 0 --parallel 1 --vision off --context 256k \
  --access cloudflare --port <8080|8081> \
  --new-key --yes --no-tui
```

- `--context 256k` = 262,144 個 token（兩個 family 的上下文選單都有 256K）。
- Colab 虛擬機器上 **8080 連接埠已被 `node` 程序佔用**，因此 Colab 請用 **8081**。
- `--new-key` 為必填：沒有金鑰時，通道主機名稱會在 Strata 的 DNS 重新綁定檢查中失敗
  （`403 forbidden … DNS rebinding protection`）。

---

## 2. 前置需求

| 項目 | 備註 |
|---|---|
| Kaggle 帳號 | 免費、已啟用 GPU（手機驗證） |
| Google 帳號 | 免費，首次 OAuth 時在瀏覽器接受 Colab 服務條款 |
| 電腦 | Windows 11 + PowerShell（已測試），或 Linux/macOS（僅需調整路徑） |
| Python | 3.10+（Windows 上以 3.14 測試） |
| 本地磁碟 | 數百 MB（venv）；模型只下載到遠端工作節點 |

## 3. 初次安裝（只做一次）

```powershell
git clone <repo-url> kaggle-strata-opencode
cd kaggle-strata-opencode

# 兩個環境：Kaggle / 工具 與 Colab CLI
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle

python -m venv .venv-colab
.\.venv-colab\Scripts\python.exe -m pip install --upgrade pip google-colab-cli
.\.venv-colab\Scripts\colab.exe version          # Version: 0.8.1
```

### 3.1 Kaggle 憑證

Kaggle → **Settings → API → Create New Token** → 下載 `kaggle.json`。

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.kaggle" | Out-Null
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"

$env:PYTHONIOENCODING = 'utf-8'   # 避免 Windows cp949 編碼崩潰
.\.venv\Scripts\kaggle.exe whoami
.\.venv\Scripts\kaggle.exe quota   # 免費方案：GPU 每週 30.00 小時
```

`~/.kaggle/kaggle.json` 是密碼等級的秘密 — 絕對不要提交或分享。

### 3.2 Colab CLI 首次 OAuth（瀏覽器一次性授權）

預設 `oauth2` 流程為 **遠端複製貼上** 流程（印出 URL，在 `Enter the authorization code:`
處等待；權杖存入作業系統金鑰圈）。

```powershell
# 最簡單：互動式終端機
.\.venv-colab\Scripts\colab.exe sessions
# 開啟印出的 https://accounts.google.com/... URL，登入並核准
# （若出現「未驗證應用程式」請選 Advanced -> Go to ...），再貼上代碼
```

或使用輔助工具（適合腳本 / 代理）：

```powershell
# 終端機 1：驅動 CLI，將 URL 寫入 colab-auth\url.txt（最多等 15 分鐘）
.\.venv-colab\Scripts\python.exe .\colab\colab_auth_helper.py colab-auth .\.venv-colab\Scripts\colab.exe sessions

# 終端機 2：等待期間
Get-Content .\colab-auth\url.txt
Set-Content -Path .\colab-auth\code.txt -Value '<authorization-code>' -Encoding ascii

.\.venv-colab\Scripts\colab.exe whoami   # 電子郵件 + 權限 + 過期時間
.\.venv-colab\Scripts\colab.exe usage    # 免費帳號：Current balance: 0.00 compute units
```

- 權杖存放在作業系統金鑰圈（Windows：憑證管理員）。儲存庫不會產生權杖檔案。
- `colab-auth/` 與 `.venv-colab/` 已列入 `.gitignore`。
- 官方僅支援 Linux/macOS；Windows 11 + Python 3.14 venv 測試可運作。

---

## 4. Kaggle — Qwen4-35B-A3B 256K

### 4.1 Push 與監控

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 10
# 一次只做一個：先刪除先前的 GPU 核心（刪除 = 停止；沒有停止指令）
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y   # 若存在

# kernels/kaggle-strata-qwen4/serve_strata.py 預設 CONTEXT="256k"
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4

# 另一個終端機 / 背景：QUEUED -> RUNNING 監視 + 日誌追蹤
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4-256k -MaxMinutes 240
```

- `QUEUED` 等待不消耗額度，但免費 T4 工作節點佇列可能超過 75 分鐘（2026-12-26 實測）。
  重新 push 不會跳躍佇列。
- 監視器在 `BENCH ...` 或錯誤時結束，並將日誌寫入 `out\qwen4-256k\follow.txt`。

### 4.2 讀取端點並驗證 256K

```powershell
Select-String -Path out\qwen4-256k\follow.txt -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH|heartbeat' | Select-Object -First 8

$url = '<日誌中的 PUBLIC_URL>'
$key = '<日誌中的 API_KEY>'

curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  "$url/v1/models" -H "Authorization: Bearer $key"
# 預期："max_model_len": 262144, "context_length": 262144, "n_ctx": 262144
```

### 4.3 基準測試

```powershell
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s `
  "Write a clear explanation of how GPU memory bandwidth affects LLM token generation speed. About 400 words." 700

# 約 36K 個 token 的提示詞：必須超過舊 32K 上限並記住開頭的暗號
.\.venv\Scripts\python.exe tools\long_context_probe.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s 3600 64
```

`long_context_probe.py` 只有在 `prompt_tokens > 32768` **且** 答案中有暗號時才會回報 `OK=True`。

### 4.4 連接 OpenCode

```powershell
.\.venv\Scripts\python.exe tools\update_opencode_provider.py $url $key qwen4-35b-a3b-gsq-rco-iq2_s
# 提供者 kaggle-qwen4，別名 qwen4-35b-a3b -> modelID qwen4-35b-a3b-gsq-rco-iq2_s
# baseURL <url>/v1、apiKey、reasoningField reasoning_content、上下文上限 262144
# 備份 ~/.config/opencode/opencode.json 並驗證 GET /v1/models
```

手動替代：[`examples/opencode-provider.example.json`](../examples/opencode-provider.example.json)。

### 4.5 重新啟動 / 停止 / 登出

```powershell
# 重新啟動（URL / 金鑰輪換）：刪除 -> push -> 監控 -> 重新執行 update_opencode_provider.py
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y

# 登出：停用 CLI 憑證（改回 kaggle.json 即可重新登入）
Move-Item "$env:USERPROFILE\.kaggle\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json.disabled" -Force
```

---

## 5. Google Colab — Inkling-2-Mini `SQ-10` 256K

### 5.1 啟動免費 T4 執行階段並探測

```powershell
$colab = ".\.venv-colab\Scripts\colab.exe"
& $colab new -s strata-t4 --gpu T4      # -> Session READY（免費，0.00 compute units）
& $colab status -s strata-t4            # Hardware: T4 | Variant: GPU | Status: IDLE
& $colab exec -s strata-t4 -f .\colab\colab_probe.py
```

預期探測結果：`Tesla T4, 15360 MiB`、`Mem: 12Gi`、磁碟 `113G`、Python 3.13、
`strata: None`、`cloudflared: None`。若得到僅 CPU 的執行階段，請停止並稍後再試 —
免費 T4 的可用性並不保證。

### 5.2 以 256K 上下文啟動 Strata

`colab/serve_strata_colab.py` 會下載 cloudflared、安裝 Strata Terminal，接著執行
`strata launch … --context 256k --port 8081 --new-key …`，用 `strata launch --show-key`
擷取 `API_KEY`，等待 `/v1/models`，印出 `MODELS:` / `BENCH`，並每 60 秒 heartbeat。
啟動器以 **分離（detached）** 方式啟動伺服器（日誌：
`/content/strata-colab.log`、`/content/strata-work/strata-launch.log`）。

```powershell
# 啟動器以路徑執行，因此先上傳到 /content/serve_strata_colab.py
& $colab upload -s strata-t4 .\colab\serve_strata_colab.py /content/serve_strata_colab.py

# 分離啟動（立即返回："launched pid ... log /content/strata-colab.log"）
& $colab exec -s strata-t4 -f .\colab\colab_launch_server.py

# 迴圈輪詢，直到出現 PUBLIC_URL / API_KEY / MODELS / BENCH（冷啟動約 6–7 分鐘，熱重啟約 4 分鐘）
& $colab exec -s strata-t4 -f .\colab\colab_poll.py
```

呼叫之間 `colab status` 顯示 `IDLE` 是正常的 — 分離伺服器仍在執行。

### 5.3 驗證、基準測試、長上下文探測

```powershell
$url = '<輪詢中的 PUBLIC_URL>'
$key = '<輪詢中的 API_KEY>'

curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  "$url/v1/models" -H "Authorization: Bearer $key"
# 預期：id inkling-2-mini-sq-10，max_model_len / context_length / n_ctx = 262144

.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key inkling-2-mini-sq-10 `
  "Count from 1 to 20, one number per line." 200
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key inkling-2-mini-sq-10 `
  "Write a clear explanation of how GPU memory bandwidth affects LLM token generation speed. About 400 words." 700
.\.venv\Scripts\python.exe tools\long_context_probe.py "$url/v1" $key inkling-2-mini-sq-10 3600 64
```

256K 驗證結果（2026-12-26）：20.58 tok/s（首個 token 0.96 秒）、20.37 tok/s
（首個 token 0.98 秒）；長上下文探測：prompt 43,265 個 token，首個 token 113.49 秒
（預填約 381 tok/s），暗號回憶成功，`OK=True`。

### 5.4 連接 OpenCode

```powershell
.\.venv\Scripts\python.exe .\colab\update_opencode_colab.py $url $key inkling-2-mini-sq-10
# 提供者 colab-inkling，別名 inkling-2-mini -> modelID inkling-2-mini-sq-10
# baseURL <url>/v1、apiKey、reasoningField reasoning_content、上下文上限 262144
```

手動替代：[`examples/opencode-provider-colab.example.json`](../examples/opencode-provider-colab.example.json)。

### 5.5 重新啟動 / 停止 / 登出

```powershell
# 在同一執行階段重新啟動（停止目前 Strata，以 256K 重新啟動，輪詢新 URL / 金鑰）
& $colab exec -s strata-t4 -f .\colab\colab_stop_server.py
& $colab exec -s strata-t4 -f .\colab\colab_launch_server.py
& $colab exec -s strata-t4 -f .\colab\colab_poll.py

# 全部停止（釋放 GPU），再登出
& $colab exec -s strata-t4 -f .\colab\colab_stop_server.py
& $colab stop -s strata-t4
& $colab sessions
& $colab logout          # 清除本地 OAuth2 權杖
```

---

## 6. API 使用（兩個平台共通）

Base URL：`https://<random-words>.trycloudflare.com/v1` · 標頭：`Authorization: Bearer <API_KEY>`

### 6.1 列出模型

```powershell
curl.exe -s -m 30 <BASE_URL>/models -H "Authorization: Bearer <API_KEY>"
```

### 6.2 聊天補全（建議串流）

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

請使用該平台提供的模型 ID（Colab 為 `inkling-2-mini-sq-10`）。回應以 SSE `data: {...}`
區塊串流；啟用 `stream_options.include_usage` 時，最後一區塊會帶 `usage`。

### 6.3 Thinking 控制

兩個模型預設都是 thinking 模式（`reasoning_content` 區塊先於 `content`）。要減少短提示詞的
reasoning token：

```json
"chat_template_kwargs": {"enable_thinking": false}
```

或降低強度：

```json
"reasoning_effort": "low"
```

範例：[`examples/chat-thinking-off.example.json`](../examples/chat-thinking-off.example.json)。
在 OpenCode 中，可在提供者加入 `"body": {"chat_template_kwargs": {"enable_thinking": false}}`
以預設停用 thinking（範例中目前預設啟用）。

### 6.4 實用上限

- 輸入上下文：**262,144 個 token**（OpenCode 範例的 `limit.input`）。
- 輸出：伺服器報告最多 262,136 個輸出 token，但請使用合理值（200–4,096）—
  生成速度約 20 tok/s（Colab）/ 約 68 tok/s（Kaggle 32K 基線）。
- 長提示詞：在 256K 下 T4 的預填很慢（Colab 實測 43K 個 token 約 381 tok/s；
  主機 KV 溢位另加 PCIe 成本）。超過 32K 的提示詞請預留幾分鐘。

### 6.5 常見錯誤

| 症狀 | 原因 / 解決方法 |
|---|---|
| `401 Unauthorized` | Bearer 金鑰遺失 / 錯誤。金鑰在每次重啟時都會輪換 — 從日誌或 `strata launch --show-key` 重新讀取 |
| `403 … DNS rebinding protection` | 未以 `--new-key` 啟動。請以 `--new-key` 重新啟動，且每個請求都帶 Bearer 金鑰 |
| `524` / 超時（非串流） | Cloudflare 快速通道約 100 秒限制。請使用 `"stream": true` |
| `HTTP 530` | 工作階段 / 核心已停止或過期（Kaggle 12 小時；Colab 執行階段停止 / 被回收）。重新啟動後再重新執行 OpenCode 更新腳本 |
| `max_model_len` 為 32768 | 目前是 32K 啟動。請以 `--context 256k`（`CONTEXT="256k"`）重新啟動 |

---

## 7. OpenCode 使用

- 選擇提供者模型：`kaggle-qwen4/qwen4-35b-a3b`（Kaggle）或
  `colab-inkling/inkling-2-mini`（Colab）。更新腳本會將其設為預設模型。
- 編輯 `~/.config/opencode/opencode.json` 後請重新啟動 OpenCode。
- 通道 URL / 金鑰變更時，重新執行對應的更新腳本（§4.4 / §5.4）— 舊 URL 會回 530，舊金鑰會回 401。
- 手動編輯後驗證 JSON：

```powershell
.\.venv\Scripts\python.exe -c "import json,os; json.load(open(os.path.expanduser('~/.config/opencode/opencode.json'),encoding='utf-8')); print('ok')"
```

---

## 8. 實測結果（2026-12-26）

所有結果皆經 Cloudflare 快速通道串流測量。

| 平台 | 模型 | 上下文 | 測試 | 首個 token | 總時間 | 完成 | 速度 |
|---|---|---|---|---|---|---|---|
| Kaggle T4 | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | 32K | 基線 | 0.5–1.3 秒 | 12.36 秒 | 840 | **約 68 tok/s** |
| Kaggle T4 | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | **256K** | 免費 T4 佇列 QUEUED 75 分鐘以上 | _pending_ | _pending_ | _pending_ | _pending_ |
| Colab T4 | Inkling-2-Mini `SQ-10` | 32K | 短 / 700 個 token | 0.94–1.02 秒 | 4.17–4.39 秒 / 33.0–34.3 秒 | 117 / 700 | 20.1–21.8 tok/s |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | 數 1–20 | **0.96 秒** | **4.42 秒** | 117 | **20.58 tok/s** |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | 約 400 字的解釋 | **0.98 秒** | **33.87 秒** | 700 | **20.37 tok/s** |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | 43,265 個 token 的暗號回憶 | **113.49 秒** | 116.72 秒 | 62 | OK=True |

- **Colab 32K → 256K：** 解碼速度幾乎不變（約 20.5 tok/s）；成本在於預填
  （主機 KV 溢位）與固定約 4.3 GiB 主機 RAM。
- **Kaggle 256K：** 核心預設為 256K，但 2026-12-26 的免費 T4 佇列讓它 `QUEUED` 超過
  75 分鐘（等待期間不消耗額度）。佇列較短時請用 `tools/watch_kernel.ps1` 重新 push 並監控。

---

## 9. 故障排除

| 症狀 | 解決方法 |
|---|---|
| Kaggle 一直 `QUEUED` | 免費 T4 工作節點佇列；30–60 分鐘以上（實測 75 分鐘以上）屬正常。不消耗額度；重新 push 不會跳佇列 |
| Kaggle 256K 啟動時 OOM | 確認 `kaggle kernels logs <owner/slug>`（結尾不加 `-f`）。在啟動清單中嘗試 `--kv q4_0`（KV 約 1.72 GiB），或退回 `CONTEXT="128k"` |
| Colab `strata launch` 以程式碼 6 / "address already in use" 結束 | Colab 虛擬機器上 8080 已被 `node` 佔用。腳本使用 **8081** |
| Colab `SyntaxError: invalid non-printable character U+FEFF` | 本地腳本以 **含 BOM** 的 UTF-8 儲存（Windows PowerShell 5.1 的 `Set-Content -Encoding UTF8`）。請以無 BOM 的 UTF-8 儲存 |
| Colab 首次 `colab sessions` 停在 "Enter the authorization code:" | OAuth 遠端複製貼上流程。開啟 URL 並核准後貼上代碼 — 或使用 `colab/colab_auth_helper.py`（§3.2）。代碼很快過期 |
| Colab `colab new --gpu T4` 得到僅 CPU 的執行階段 | 免費 T4 無空位。用 `colab status -s strata-t4` + `colab exec -f colab/colab_probe.py` 檢查 `nvidia-smi`；停止後稍後再試 |
| Colab 256K 啟動時 OOM / 執行階段死亡 | RAM 12 GiB 中固定約 4.3 GiB 主機 KV。請使用全新工作階段；仍不行則在 `colab_launch_server.py` 中退回 `CONTEXT="128k"` |
| 伺服器執行中 `colab status` 仍顯示 `IDLE` | 呼叫之間的正常狀態 — 分離伺服器仍在執行。請用 `colab_poll.py` / `/v1/models` 確認 |
| `long_context_probe.py` 回報 `OK=False` | 確認 `prompt_tokens`；若 ≤ 32768，表示伺服器不是 256K。確認 `/v1/models` 是否顯示 `max_model_len: 262144`，編輯 `CONTEXT` 後重新啟動 |

---

## 10. 安全性與 Colab 免費方案條款

- `PUBLIC_URL` + `API_KEY`、`~/.kaggle/kaggle.json`、`~/.config/opencode/opencode.json`
  （含備份）、`colab-auth/`、`out/`、`colab-output/` 都是秘密 / 本地狀態 —
  已由 `.gitignore` 排除。絕對不要提交含有有效 URL / 金鑰的日誌。
- Colab OAuth 權杖存放在作業系統金鑰圈；`colab-auth/code.txt` 為一次性，使用後請刪除。
- **Colab 免費方案（0 compute unit）：** Google 的 FAQ 禁止諸多事項，包括繞過筆記本
  UI 以主要透過網頁 UI 互動、使用 SSH shell / 遠端桌面等遠端控制、與互動式計算無關的
  檔案託管 / 媒體傳送或其他網路服務，以及連接遠端代理。違反者可能使執行階段 **不經
  警告即被終止**。請將 Colab 路徑視為短時間互動 / 實驗用途，而非全天候 24/7 後端 —
  持續服務請以 Kaggle（公開每週 30 小時、核心 API、RAM 約 29 GB）為主。

---

## 11. 儲存庫結構

```
kaggle-strata-opencode/
├─ README.md / README.ko.md / README.ja.md / README.zh-TW.md / README.zh-CN.md
├─ docs/
│  ├─ INSTALL_AND_USE_256K.md    ← 本指南（English）
│  ├─ INSTALL_AND_USE_256K.ko.md ← 韓文版
│  ├─ INSTALL_AND_USE_256K.ja.md ← 日文版
│  ├─ INSTALL_AND_USE_256K.zh-TW.md ← 本指南（繁體中文）
│  ├─ INSTALL_AND_USE_256K.zh-CN.md ← 简体中文版
│  ├─ SETUP_256K.md              ← Kaggle + Colab 256K 設定指南（English）
│  └─ SETUP_256K.ko.md           ← 韓文版
├─ kernels/
│  ├─ kaggle-strata-qwen4/       Qwen4-35B-A3B (qwen4-35b-a3b / GSQ-RCO-IQ2_S) — CONTEXT 256k
│  ├─ kaggle-strata-inkling/     Inkling-2-Mini (inkling-2-mini / SQ-10) — CONTEXT 256k
│  ├─ kaggle-strata-qwen38/      Qwen3.8-Flash-Next (qwen / Q2_0) — 需要 RAM 48 GB
│  └─ kaggle-strata-glimmer/     Muse Glimmer 1.5 (glimmer / GSQ-RCO-IQ2_XS)
├─ colab/
│  ├─ serve_strata_colab.py      Strata + cloudflared 執行器 (256K, 連接埠 8081)
│  ├─ colab_launch_server.py     分離啟動器 (inkling-2-mini / SQ-10 / 256k / 8081)
│  ├─ colab_stop_server.py       停止伺服器
│  ├─ colab_poll.py / colab_probe.py / colab_auth_helper.py
│  └─ update_opencode_colab.py   OpenCode 提供者 "colab-inkling"
├─ tools/
│  ├─ watch_kernel.ps1           QUEUED -> RUNNING 監視 + 日誌追蹤
│  ├─ measure_stream.py          串流 tok/s、首個 token、usage 測量
│  ├─ long_context_probe.py      超過 32K 的提示詞 + 暗號回憶測試
│  └─ update_opencode_provider.py  OpenCode 提供者 "kaggle-qwen4"
├─ examples/
│  ├─ opencode-provider.example.json
│  ├─ opencode-provider-colab.example.json
│  └─ chat-thinking-off.example.json
├─ .gitignore
└─ LICENSE
```
