# Kaggle 免費 GPU + Strata + OpenCode

[English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | **繁體中文** | [简体中文](README.zh-CN.md)


在 Kaggle 免費 T4 GPU 上以 **Strata** 引擎服務 **Qwen4-35B-A3B**（MoE），
透過 Strata 內建的 Cloudflare 快速通道對外開放，並以 OpenAI 相容 API 連接到 **OpenCode**
的完整操作手冊。實測結果（2026-12-26）：**約 68 tok/s**，首個 token 0.5–1.3 秒。


## 📋 本倉庫包含的內容

本倉庫按 4 個系列組織。每個 API 系列的指南在開頭都寫明
**數據條件（提示詞訓練 / 保留）**和 **OpenCode 的數據條件**。

### 免費 API 系列

1. **Gemini（免費 API）** — [docs/RUN_GEMINI.md](docs/RUN_GEMINI.md)
2. **NVIDIA NIM（免費開發者）** — [docs/RUN_NVIDIA.md](docs/RUN_NVIDIA.md)
3. **Groq（免費）** — [docs/RUN_GROQ.md](docs/RUN_GROQ.md)
4. **OpenRouter（免費模型）** — [docs/RUN_OPENROUTER.md](docs/RUN_OPENROUTER.md)
5. **Cloudflare Workers AI（免費）** — [docs/RUN_CLOUDFLARE.md](docs/RUN_CLOUDFLARE.md)
6. **DeepSeek（網頁聊天 API 繞行）** — [5thsun1-ux/ds-free-api](https://github.com/5thsun1-ux/ds-free-api) · [docs/DEEPSEEK.md](docs/DEEPSEEK.md)
7. **EXAONE（免費 API）** — [docs/RUN_EXAONE.md](docs/RUN_EXAONE.md)

### 租賃系列（免費租賃 GPU/TPU）

1. **Kaggle（免費租賃 GPU）** — [README（本文件）](#2-initial-setup-once) · [docs/INSTALL_AND_USE_256K.md](docs/INSTALL_AND_USE_256K.md)
2. **Kaggle TPU v5e-8（免費租賃 TPU）** — [docs/KAGGLE_TPU.md](docs/KAGGLE_TPU.md) · `kernels/kaggle-tpu-v5e8/`
3. **Colab（免費租賃 GPU）** — [docs/RUN_COLAB.md](docs/RUN_COLAB.md)

### 模型自動配置系列（本地）

1. **語言模型** — [local-ai/LOCAL_AI_AGENT_GUIDE.zh-TW.md](local-ai/LOCAL_AI_AGENT_GUIDE.zh-TW.md)
2. **圖像模型** — [universal-guides/image-studio.md](universal-guides/image-studio.md)
3. **視頻模型** — [universal-guides/video-studio.md](universal-guides/video-studio.md)
4. **語音模型** — [universal-guides/tts.md](universal-guides/tts.md)
5. **音樂模型** — [universal-guides/ace-music.md](universal-guides/ace-music.md)

### 自動運行啟動器系列

1. **一鍵啟動器** — [docs/LAUNCHER.md](docs/LAUNCHER.md) · `tools/api_buttons.py` · `tools/launch_all.py`
2. **編排啟動器（Pool Gateway + GUI）** — [docs/POOL_GATEWAY.md](docs/POOL_GATEWAY.md) · [docs/MULTI_AGENT_PLAN.ko.md](docs/MULTI_AGENT_PLAN.ko.md) · `tools/pool_gateway.py` · `tools/pool_dashboard.py` · `tools/pool_config.json` · `examples/test_google_set.mjs`

### 🤖 將本儲存庫交給代理時

代理（如 OpenCode）收到本儲存庫時，應**先詢問要設定哪些，或選擇全部**，再只設定選中的項目：

> 「本儲存庫收錄了 1. Gemini（免費 API） 2. EXAONE（免費 API） 3. Kaggle（免費租用 GPU）
> 4. Colab（免費租用 GPU） 5. DeepSeek（聊天 API 繞道） 6. 本地語言模型設定
> 7. 本地圖像模型設定 8. 本地影片模型設定 9. 本地語音模型設定
> 10. 本地音樂模型設定 11. 一鍵啟動器。請問要設定哪些？請選擇編號，或選擇『全部』。」

代理規則：**一次只設定一項**；能自動化的自動化，其餘按連結指南執行，並報告需要使用者處理的部分（API 金鑰、OAuth、帳號）。
DeepSeek 網頁聊天 API 繞道必須使用**專用帳號**（有封鎖風險）。不要提交金鑰或令牌。
免費 API（Gemini 等）僅在模型各自的 **RPM、TPM、RPD 規格內**呼叫；遇到 429 時先等待指示的重試時間，再切換其他模型。

> **256K 上下文（Kaggle + Colab）：** 核心已預設 --context 256k，且附 Colab 腳本。完整指南請見 [docs/SETUP_256K.md](docs/SETUP_256K.md)（內含記憶體規劃、基準與使用條款注意事項）。下方 Kaggle 步驟仍適用，現在以 256K 執行。

> **從頭安裝：** [docs/INSTALL_AND_USE_256K.zh-TW.md](docs/INSTALL_AND_USE_256K.zh-TW.md) 涵蓋初次安裝、Google 免費 T4 的模型選定、OpenCode 與 API 使用。

## 0. 總覽

```
[本機 PC]                        [Kaggle 免費 GPU 工作節點]             [網際網路]
Python venv + kaggle CLI  push   serve_strata.py（1 張 T4，12 小時工作階段）
~/.kaggle/kaggle.json  ─────────▶  ├ 自動安裝 Strata Terminal（無需 sudo）
OpenCode                           ├ 下載／載入 Qwen4 GGUF（約 36 GB）
~/.config/opencode/opencode.json   ├ strata launch --access cloudflare ──▶ https://<random>.trycloudflare.com
  （kaggle-qwen4 provider）  ◀─────┤  + --new-key（必須有 API 金鑰）
                                    └ /v1/models、/v1/chat/completions（Bearer 驗證）
```

- GPU：Kaggle 免費 `NvidiaTeslaT4` 只用 **1 張**（`--gpu 0 --parallel 1`，16 GB VRAM）。
- 引擎：Strata Terminal v0.2.42 / engine 0.1.94（MIT），安裝到啟動全由 kernel 自動完成。
- 模型：`qwen4-35b-a3b` 系列 `GSQ-RCO-IQ2_S`（2.75 bpw，最低 14 GiB VRAM，**256K 上下文**）。
- 通道：Strata 內建 `--access cloudflare`（cloudflared quick tunnel）＋ API 金鑰。
- 每週額度：GPU 30 小時／週。**QUEUED 等待時間不計費。**
- 最大變數：**Kaggle T4 工作節點佇列**。啟動可能需要 30–60 分鐘以上。

## 1. 前置需求

| 項目 | 說明 |
|---|---|
| Kaggle 帳號 | 免費，且已可使用 GPU |
| Kaggle API 權杖 | Kaggle → Settings → API → **Create New Token** → 下載 `kaggle.json` |
| PC | 以 Windows PowerShell 為主（Linux／macOS 只需調整路徑） |
| Python | 3.10 以上（使用 venv） |
| 磁碟（PC） | 數十 MB（模型由 Kaggle 端下載） |

> 引擎與模型（約 36 GB）會下載到 Kaggle 容器的磁碟。

## 2. 初始設定（僅需一次）

```powershell
git clone <repo-url> kaggle-strata-opencode
cd kaggle-strata-opencode
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle
```

放置 Kaggle 憑證：

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.kaggle" | Out-Null
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 5
.\.venv\Scripts\kaggle.exe quota
```

- `~/.kaggle/kaggle.json` 等同密碼，切勿提交或分享。
- 在 Windows PowerShell 若出現亂碼或編碼錯誤，請先設定 `$env:PYTHONIOENCODING='utf-8'`（避免 cp949 崩潰）。
- `kernel-metadata.json` 中的 `id`/`title` 以及指令中的 `your-kaggle-username` 是本專案作者的 Kaggle 帳號。
  若使用其他帳號，請把每個 `kernels/*/kernel-metadata.json` 的 `id`/`title` 改成 `你的帳號/<slug>`。

## 3. 啟動伺服器 Kernel（Qwen4）

### 3.1 檢查同時工作階段

Kaggle 免費帳號最多可有 **2 個同時 GPU 工作階段**。基準測試請 **一次只跑一個**。

```powershell
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 10
```

> 若已有 2 個在執行，push 會出現 `Maximum batch GPU session count of 2 reached`。
> 不用的 kernel 請以 `kaggle kernels delete <owner/slug> -y` 刪除。

### 3.2 Push

```powershell
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4
.\.venv\Scripts\kaggle.exe kernels status your-kaggle-username/kaggle-strata-qwen4
```

### 3.3 等待 RUNNING 並監看日誌

`kaggle kernels logs -f` 在 **伺服器存活期間不會結束**（每 60 秒輸出 heartbeat）。
且在 QUEUED 期間日誌串流 API 會回傳 400。`tools/watch_kernel.ps1` 會同時處理這兩點。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60
```

- 日誌出現 `BENCH ...` 或 `Traceback`/`RuntimeError` 時結束；可放到背景執行。
- 狀態變化：`out\qwen4\status.txt`；原始日誌：`out\qwen4\follow.txt`。
- **QUEUED 可能持續 30–60 分鐘以上。** 等待不消耗 GPU 額度，重新 push 也不會插隊。
- 可隨時以 `kaggle kernels status <owner/slug>` 查看：`QUEUED → RUNNING → COMPLETE/ERROR`。

### 3.4 從日誌讀取的值

進入 RUNNING 後，kernel 會自動安裝 cloudflared 與 Strata Terminal，下載引擎與模型，
啟動伺服器與通道，並輸出（首次載入模型約 60 秒）：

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

- **`PUBLIC_URL` 與 `API_KEY` 每次重新啟動 kernel 都會改變。** 每次都要重做 3.5 與第 5 節。

### 3.5 驗證通道／API 並測速

```powershell
curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  <PUBLIC_URL>/v1/models -H "Authorization: Bearer <API_KEY>"

$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
# 選用參數："<提示詞>" <max_tokens>
```

## 4. 連接 OpenCode

### 4.1 自動設定（建議）

```powershell
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <PUBLIC_URL> <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
```

腳本會：
1. 以時間戳備份 `~/.config/opencode/opencode.json`
2. 更新 `providers["kaggle-qwen4"]` 的 `baseURL` / `apiKey` / 模型 ID
3. 將最上層預設模型設為 `kaggle-qwen4/qwen4-35b-a3b`
4. 呼叫新 `baseURL` 的 `/v1/models`，驗證 HTTP 200 與模型 ID 存在

### 4.2 手動設定

在 `~/.config/opencode/opencode.json` 的 `providers` 中加入：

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

完整範例見 [`examples/opencode-provider.example.json`](examples/opencode-provider.example.json)。
同時設定最上層 `"model": "kaggle-qwen4/qwen4-35b-a3b"`。
驗證 JSON：

```powershell
.\.venv\Scripts\python.exe -c "import json,os; json.load(open(os.path.expanduser('~/.config/opencode/opencode.json'),encoding='utf-8')); print('ok')"
```

### 4.3 端到端驗證

```powershell
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s "Reply with exactly: OPENCODE_KAGGLE_OK" 200
```

之後在 OpenCode 選擇模型 `kaggle-qwen4/qwen4-35b-a3b` 即可對話。

## 5. 特性與實測效能（2026-12-26）

| 模型 | Strata family / model | 結果 |
|---|---|---|
| Muse Glimmer 1.5 30B（llama.cpp IQ2_XS，參考） | — | 1–2 tok/s（太慢，放棄） |
| **Qwen4-35B-A3B** | `qwen4-35b-a3b` / `GSQ-RCO-IQ2_S` | **840 tokens / 12.36 秒 ≈ 68 tok/s**，TTFT 0.5–1.3 秒 |
| Muse Glimmer 1.5 30B（Strata） | `glimmer` / `GSQ-RCO-IQ2_XS` | 在 GPU 佇列等 44 分鐘後放棄，未測 |
| Qwen3.8-Flash-Next | `qwen` / `Q2_0` | kernel 已備妥，待測 |
| Inkling-2-Mini | `inkling-2-mini` / `SQ-10` | kernel 已備妥，待測 |

- **Qwen4 預設為思考（thinking）模式**，短問題也可能花掉數百個推理 token。
  - 關閉：在請求 body 加入 `"chat_template_kwargs": {"enable_thinking": false}`（驗證：回覆 4 個 token）
  - 降低：`"reasoning_effort": "low"`（Strata 支援）。範例：[`examples/chat-thinking-off.example.json`](examples/chat-thinking-off.example.json)
  - 若要在 OpenCode 預設關閉，於 provider 加入 `"body": {"chat_template_kwargs": {"enable_thinking": false}}`（目前預設為開啟）
- 伺服器上下文：`262144` token。OpenCode provider limit：context 262144、output 8192。
- Cloudflare 快速通道在約 100 秒無資料時回傳 524。OpenCode 使用串流不受影響，
  但測試時請一律使用 `"stream": true`。

## 6. 工作階段維運

- kernel 最長執行 **12 小時**；結束後通道與金鑰也一併失效。
- GPU 額度每週 30 小時（以 `kaggle quota` 的 `refreshAt` 為準）。QUEUED 等待不扣額度。
- 免費帳號同時最多 **2 個 GPU 工作階段**；基準測試請一次一個。

### 重啟（輪換通道 URL／金鑰）

```powershell
# 1) 停止舊 kernel（CLI 沒有 stop 指令，delete 會結束工作階段；通道會回 HTTP 530）
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y
# 2) 重新 push
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4
# 3) 監看
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60
# 4) 以新的 PUBLIC_URL / API_KEY 更新 OpenCode
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <NEW_PUBLIC_URL> <NEW_API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
```

> 若 Kaggle 拒絕重複使用已刪除的 slug，請修改 `kernel-metadata.json` 的 `id`/`title` 為新名稱。

## 7. 切換模型

直接使用 `kernels/` 中的其他資料夾。**一次一個**：先刪除前一個 kernel，再 push 下一個。

| 模型 | 資料夾 | family / model | 大小／需求 | 備註 |
|---|---|---|---|---|
| Qwen4-35B-A3B | `kaggle-strata-qwen4` | `qwen4-35b-a3b` / `GSQ-RCO-IQ2_S` | 約 36 GB，最低 14 GiB VRAM | **已驗證，68 tok/s** |
| Qwen3.8-Flash-Next | `kaggle-strata-qwen38` | `qwen` / `Q2_0` | 下載 66.4 GB，arena 34 GB，建議 RAM 48 GB | 若 Kaggle 磁碟／RAM 不足，可改試 `coder`/`IQ1_M`（58.4 GB）或 `gyro`/`Gyro-S`（58.5 GB） |
| Inkling-2-Mini | `kaggle-strata-inkling` | `inkling-2-mini` / `SQ-10` | 10.47 GB `.strata` | 12 GiB 顯示卡 100% VRAM 版本，含 DFlash2。`SQ-15`（14.35 GB）在 T4 上偏緊 |
| Muse Glimmer 1.5 30B | `kaggle-strata-glimmer` | `glimmer` / `GSQ-RCO-IQ2_XS` | 約 10 GiB | dense 30B |

新增模型 kernel：複製資料夾並修改三處。
1. `serve_strata.py` 的 `STRATA_FAMILY` 預設值
2. `serve_strata.py` 的 `STRATA_MODEL` 預設值
3. `kernel-metadata.json` 的 `id` 與 `title`

Qwen4 其他版本：`GSQ-RCO-Q3_K_XXS`（15 GiB）、`GSQ-RCO-Q2_K_XL`（15 GiB）、`UD-IQ3_XXS`（16 GiB）。
在 16 GB T4 上偏緊或較慢，因此預設使用 `GSQ-RCO-IQ2_S`。

### kernel 實際執行的指令

```bash
~/.local/bin/strata launch \
  --family <FAMILY> --model <MODEL> \
  --gpu 0 --parallel 1 --vision off --context 256k \
  --access cloudflare --port 8080 \
  --new-key --yes --no-tui
```

- `--access cloudflare` 會尋找 cloudflared 並啟動快速通道（可用 `STRATA_CLOUDFLARED` 指定路徑）。
- `--new-key` 為必要：沒有金鑰時，通道主機會被 Strata 的 DNS 重綁定保護阻擋，
  出現 `403 forbidden ... DNS rebinding protection`。有金鑰後此檢查關閉，但所有請求都需帶
  `Authorization: Bearer <key>`。
- 查看金鑰：`strata launch --show-key`。
- `--no-tui` 結束後伺服器仍在背景執行；kernel 腳本每 60 秒輸出一次 heartbeat。

## 8. 疑難排解

| 症狀 | 原因／處理 |
|---|---|
| 一直 `QUEUED` | 等待 Kaggle 免費 T4 工作節點；可能 30–60 分鐘以上，不扣額度，重新 push 無效 |
| `logs -f` 一直不結束 | 伺服器存活期間屬正常（60 秒 heartbeat）。像 `watch_kernel.ps1` 一樣以 `BENCH` 樣式跳出 |
| QUEUED 時日誌空白／`400 Bad Request ... /logs/stream` | QUEUED 期間日誌串流 API 回傳 400。請在 RUNNING 後再追日誌 |
| `403 forbidden ... DNS rebinding protection` | 以 `--no-api-key` 啟動。改用 `--new-key` 並攜帶 Bearer 金鑰 |
| 取得金鑰後本機 `/v1/models` 回 `401 Unauthorized` | 設定金鑰後，本機輪詢／測試也需 `Authorization: Bearer <key>`（最新 `serve_strata.py` 已包含） |
| `Maximum batch GPU session count of 2 reached` | 同時 GPU 工作階段超過 2 個。以 `kaggle kernels delete <owner/slug> -y` 刪除不用的 kernel |
| `'cp949' codec can't encode character ...` | PowerShell 編碼問題。設定 `$env:PYTHONIOENCODING='utf-8'` 後重跑 |
| 通道回 `HTTP 530` | kernel 已停止或 12 小時工作階段到期。執行重啟流程 |
| 非串流請求 524／逾時 | Cloudflare 快速通道 100 秒限制。改用 `"stream": true` |
| `kaggle kernels status ... 404 Not Found` | slug 拼錯或 kernel 已刪除。以 `kaggle kernels list --mine` 確認 |
| kernel 狀態 `ERROR` | 已結束的 kernel 用 `kaggle kernels logs <owner/slug>`（不加 `-f`）查看完整日誌，檢查下載失敗／磁碟不足 |
| Qwen3.8 `Q2_0` 下載／載入失敗 | 可能是 Kaggle 磁碟／RAM 上限。把 `serve_strata.py` 的 `STRATA_MODEL`/`STRATA_FAMILY` 改成 `IQ1_M`/`coder` 或 `Gyro-S`/`gyro` |
| OpenCode 仍呼叫舊 URL | 重啟後 URL／金鑰會輪換。重跑 `update_opencode_provider.py` 並重新啟動 OpenCode |

## 9. 安全性注意事項

- `~/.kaggle/kaggle.json`、`~/.config/opencode/opencode.json`（含 API 金鑰）與 kernel 日誌中的 `API_KEY` 都是機密。切勿提交或分享。
- Strata API 金鑰只在通道存活期間有效；停止 kernel 即廢棄，重啟會發新金鑰。
- 通道 URL 是公開的，但沒有 Bearer 金鑰無法存取 `/v1/*`。若金鑰外洩，請刪除並重啟 kernel 以輪換。
- 請保持 `kernel-metadata.json` 的 `is_private: true`。
- 本倉庫不含任何機密；日誌、備份、`kaggle.json`、`.venv` 皆由 `.gitignore` 排除。

## 10. 複製貼上檢查清單

```powershell
cd <repo-folder>
$env:PYTHONIOENCODING='utf-8'

# （一次）
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 5

# 推送伺服器 kernel
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4

# 監看 RUNNING + BENCH（建議另開終端機）
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60

# 從日誌取得數值
Select-String -Path out\qwen4\follow.txt -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH'

# 連接 OpenCode 並驗證
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <PUBLIC_URL> <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s

# 實測
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s

# 停止
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y
```

## 11. 倉庫結構

```
kaggle-strata-opencode/
├─ README.md / README.ko.md / README.ja.md / README.zh-TW.md / README.zh-CN.md
├─ kernels/
│  ├─ kaggle-strata-qwen4/     Qwen4-35B-A3B（qwen4-35b-a3b / GSQ-RCO-IQ2_S）— 預設
│  ├─ kaggle-strata-qwen38/    Qwen3.8-Flash-Next（qwen / Q2_0）
│  ├─ kaggle-strata-inkling/   Inkling-2-Mini（inkling-2-mini / SQ-10）
│  └─ kaggle-strata-glimmer/   Muse Glimmer 1.5（glimmer / GSQ-RCO-IQ2_XS）
├─ tools/
│  ├─ watch_kernel.ps1             監看 QUEUED→RUNNING + 日誌 tail
│  ├─ measure_stream.py            串流 tok/s、TTFT、usage 量測
│  └─ update_opencode_provider.py  更新／備份／驗證 OpenCode provider
├─ examples/
│  ├─ opencode-provider.example.json
│  └─ chat-thinking-off.example.json
├─ .gitignore
└─ LICENSE
```

## 12. 參考／授權

- Strata Terminal/engine：MIT — <https://github.com/Niko1221/Strata>（本倉庫僅安裝與執行 Strata，不包含其程式碼）
- Qwen4-35B-A3B、Glimmer、Qwen3.8-Flash-Next、Inkling-2-Mini 的權重依各模型／發布方的授權條款。
- 本倉庫的腳本與文件：MIT（[`LICENSE`](LICENSE)）。
