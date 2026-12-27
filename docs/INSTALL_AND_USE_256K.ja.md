# インストール＆使用 — Kaggle + Google Colab で Strata 256K（OpenCode + API）

[English](INSTALL_AND_USE_256K.md) | [한국어](INSTALL_AND_USE_256K.ko.md) | **日本語** | [繁體中文](INSTALL_AND_USE_256K.zh-TW.md) | [简体中文](INSTALL_AND_USE_256K.zh-CN.md)

最初のインストールから：**Strata** エンジンで Google の無料 GPU に **256K コンテキスト**のモデルを動かし、
**OpenCode** や任意の **OpenAI 互換 API** クライアントから使う完全手順書です。検証済みの 2 つの構成：

| 経路 | 無料ハードウェア（2026-12-26） | モデル | コンテキスト | 実測 |
|---|---|---|---|---|
| **Kaggle** | Tesla T4 15 GiB VRAM 2 枚、RAM 約 29 GB（**1 枚だけ**使用） | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | **256K** | 32K ベースライン **約 68 tok/s**；256K カーネルは無料 T4 キューで 75 分以上 QUEUED、ベンチ待機中 |
| **Colab** | Tesla T4 15 GiB VRAM、**RAM 12 GiB** | Inkling-2-Mini `SQ-10` | **256K** | **20.37–20.58 tok/s**、初回トークン約 1 秒、43,265 トークンの想起 OK |

> 詳細なトラブルシューティングとメモリ計画の数値：[`SETUP_256K.md`](SETUP_256K.md) / [`SETUP_256K.ko.md`](SETUP_256K.ko.md)。Kaggle の基本手順書：[`../README.md`](../README.md)。
>
> **1 つずつ単独で：** GPU セッション／ベンチは 1 つずつ。Colab を始める前に Kaggle カーネルを止め、逆も同様です。

---

## 0. 得られるもの

```
[手元の PC]                       [無料 GPU ワーカー]              [インターネット]
Python venv + kaggle CLI  push     Kaggle カーネル / Colab ランタイム  Cloudflare クイックトンネル
~/.kaggle/kaggle.json ─────────▶   ├ Strata Terminal（sudo 不要）  ──▶ https://<random>.trycloudflare.com
google-colab-cli OAuth          ──▶   ├ strata launch --context 256k
OpenCode (~/.config/opencode)   ◀──┤   └ /v1/models, /v1/chat/completions（Bearer キー）
  kaggle-qwen4 / colab-inkling
```

- すべてのリクエストに `Authorization: Bearer <API_KEY>` が必要です（Strata の `--new-key`）。
- トンネル URL **と** キーは再起動ごとに変わります — 毎回ログから読み直してください。
- 常に `"stream": true` でテストしてください（Cloudflare クイックトンネルは非ストリーミングのリクエストを約 100 秒の無応答で切断します）。

---

## 1. Google の無料ハードウェアに合ったモデルの選び方

Google の無料枠は現在 **Tesla T4**（VRAM 15 GiB）を提供します。2 つのプラットフォームの差は主にホスト RAM で、モデルが分かれます。

| | Colab 無料 | Kaggle 無料 |
|---|---|---|
| VRAM | T4 15 GiB | T4 15 GiB 2 枚（カーネルは **1 枚だけ**） |
| RAM | **12 GiB** | **約 29 GB** |
| ディスク | 約 113 GB | 大容量 |

Strata 自身のプランナー（Terminal 0.1.95、`strata_control/inkling_fit.py`、`qwen4_fit.py`）基準：

- **Inkling-2-Mini `SQ-10`**（`.strata` 10.47 GB、専門家は VRAM 100%）→ Colab に適合：
  256K ではグローバル KV プール **4.295 GB（FP8）** をホスト RAM にオフローディング
  （`--kv-offload auto`、固定 4.29 GiB）；プランナー判定 `fits: True, refuse: False`。
  実測：GPU 12,999 MiB / 15,360 MiB、ホスト RAM 空き 10,076 MiB。
- **Qwen4-35B-A3B `GSQ-RCO-IQ2_S`**（ダウンロード約 36 GB、VRAM + RAM ハイブリッド、最小 VRAM 14 GiB）→ Kaggle に適合：
  256K では KV／状態 **2.949 GiB**（int8）；エンジンは 32,768 トークンのウィンドウを VRAM に維持（0.693 GiB）し、
  **2.578 GiB** をホスト RAM にスピル（`kv_spill_plan` → `hot_expert_floor`）。Colab の 12 GiB RAM では手狭です。
- **Qwen3.8-Flash-Next `Q2_0`** は RAM 48 GB / アリーナ 34 GB 推奨 → 無料枠では **除外**
  （カーネルは参考用に同梱；フォールバックは `coder/IQ1_M`、`gyro/Gyro-S`）。

起動コマンド（両プラットフォーム共通、family / model / port のみ異なる）：

```bash
~/.local/bin/strata launch \
  --family <FAMILY> --model <MODEL> \
  --gpu 0 --parallel 1 --vision off --context 256k \
  --access cloudflare --port <8080|8081> \
  --new-key --yes --no-tui
```

- `--context 256k` = 262,144 トークン（両 family のコンテキストメニューに 256K あり）。
- Colab VM では **8080 ポートを `node` プロセスが既に占有**しているため、Colab では **8081** を使用。
- `--new-key` は必須：キーなしではトンネルホスト名が Strata の DNS リバインディング検査で失敗します
  （`403 forbidden … DNS rebinding protection`）。

---

## 2. 前提条件

| 項目 | 注記 |
|---|---|
| Kaggle アカウント | 無料、GPU 有効（電話認証） |
| Google アカウント | 無料、初回 OAuth 時にブラウザで Colab 利用規約に同意 |
| PC | Windows 11 + PowerShell（テスト済み）、または Linux/macOS（パスのみ調整） |
| Python | 3.10+（Windows で 3.14 をテスト） |
| ローカルディスク | 数百 MB（venv のみ）；モデルはリモートワーカーにのみダウンロード |

## 3. 初期インストール（一度だけ）

```powershell
git clone <repo-url> kaggle-strata-opencode
cd kaggle-strata-opencode

# 2 つの環境：Kaggle／ツール と Colab CLI
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle

python -m venv .venv-colab
.\.venv-colab\Scripts\python.exe -m pip install --upgrade pip google-colab-cli
.\.venv-colab\Scripts\colab.exe version          # Version: 0.8.1
```

### 3.1 Kaggle の認証

Kaggle → **Settings → API → Create New Token** → `kaggle.json` をダウンロード。

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.kaggle" | Out-Null
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"

$env:PYTHONIOENCODING = 'utf-8'   # Windows の cp949 エンコーディング崩れを回避
.\.venv\Scripts\kaggle.exe whoami
.\.venv\Scripts\kaggle.exe quota   # 無料枠：GPU 週 30.00 時間
```

`~/.kaggle/kaggle.json` はパスワード相当の秘密です — 絶対にコミット／共有しないでください。

### 3.2 Colab CLI 初回 OAuth（ブラウザで 1 回承認）

既定の `oauth2` フローは **リモートコピー＆ペースト**方式です（URL を表示し、
`Enter the authorization code:` で待ち、トークンは OS キーリングに保存）。

```powershell
# 最も簡単：対話型ターミナル
.\.venv-colab\Scripts\colab.exe sessions
# 表示された https://accounts.google.com/... URL をブラウザで開き、ログイン／承認
# （「未検証のアプリ」なら Advanced -> Go to ...）してコードを貼り付ける
```

またはヘルパーを使います（スクリプト／エージェント向け）：

```powershell
# ターミナル 1：CLI を駆動し、URL を colab-auth\url.txt に書き込む（最大 15 分待機）
.\.venv-colab\Scripts\python.exe .\colab\colab_auth_helper.py colab-auth .\.venv-colab\Scripts\colab.exe sessions

# ターミナル 2：待機中
Get-Content .\colab-auth\url.txt
Set-Content -Path .\colab-auth\code.txt -Value '<authorization-code>' -Encoding ascii

.\.venv-colab\Scripts\colab.exe whoami   # メール + スコープ + 有効期限
.\.venv-colab\Scripts\colab.exe usage    # 無料：Current balance: 0.00 compute units
```

- トークンは OS キーリング（Windows：資格情報マネージャー）に保存されます。リポジトリにはトークンファイルは生まれません。
- `colab-auth/` と `.venv-colab/` は `.gitignore` に含まれています。
- 公式サポートは Linux/macOS のみ；Windows 11 + Python 3.14 venv はテストで動作しました。

---

## 4. Kaggle — Qwen4-35B-A3B 256K

### 4.1 プッシュと監視

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 10
# 1 つずつ：既存の GPU カーネルがあれば先に削除（削除 = 停止；停止コマンドは無し）
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y   # あれば

# kernels/kaggle-strata-qwen4/serve_strata.py は既定で CONTEXT="256k"
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4

# 別ターミナル／バックグラウンド：QUEUED -> RUNNING 監視 + ログ追尾
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4-256k -MaxMinutes 240
```

- `QUEUED` の待機時間はクォータに消費されませんが、無料 T4 ワーカーのキューは
  75 分を超えることもあります（2026-12-26 に実測）。再プッシュしても順番は前進しません。
- 監視は `BENCH ...` またはエラーで終了し、`out\qwen4-256k\follow.txt` にログを書き出します。

### 4.2 エンドポイント確認と 256K の検証

```powershell
Select-String -Path out\qwen4-256k\follow.txt -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH|heartbeat' | Select-Object -First 8

$url = '<ログから PUBLIC_URL>'
$key = '<ログから API_KEY>'

curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  "$url/v1/models" -H "Authorization: Bearer $key"
# 期待： "max_model_len": 262144, "context_length": 262144, "n_ctx": 262144
```

### 4.3 ベンチマーク

```powershell
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s `
  "Write a clear explanation of how GPU memory bandwidth affects LLM token generation speed. About 400 words." 700

# 約 36K トークンのプロンプト：32K 上限を超え、冒頭の合言葉を想起すること
.\.venv\Scripts\python.exe tools\long_context_probe.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s 3600 64
```

`long_context_probe.py` は `prompt_tokens > 32768` **かつ** 回答に合言葉がある場合のみ `OK=True` となります。

### 4.4 OpenCode への接続

```powershell
.\.venv\Scripts\python.exe tools\update_opencode_provider.py $url $key qwen4-35b-a3b-gsq-rco-iq2_s
# プロバイダー kaggle-qwen4、別名 qwen4-35b-a3b -> modelID qwen4-35b-a3b-gsq-rco-iq2_s
# baseURL <url>/v1、apiKey、reasoningField reasoning_content、コンテキスト上限 262144
# ~/.config/opencode/opencode.json のバックアップを取得し、GET /v1/models を検証
```

手動の代替：[`examples/opencode-provider.example.json`](../examples/opencode-provider.example.json)。

### 4.5 再起動／停止／ログアウト

```powershell
# 再起動（URL／キー回転）：削除 -> プッシュ -> 監視 -> update_opencode_provider.py を再実行
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y

# ログアウト：CLI 認証を無効化（再ログイン時はファイル名を kaggle.json に戻す）
Move-Item "$env:USERPROFILE\.kaggle\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json.disabled" -Force
```

---

## 5. Google Colab — Inkling-2-Mini `SQ-10` 256K

### 5.1 無料 T4 ランタイム開始とプローブ

```powershell
$colab = ".\.venv-colab\Scripts\colab.exe"
& $colab new -s strata-t4 --gpu T4      # -> Session READY（無料、0.00 compute units）
& $colab status -s strata-t4            # Hardware: T4 | Variant: GPU | Status: IDLE
& $colab exec -s strata-t4 -f .\colab\colab_probe.py
```

期待プローブ：`Tesla T4, 15360 MiB`、`Mem: 12Gi`、ディスク `113G`、Python 3.13、
`strata: None`、`cloudflared: None`。CPU のみのランタイムが来たら止めて後で再試行してください
— 無料 T4 の空きは保証されません。

### 5.2 256K コンテキストで Strata を起動

`colab/serve_strata_colab.py` は cloudflared をダウンロードし、Strata Terminal をインストールしたうえで
`strata launch … --context 256k --port 8081 --new-key …` を実行し、`strata launch --show-key` で
`API_KEY` を抽出、`/v1/models` を待ち、`MODELS:`／`BENCH` を表示し、60 秒ごとに heartbeat します。
ランチャーはサーバーを **分離（detached）** で起動します（ログ：
`/content/strata-colab.log`、`/content/strata-work/strata-launch.log`）。

```powershell
# ランチャーがパスで実行するため /content/serve_strata_colab.py にアップロード
& $colab upload -s strata-t4 .\colab\serve_strata_colab.py /content/serve_strata_colab.py

# 分離実行（即座に返る："launched pid ... log /content/strata-colab.log"）
& $colab exec -s strata-t4 -f .\colab\colab_launch_server.py

# PUBLIC_URL / API_KEY / MODELS / BENCH が現れるまでポーリング（コールドスタート約 6〜7 分、温かい再起動は約 4 分）
& $colab exec -s strata-t4 -f .\colab\colab_poll.py
```

呼び出しの合間に `colab status` が `IDLE` を示しても正常です — 分離されたサーバーは動き続けています。

### 5.3 検証、ベンチマーク、長文コンテキストプローブ

```powershell
$url = '<ポーリングから PUBLIC_URL>'
$key = '<ポーリングから API_KEY>'

curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  "$url/v1/models" -H "Authorization: Bearer $key"
# 期待：id inkling-2-mini-sq-10、max_model_len / context_length / n_ctx = 262144

.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key inkling-2-mini-sq-10 `
  "Count from 1 to 20, one number per line." 200
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key inkling-2-mini-sq-10 `
  "Write a clear explanation of how GPU memory bandwidth affects LLM token generation speed. About 400 words." 700
.\.venv\Scripts\python.exe tools\long_context_probe.py "$url/v1" $key inkling-2-mini-sq-10 3600 64
```

256K 検証結果（2026-12-26）：20.58 tok/s（初回トークン 0.96 秒）、20.37 tok/s
（初回トークン 0.98 秒）；長文プローブ：prompt 43,265 トークン、初回トークン 113.49 秒
（プリフィル約 381 tok/s）、合言葉を想起し `OK=True`。

### 5.4 OpenCode への接続

```powershell
.\.venv\Scripts\python.exe .\colab\update_opencode_colab.py $url $key inkling-2-mini-sq-10
# プロバイダー colab-inkling、別名 inkling-2-mini -> modelID inkling-2-mini-sq-10
# baseURL <url>/v1、apiKey、reasoningField reasoning_content、コンテキスト上限 262144
```

手動の代替：[`examples/opencode-provider-colab.example.json`](../examples/opencode-provider-colab.example.json)。

### 5.5 再起動／停止／ログアウト

```powershell
# 同じランタイムで再起動（現在の Strata を止め、256K で再起動し、新しい URL／キーをポーリング）
& $colab exec -s strata-t4 -f .\colab\colab_stop_server.py
& $colab exec -s strata-t4 -f .\colab\colab_launch_server.py
& $colab exec -s strata-t4 -f .\colab\colab_poll.py

# すべて停止（GPU を解放）してからサインアウト
& $colab exec -s strata-t4 -f .\colab\colab_stop_server.py
& $colab stop -s strata-t4
& $colab sessions
& $colab logout          # ローカル OAuth2 トークンを削除
```

---

## 6. API の使い方（両プラットフォーム共通）

Base URL：`https://<random-words>.trycloudflare.com/v1` · ヘッダー：`Authorization: Bearer <API_KEY>`

### 6.1 モデル一覧

```powershell
curl.exe -s -m 30 <BASE_URL>/models -H "Authorization: Bearer <API_KEY>"
```

### 6.2 チャット補完（ストリーミング推奨）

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

プラットフォームに合ったモデル ID を使ってください（Colab は `inkling-2-mini-sq-10`）。
レスポンスは SSE `data: {...}` チャンクでストリーミングされ、`stream_options.include_usage`
を有効にすると最終チャンクに `usage` が含まれます。

### 6.3 Thinking の制御

両モデルとも既定で thinking モードです（`reasoning_content` チャンクが `content` より先に来ます）。
短いプロンプトでの reasoning トークンを減らすには：

```json
"chat_template_kwargs": {"enable_thinking": false}
```

または強度を下げる：

```json
"reasoning_effort": "low"
```

例：[`examples/chat-thinking-off.example.json`](../examples/chat-thinking-off.example.json)。
OpenCode ではプロバイダーに `"body": {"chat_template_kwargs": {"enable_thinking": false}}` を追加すると
既定で thinking を無効化できます（例では既定で有効のまま）。

### 6.4 実践的な上限

- 入力コンテキスト：**262,144 トークン**（OpenCode 例の `limit.input`）。
- 出力：サーバーは最大 262,136 トークンを報告しますが、現実的には 200–4,096 を使ってください
  （生成速度：Colab 約 20 tok/s、Kaggle 32K ベースライン約 68 tok/s）。
- 長いプロンプト：256K では T4 のプリフィルが遅いです（Colab 実測：43K トークンで約 381 tok/s；
  ホスト KV スピルで PCIe のコストが加わります）。32K を超えるプロンプトには数分を想定してください。

### 6.5 よくあるエラー

| 症状 | 原因／対処 |
|---|---|
| `401 Unauthorized` | Bearer キーの欠落／誤り。キーは再起動ごとに変わるので、ログまたは `strata launch --show-key` で読み直してください |
| `403 … DNS rebinding protection` | `--new-key` なしで起動。`--new-key` で再起動し、すべてのリクエストに Bearer キーを送ってください |
| `524`／タイムアウト（非ストリーミング） | Cloudflare クイックトンネルの約 100 秒制限。`"stream": true` を使用 |
| `HTTP 530` | セッション／カーネルが停止または期限切れ（Kaggle 12 時間；Colab ランタイム停止／回収）。再起動してから OpenCode の更新スクリプトを再実行 |
| `max_model_len` が 32768 | 32K 起動中です。`--context 256k`（`CONTEXT="256k"`）で再起動 |

---

## 7. OpenCode の使い方

- プロバイダーのモデルを選択：`kaggle-qwen4/qwen4-35b-a3b`（Kaggle）または
  `colab-inkling/inkling-2-mini`（Colab）。更新スクリプトが既定モデルにします。
- `~/.config/opencode/opencode.json` を編集した後は OpenCode を再起動してください。
- トンネル URL／キーが変わったら、対応する更新スクリプト（§4.4 / §5.4）を再実行してください
  — 古い URL は 530、古いキーは 401 になります。
- 手動編集後の JSON 検証：

```powershell
.\.venv\Scripts\python.exe -c "import json,os; json.load(open(os.path.expanduser('~/.config/opencode/opencode.json'),encoding='utf-8')); print('ok')"
```

---

## 8. 実測結果（2026-12-26）

すべて Cloudflare クイックトンネル経由のストリーミング測定です。

| プラットフォーム | モデル | コンテキスト | テスト | 初回トークン | 合計 | 完了 | 速度 |
|---|---|---|---|---|---|---|---|
| Kaggle T4 | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | 32K | ベースライン | 0.5–1.3 秒 | 12.36 秒 | 840 | **約 68 tok/s** |
| Kaggle T4 | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | **256K** | 無料 T4 キューで 75 分以上 QUEUED | _pending_ | _pending_ | _pending_ | _pending_ |
| Colab T4 | Inkling-2-Mini `SQ-10` | 32K | 短い／700 トークン | 0.94–1.02 秒 | 4.17–4.39 秒／33.0–34.3 秒 | 117／700 | 20.1–21.8 tok/s |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | 1–20 を数える | **0.96 秒** | **4.42 秒** | 117 | **20.58 tok/s** |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | 約 400 語の説明 | **0.98 秒** | **33.87 秒** | 700 | **20.37 tok/s** |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | 43,265 トークンの合言葉想起 | **113.49 秒** | 116.72 秒 | 62 | OK=True |

- **Colab 32K → 256K：** デコード速度はほぼ変わらず（約 20.5 tok/s）；コストはプリフィル
  （ホスト KV スピル）とホスト RAM の固定約 4.3 GiB です。
- **Kaggle 256K：** カーネルの既定値は 256K ですが、2026-12-26 の無料 T4 キューで
  75 分以上 `QUEUED` でした（待機中はクォータ未消費）。キューが短いときに
  `tools/watch_kernel.ps1` で再プッシュ・監視してください。

---

## 9. トラブルシューティング

| 症状 | 対処 |
|---|---|
| Kaggle が `QUEUED` のまま | 無料 T4 ワーカーのキュー；30–60 分超（実測 75 分超）でも正常。クォータは消費されず、再プッシュしても順番は前進しない |
| Kaggle 256K 起動時 OOM | `kaggle kernels logs <owner/slug>`（末尾 `-f` なし）を確認。起動リストに `--kv q4_0` を試す（KV は約 1.72 GiB）、または `CONTEXT="128k"` にフォールバック |
| Colab `strata launch` がコード 6／"address already in use" で終了 | Colab VM で 8080 は `node` が占有。スクリプトは **8081** を使用 |
| Colab `SyntaxError: invalid non-printable character U+FEFF` | ローカルスクリプトが **BOM 付き** UTF-8 で保存された（Windows PowerShell 5.1 の `Set-Content -Encoding UTF8`）。BOM なし UTF-8 で保存 |
| Colab 初回 `colab sessions` が "Enter the authorization code:" で止まる | OAuth リモートコピー＆ペーストの流れ。URL を開き承認してコードを貼り付ける — または `colab/colab_auth_helper.py` を使用（§3.2）。コードはすぐ期限切れ |
| Colab `colab new --gpu T4` が CPU のみのランタイム | 無料 T4 の空きなし。`colab status -s strata-t4` + `colab exec -f colab/colab_probe.py` で `nvidia-smi` を確認；止めて後で再試行 |
| Colab 256K 起動時 OOM／ランタイム死亡 | RAM 12 GiB にホスト KV 約 4.3 GiB が固定される。新規セッションで；それでも駄目なら `colab_launch_server.py` で `CONTEXT="128k"` にフォールバック |
| サーバー実行中なのに `colab status` が `IDLE` | 呼び出しの合間の正常状態です。分離されたサーバーは動き続けています。`colab_poll.py`／`/v1/models` で確認 |
| `long_context_probe.py` が `OK=False` | `prompt_tokens` を確認。32,768 以下なら 256K ではないサーバーです。`/v1/models` が `max_model_len: 262144` か確認し、`CONTEXT` 編集後は再起動 |

---

## 10. セキュリティと Colab 無料枠の規約

- `PUBLIC_URL` + `API_KEY`、`~/.kaggle/kaggle.json`、`~/.config/opencode/opencode.json`
  （バックアップ含む）、`colab-auth/`、`out/`、`colab-output/` は秘密／ローカル状態です —
  `.gitignore` で除外されています。生きた URL／キーが入ったログは絶対にコミットしないでください。
- Colab OAuth トークンは OS キーリングに保存されます。`colab-auth/code.txt` は使い捨てなので使用後は削除してください。
- **Colab 無料枠（0 compute unit）：** Google の FAQ は、ノートブック UI を迂回して主にウェブ UI で
  インタラクトすること、SSH シェル／リモートデスクトップ等のリモート制御、対話型計算と無関係な
  ファイルホスティング／メディア配信やその他のウェブサービス、リモートプロキシへの接続などを禁じています。
  違反するとランタイムが **警告なしで終了** される場合があります。Colab 経路は短い対話型／実験用途に留め、
  常時 24 時間／7 日のバックエンドには依存しないでください — 持続的な運用には Kaggle
  （週 30 時間を公開、Kーネル API、RAM 約 29 GB）が安定しています。

---

## 11. リポジトリ構成

```
kaggle-strata-opencode/
├─ README.md / README.ko.md / README.ja.md / README.zh-TW.md / README.zh-CN.md
├─ docs/
│  ├─ INSTALL_AND_USE_256K.md    ← この手順書（英語）
│  ├─ INSTALL_AND_USE_256K.ko.md ← 韓国語版
│  ├─ INSTALL_AND_USE_256K.ja.md ← この手順書（日本語）
│  ├─ INSTALL_AND_USE_256K.zh-TW.md ← 繁體中文版
│  ├─ INSTALL_AND_USE_256K.zh-CN.md ← 简体中文版
│  ├─ SETUP_256K.md              ← Kaggle + Colab 256K 設定手順書（英語）
│  └─ SETUP_256K.ko.md           ← 韓国語版
├─ kernels/
│  ├─ kaggle-strata-qwen4/       Qwen4-35B-A3B (qwen4-35b-a3b / GSQ-RCO-IQ2_S) — CONTEXT 256k
│  ├─ kaggle-strata-inkling/     Inkling-2-Mini (inkling-2-mini / SQ-10) — CONTEXT 256k
│  ├─ kaggle-strata-qwen38/      Qwen3.8-Flash-Next (qwen / Q2_0) — RAM 48 GB 必要
│  └─ kaggle-strata-glimmer/     Muse Glimmer 1.5 (glimmer / GSQ-RCO-IQ2_XS)
├─ colab/
│  ├─ serve_strata_colab.py      Strata + cloudflared ランナー (256K, ポート 8081)
│  ├─ colab_launch_server.py     分離ランチャー (inkling-2-mini / SQ-10 / 256k / 8081)
│  ├─ colab_stop_server.py       サーバー停止
│  ├─ colab_poll.py / colab_probe.py / colab_auth_helper.py
│  └─ update_opencode_colab.py   OpenCode プロバイダー "colab-inkling"
├─ tools/
│  ├─ watch_kernel.ps1           QUEUED → RUNNING 監視 + ログ追尾
│  ├─ measure_stream.py          ストリーミング tok/s、初回トークン、usage 測定
│  ├─ long_context_probe.py      32K を超えるプロンプト + 合言葉想起テスト
│  └─ update_opencode_provider.py  OpenCode プロバイダー "kaggle-qwen4"
├─ examples/
│  ├─ opencode-provider.example.json
│  ├─ opencode-provider-colab.example.json
│  └─ chat-thinking-off.example.json
├─ .gitignore
└─ LICENSE
```
