# 使用方法 — API 與本地的交叉活用

**繁體中文** | [English](USAGE.md) | [한국어](USAGE.ko.md) | [日本語](USAGE.ja.md) | [简体中文](USAGE.zh-CN.md)

這個儲存庫的核心是 **用免費 API 像本地 AI 一樣工作**。本地有時慢、有時
卡住，API 有配額，租賃 GPU 每次都是空的。所以交叉使用：**API 調度，
本地做重活，API 判定**。

只需記住三個工具：

| 工具 | 用途 |
|---|---|
| **儀表盤** `pool_dashboard.py`（桌面 `AI 풀 컨트롤.lnk`） | 啟動閘道、檢查鏈路、連接租賃、檢查本地 |
| **Free API 啟動器** `api_buttons.py`（桌面 `api-buttons.lnk`） | 連接各 API 金鑰、載入/卸下本地引擎 |
| **OpenCode** `pool/orchestrator` · `pool/worker` · `pool/verifier` · `pool/quick` · `pool/burst` | 實際工作（閘道在背後） |

閘道運行在 `http://127.0.0.1:8095/v1`。在儀表盤點擊 **▶ 啟動**，
閘道就會啟動並註冊到 OpenCode。

## 1. 完全用 API

本地關著、沒有租賃，只有 API 的池也能運轉。閘道按 Flash-Lite →
免費 API（Groq/NVIDIA/OpenRouter/Cloudflare）→ Flash 的順序回退。

- 單發問答：`pool/quick`（僅 Flash-Lite 4 種，無子代理）
- 規劃、驗證、拆解：`pool/orchestrator`
- 大量重複：`pool/worker`，突發：`pool/burst`

免費上限很小（例如 Groq 10 RPM / 100 RPD，OpenRouter 20 RPM /
50 RPD）。禁止並行猛打。429 時閘道會自動切換到下一個模型。

## 2. 用 API 編寫編排來活用

編排器拆解任務，交給工作者，驗證者交叉確認。由 API 調度，所以本地
關著也能跑通整個流程。

1. 儀表盤 **▶ 啟動** → 在 OpenCode 中 `/agent pool-orchestrator`
2. 一次把任務丟過去。編排器會拆解。
3. 結果以「結論 + 證據 + 不確定性」回收。

所有代理共用同一個配額池，不要把同一個問題重複發給多個工作者。輕量
問題用 `pool/quick`，完整編排器只用於規劃、驗證和拆解。

## 3. API 與本地的交叉活用

本地（Amperite/Basalt）擅長韓語專精、私有資料、無限呼叫；API 快且
判定乾淨。分工如下：

| 工作 | 交給 |
|---|---|
| 規劃、拆解、調度 | API（編排器） |
| 長文生成、重複工作、私有資料 | 本地 |
| 判定、驗證、摘要 | API（驗證者） |
| 媒體生成 | 本地（ComfyUI/Wan/TTS/ACE） |
| 媒體指令、佇列管理 | API（見第 6 條） |

儀表盤工作者的 4 層就是這個順序：Flash-Lite/Gemma → 免費 API →
租賃（Kaggle→TPU→Colab）→ 本地 → DeepSeek（OpenCode）。

## 4. 本地不工作時 — 先用 API 整理狀態，再回到本地

本地卡住或回答異常時，不要先花時間修。**先用 API 整理當前狀態**。

1. 問 `pool/quick` 或編排器，拿到**摘要（進度 + 下一步）**。
2. 在儀表盤查看本地狀態（DOWN 就進第 3 步）。
3. 在 Free API 啟動器的本地欄目點 **停止**，再按模型按鈕重新載入。
4. 把摘要交給本地，繼續工作。

有了摘要，本地重啟後上下文也不會斷。這就是交叉活用 的核心。

## 5. 本地模型從 RAM 下不來時 — 用 API 卸下後再重新載入

本地模型留在記憶體裡下不來時，就沒地方裝下一個模型，陷入無法工作狀態。
這時用 API 整理狀態後卸下。

1. 讓 API 整理當前工作狀態（同第 4 條）。
2. 點 Free API 啟動器本地欄目的 **停止** 按鈕。結束佔用埠的 PID，
   卸下引擎程序。
3. 確認 RAM 空了後，再按模型按鈕重新載入。
4. 把摘要交給本地，繼續工作。

儀表盤的本地載入也是先殺埠 PID 再啟動，所以切換引擎用同樣方式。
不要另開視窗直接再啟一次 — 兩個程序佔一個埠會一起亂掉。

## 6. 媒體模型用本地，控制用 API

本地同時做媒體生成和控制（提示詞、佇列、判定）時，本地會忙得兩邊都
慢。**媒體用本地，控制用 API** 效果更強。

- 媒體：Kaggle/Colab/本地 ComfyUI（圖像 Anima/MOSS、影片 Wan2.1、
  TTS Qwen3、音樂 ACE）。租賃卡選 **語言/媒體模式**。
- 控制：API 編排器整理提示詞、定生成順序、判定結果。判定用 OpenRouter
  decider（`/decisions`）或 Groq Prompt Guard。
- 轉錄：`gemini-transcribe-1`（僅音訊）或 Groq Whisper 負責。

## 7. 本地基準測試、吃資源的作業 — 判定交給 API

本地模型吃掉大部分電腦資源時（基準測試、長文生成），讓本地自己判定
結果會發糊。**生成用本地，判定用 API** 分開。

- 把本地生成結果交給 `pool/verifier` 交叉驗證。
- 基準數值（速度、上下文）直接讀本地日誌，優劣判斷交給 API。
- 判定專用模型：Gemini decision-1/2、OpenRouter decider、Groq Prompt
  Guard — 在儀表盤工作者 **判定** 欄裡。

## 基本規則

- 只在免費上限內：超過 RPM、TPM、RPD 就是 429。閘道會控制間隔，
  但不要並行猛打。
- 私密資料留在本地：免費 API 可能記錄提示詞（見 `MODEL_SPECS`）。
  私有資料走本地/租賃 GPU。
- 租賃每次都是空的：連接 → 安裝模型 → 使用。三重同時佇列只保留
  第一個成功。
- 金鑰只放 `~/.config/opencode/<name>.key`。不要提交。
