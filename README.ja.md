# Kaggle 無料 GPU + Strata + OpenCode

[English](README.md) | [한국어](README.ko.md) | **日本語** | [繁體中文](README.zh-TW.md) | [简体中文](README.zh-CN.md)


Kaggle の無料 T4 GPU 上で **Qwen4-35B-A3B**（MoE）を **Strata** エンジンで動かし、
内蔵の Cloudflare クイックトンネル経由で **OpenCode** に OpenAI 互換 API として接続する
ための完全手順書です。検証結果（2026-12-26）：**約 68 tok/s**、初回トークン 0.5–1.3 秒。


## 📋 このリポジトリに含まれるもの

このリポジトリは4つのシリーズに分かれている。各 API シリーズのガイドは先頭に
**データ条件（プロンプトの学習 / 保全）**と **OpenCode のデータ条件**を記載する。

### 無料 API シリーズ

1. **Gemini（無料 API）** — [docs/RUN_GEMINI.md](docs/RUN_GEMINI.md)
2. **NVIDIA NIM（無料デベロッパー）** — [docs/RUN_NVIDIA.md](docs/RUN_NVIDIA.md)
3. **Groq（無料）** — [docs/RUN_GROQ.md](docs/RUN_GROQ.md)
4. **OpenRouter（無料モデル）** — [docs/RUN_OPENROUTER.md](docs/RUN_OPENROUTER.md)
5. **Cloudflare Workers AI（無料）** — [docs/RUN_CLOUDFLARE.md](docs/RUN_CLOUDFLARE.md)
6. **DeepSeek（Web チャット API バイパス）** — [5thsun1-ux/ds-free-api](https://github.com/5thsun1-ux/ds-free-api) · [docs/DEEPSEEK.md](docs/DEEPSEEK.md)
7. **EXAONE（無料 API）** — [docs/RUN_EXAONE.md](docs/RUN_EXAONE.md)

### 借用シリーズ（無料レンタル GPU/TPU）

1. **Kaggle（無料レンタル GPU）** — [README（このファイル）](#2-initial-setup-once) · [docs/INSTALL_AND_USE_256K.md](docs/INSTALL_AND_USE_256K.md)
2. **Kaggle TPU v5e-8（無料レンタル TPU）** — [docs/KAGGLE_TPU.md](docs/KAGGLE_TPU.md) · `kernels/kaggle-tpu-v5e8/`
3. **Colab（無料レンタル GPU）** — [docs/RUN_COLAB.md](docs/RUN_COLAB.md)

### モデル自動セットアップシリーズ（ローカル）

1. **言語モデル** — [local-ai/LOCAL_AI_AGENT_GUIDE.ja.md](local-ai/LOCAL_AI_AGENT_GUIDE.ja.md)
2. **画像モデル** — [universal-guides/image-studio.md](universal-guides/image-studio.md)
3. **動画モデル** — [universal-guides/video-studio.md](universal-guides/video-studio.md)
4. **音声モデル** — [universal-guides/tts.md](universal-guides/tts.md)
5. **音楽モデル** — [universal-guides/ace-music.md](universal-guides/ace-music.md)

### 自動実行ランチャーシリーズ

1. **ワンクリックランチャー** — [docs/LAUNCHER.md](docs/LAUNCHER.md) · `tools/api_buttons.py` · `tools/launch_all.py`
2. **オーケストレーションランチャー（Pool Gateway + GUI）** — [docs/POOL_GATEWAY.md](docs/POOL_GATEWAY.md) · [docs/MULTI_AGENT_PLAN.ko.md](docs/MULTI_AGENT_PLAN.ko.md) · `tools/pool_gateway.py` · `tools/pool_dashboard.py` · `tools/pool_config.json` · `examples/test_google_set.mjs`

### 🤖 エージェントにこのリポジトリを渡す場合

エージェント（例：OpenCode）がこのリポジトリを受け取ったら、**まず何を設定するか
選ばせ、または全部を選べるように**尋ねてから、選ばれたものだけ設定します：

> 「このリポジトリには 1. Gemini（無料API） 2. EXAONE（無料API） 3. Kaggle（無料レンタルGPU）
> 4. Colab（無料レンタルGPU） 5. DeepSeek（チャットAPI迂回） 6. ローカル言語モデル設定
> 7. ローカル画像モデル設定 8. ローカル動画モデル設定 9. ローカル音声モデル設定
> 10. ローカル音楽モデル設定 11. ワンクリック・ランチャー が収録されています。何を設定しますか？番号を選ぶか、'全部'を選んでください。」

エージェントの規則：**一度に1つずつ**設定し、自動化できるものは自動化し、残りは
リンク先のガイドに従ってユーザー 몫（APIキー・OAuth・アカウント）を報告します。
DeepSeekのウェブチャットAPI迂回は**専用アカウントのみ**使用します（ブロックの危険性あり）。
キー・トークンはコミットしません。
無料API（Geminiなど）はモデルごとの**RPM・TPM・RPDの仕様内**でのみ呼び出し、429の場合は案内された再試行時間だけ待ってから別モデルへ切り替えます。

> **256K コンテキスト（Kaggle + Colab）:** カーネルの既定値は --context 256k で、Colab スクリプトも同梱しています。完全版は [docs/SETUP_256K.md](docs/SETUP_256K.md) を参照してください（メモリ計画・ベンチ・利用規約の注意点を含む）。下記の Kaggle 手順はそのまま使え、256K で実行されます。

> **最初からインストール：** [docs/INSTALL_AND_USE_256K.ja.md](docs/INSTALL_AND_USE_256K.ja.md) は初期インストール、Google の無料 T4 に合ったモデル選定、OpenCode と API の使い方を扱います。

## 0. 全体像

```
[手元の PC]                     [Kaggle 無料 GPU ワーカー]            [インターネット]
Python venv + kaggle CLI  push   serve_strata.py（T4 1 枚、12 時間セッション）
~/.kaggle/kaggle.json  ────────▶  ├ Strata Terminal を自動インストール（sudo 不要）
OpenCode                           ├ Qwen4 GGUF をダウンロード／ロード（約 36 GB）
~/.config/opencode/opencode.json   ├ strata launch --access cloudflare ──▶ https://<random>.trycloudflare.com
  （kaggle-qwen4 プロバイダー） ◀───┤  + --new-key（API キー必須）
                                    └ /v1/models, /v1/chat/completions（Bearer 認証）
```

- GPU：Kaggle 無料 `NvidiaTeslaT4` のうち **1 枚のみ使用**（`--gpu 0 --parallel 1`、VRAM 16 GB）。
- エンジン：Strata Terminal v0.2.42 / engine 0.1.94（MIT）。インストールから起動までカーネルが自動処理。
- モデル：`qwen4-35b-a3b` ファミリーの `GSQ-RCO-IQ2_S`（2.75 bpw、最小 VRAM 14 GiB、コンテキスト **256K**）。
- トンネル：Strata 内蔵の `--access cloudflare`（cloudflared クイックトンネル）＋ API キー。
- 週間クォータ：GPU 30 時間／週。**QUEUED の待機時間は消費されません。**
- 最大の変動要因：**Kaggle T4 ワーカーのキュー**。起動まで 30〜60 分以上かかることがあります。

## 1. 前提

| 項目 | 内容 |
|---|---|
| Kaggle アカウント | 無料。GPU が利用可能な状態であること |
| Kaggle API トークン | Kaggle → Settings → API → **Create New Token** → `kaggle.json` をダウンロード |
| PC | Windows PowerShell 前提（Linux／macOS はパスのみ読み替え） |
| Python | 3.10 以上（venv を使用） |
| ディスク（PC） | 数十 MB（モデルは Kaggle 側がダウンロード） |

> エンジン＋モデル（約 36 GB）は Kaggle コンテナのディスクに保存されます。

## 2. 初期設定（初回のみ）

```powershell
git clone <repo-url> kaggle-strata-opencode
cd kaggle-strata-opencode
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle
```

Kaggle 資格情報の配置：

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.kaggle" | Out-Null
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 5
.\.venv\Scripts\kaggle.exe quota
```

- `~/.kaggle/kaggle.json` はパスワード同等の秘密情報です。絶対にコミット・共有しないでください。
- PowerShell で文字化けや cp949 エラーが出る場合は、先に `$env:PYTHONIOENCODING='utf-8'` を設定してください。
- `kernel-metadata.json` の `id`/`title` とコマンド内の `your-kaggle-username` は本リポジトリ作者の Kaggle アカウントです。
  別アカウントで使う場合は `kernels/*/kernel-metadata.json` の `id`/`title` を `自分のID/<slug>` に変更してください。

## 3. サーバーカーネルの起動（Qwen4）

### 3.1 同時セッションの確認

無料アカウントは **GPU セッションを同時に 2 つ**まで実行できます。ベンチマークは **1 つずつ単独**で行ってください。

```powershell
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 10
```

> すでに 2 つが有効な場合、push は `Maximum batch GPU session count of 2 reached` で失敗します。
> 使わないカーネルは `kaggle kernels delete <owner/slug> -y` で削除してください。

### 3.2 Push

```powershell
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4
.\.venv\Scripts\kaggle.exe kernels status your-kaggle-username/kaggle-strata-qwen4
```

### 3.3 RUNNING 待ちとログ監視

`kaggle kernels logs -f` は **サーバーが生きている限り終了しません**（60 秒ごとに heartbeat）。
また QUEUED 中はログ API が 400 を返します。`tools/watch_kernel.ps1` が両方を処理します。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60
```

- ログに `BENCH ...` または `Traceback`/`RuntimeError` が出ると終了します。バックグラウンド実行も可能です。
- ステータス履歴：`out\qwen4\status.txt`、生ログ：`out\qwen4\follow.txt`。
- **QUEUED は 30〜60 分以上続くことがあります。** 待機中も GPU クォータは消費されず、再 push しても順番は早くなりません。
- 状態は `kaggle kernels status <owner/slug>` でいつでも確認可能：`QUEUED → RUNNING → COMPLETE/ERROR`。

### 3.4 ログで確認する値

RUNNING になると、カーネルは cloudflared と Strata Terminal をインストールし、エンジン＋モデルを
ダウンロードしてサーバーとトンネルを起動し、次を出力します（初回ロードは約 60 秒）。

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

- **`PUBLIC_URL` と `API_KEY` はカーネルを起動するたびに変わります。** 毎回 3.5 と 5 の手順をやり直してください。

### 3.5 トンネル／API の確認と速度測定

```powershell
curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  <PUBLIC_URL>/v1/models -H "Authorization: Bearer <API_KEY>"

$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
# 任意引数: "<プロンプト>" <max_tokens>
```

## 4. OpenCode への接続

### 4.1 自動設定（推奨）

```powershell
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <PUBLIC_URL> <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
```

このスクリプトの動作：
1. `~/.config/opencode/opencode.json` をタイムスタンプ付きでバックアップ
2. `providers["kaggle-qwen4"]` の `baseURL`/`apiKey`/モデル ID を更新
3. 最上位のデフォルトモデルを `kaggle-qwen4/qwen4-35b-a3b` に設定
4. 新しい `baseURL` の `/v1/models` を呼び、HTTP 200 とモデル ID の存在を検証

### 4.2 手動設定

`~/.config/opencode/opencode.json` の `providers` に追加：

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

完全な例は [`examples/opencode-provider.example.json`](examples/opencode-provider.example.json) を参照。
最上位の `"model": "kaggle-qwen4/qwen4-35b-a3b"` も設定します。
JSON の検証：

```powershell
.\.venv\Scripts\python.exe -c "import json,os; json.load(open(os.path.expanduser('~/.config/opencode/opencode.json'),encoding='utf-8')); print('ok')"
```

### 4.3 エンドツーエンド検証

```powershell
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s "Reply with exactly: OPENCODE_KAGGLE_OK" 200
```

その後、OpenCode でモデル `kaggle-qwen4/qwen4-35b-a3b` を選択して会話します。

## 5. 特性と実測性能（2026-12-26）

| モデル | Strata family / model | 結果 |
|---|---|---|
| Muse Glimmer 1.5 30B（llama.cpp IQ2_XS、参考） | — | 1–2 tok/s（遅すぎて断念） |
| **Qwen4-35B-A3B** | `qwen4-35b-a3b` / `GSQ-RCO-IQ2_S` | **840 トークン / 12.36 秒 ≈ 68 tok/s**、TTFT 0.5–1.3 秒 |
| Muse Glimmer 1.5 30B（Strata） | `glimmer` / `GSQ-RCO-IQ2_XS` | GPU キュー 44 分待機後に断念、未測定 |
| Qwen3.8-Flash-Next | `qwen` / `Q2_0` | カーネル準備済み、ベンチ予定 |
| Inkling-2-Mini | `inkling-2-mini` / `SQ-10` | カーネル準備済み、ベンチ予定 |

- **Qwen4 はデフォルトで思考（thinking）モード**のため、短い質問でも数百の推論トークンを使います。
  - 無効化：リクエスト body に `"chat_template_kwargs": {"enable_thinking": false}`（検証済み：4 トークン応答）
  - 削減：`"reasoning_effort": "low"`（Strata 対応）。例：[`examples/chat-thinking-off.example.json`](examples/chat-thinking-off.example.json)
  - OpenCode で常に無効にするには、プロバイダーに `"body": {"chat_template_kwargs": {"enable_thinking": false}}` を追加（現在は有効のまま）
- サーバーのコンテキスト：`262144` トークン。OpenCode プロバイダーの limit：context 262144、output 8192。
- Cloudflare クイックトンネルは約 100 秒応答がないと 524 を返します。OpenCode はストリーミングを使うので問題ありませんが、
  テストは常に `"stream": true` で行ってください。

## 6. セッション運用

- カーネルの最大実行時間は **12 時間**。終了するとトンネルとキーも失効します。
- GPU クォータは週 30 時間（`kaggle quota` の `refreshAt` を確認）。QUEUED 待機は消費されません。
- 無料アカウントの同時 GPU セッションは **2 つ**まで。ベンチは 1 つずつ単独で。

### 再起動（トンネル URL／キーのローテーション）

```powershell
# 1) 旧カーネルを停止（CLI に stop はなく、delete がセッションを終了。トンネルは HTTP 530 になる）
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y
# 2) 再度 push
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4
# 3) 監視
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60
# 4) 新しい PUBLIC_URL / API_KEY で OpenCode を更新
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <新しい PUBLIC_URL> <新しい API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
```

> 削除したスラッグの再利用が拒否される場合は、`kernel-metadata.json` の `id`/`title` を新しい名前に変更してください。

## 7. 別モデルへの切り替え

`kernels/` の別フォルダーを使います。**1 つずつ**：前のカーネルを削除してから次を push。

| モデル | フォルダー | family / model | サイズ・要件 | 備考 |
|---|---|---|---|---|
| Qwen4-35B-A3B | `kaggle-strata-qwen4` | `qwen4-35b-a3b` / `GSQ-RCO-IQ2_S` | 約 36 GB、最小 VRAM 14 GiB | **検証済み、68 tok/s** |
| Qwen3.8-Flash-Next | `kaggle-strata-qwen38` | `qwen` / `Q2_0` | ダウンロード 66.4 GB、arena 34 GB、推奨 RAM 48 GB | Kaggle のディスク／RAM が不足する場合は `coder`/`IQ1_M`（58.4 GB）または `gyro`/`Gyro-S`（58.5 GB）を試す |
| Inkling-2-Mini | `kaggle-strata-inkling` | `inkling-2-mini` / `SQ-10` | 10.47 GB `.strata` | 12 GiB カードで 100% VRAM のビルド、DFlash2 付き。`SQ-15`（14.35 GB）は T4 では境界線 |
| Muse Glimmer 1.5 30B | `kaggle-strata-glimmer` | `glimmer` / `GSQ-RCO-IQ2_XS` | 約 10 GiB | デンス 30B |

新しいカーネルを作るにはフォルダーをコピーし、3 か所を変更します。
1. `serve_strata.py` の `STRATA_FAMILY` デフォルト
2. `serve_strata.py` の `STRATA_MODEL` デフォルト
3. `kernel-metadata.json` の `id` と `title`

Qwen4 の代替ビルド：`GSQ-RCO-Q3_K_XXS`（15 GiB）、`GSQ-RCO-Q2_K_XL`（15 GiB）、`UD-IQ3_XXS`（16 GiB）。
16 GB の T4 ではぎりぎりか遅くなるため、デフォルトは `GSQ-RCO-IQ2_S` です。

### カーネルが実際に実行するコマンド

```bash
~/.local/bin/strata launch \
  --family <FAMILY> --model <MODEL> \
  --gpu 0 --parallel 1 --vision off --context 256k \
  --access cloudflare --port 8080 \
  --new-key --yes --no-tui
```

- `--access cloudflare` が cloudflared を見つけてクイックトンネルを起動します（`STRATA_CLOUDFLARED` でパス指定可）。
- `--new-key` は必須：キーがないとトンネルホスト名が DNS リバインディング保護に阻まれ
  `403 forbidden ... DNS rebinding protection` になります。キーがあるとこの検査は無効になり、
  代わりに全リクエストへ `Authorization: Bearer <key>` が必要です。
- キー確認：`strata launch --show-key`。
- `--no-tui` が終了してもサーバーはバックグラウンドで動き続け、カーネルスクリプトが 60 秒ごとに heartbeat を出します。

## 8. トラブルシューティング

| 症状 | 原因／対処 |
|---|---|
| ずっと `QUEUED` | Kaggle の無料 T4 ワーカー待ち。30〜60 分以上かかることがあり、クォータは消費されない。再 push しても順番は変わらない |
| `logs -f` が終わらない | サーバーが生きている間は正常（60 秒 heartbeat）。`watch_kernel.ps1` のように `BENCH` パターンで抜ける |
| QUEUED 中にログが空／`400 Bad Request ... /logs/stream` | QUEUED 中はログストリーム API が 400 を返す。RUNNING 後にのみログを追う |
| `403 forbidden ... DNS rebinding protection` | `--no-api-key` で起動した場合。`--new-key` で起動し Bearer キーを送る |
| キー発行後のローカル `/v1/models` が `401 Unauthorized` | キー設定後はローカルのポーリング／ベンチにも `Authorization: Bearer <key>` が必要（最新の `serve_strata.py` は付与済み） |
| `Maximum batch GPU session count of 2 reached` | 同時 GPU セッションが 2 を超過。使わないカーネルを `kaggle kernels delete <owner/slug> -y` で削除 |
| `'cp949' codec can't encode character ...` | PowerShell のエンコーディング。`$env:PYTHONIOENCODING='utf-8'` を設定して再実行 |
| トンネルが `HTTP 530` | カーネル停止または 12 時間セッション切れ。再起動手順を実行 |
| 非ストリーミングが 524／タイムアウト | Cloudflare クイックトンネルの 100 秒制限。`"stream": true` を使用 |
| `kaggle kernels status ... 404 Not Found` | スラッグの誤りまたは削除済み。`kaggle kernels list --mine` で確認 |
| カーネルが `ERROR` | 完了済みカーネルは `kaggle kernels logs <owner/slug>`（`-f` なし）で全ログ確認。ダウンロード失敗／ディスク不足を確認 |
| Qwen3.8 `Q2_0` のダウンロード／ロード失敗 | Kaggle のディスク／RAM 上限の可能性。`serve_strata.py` の `STRATA_MODEL`/`STRATA_FAMILY` を `IQ1_M`/`coder` または `Gyro-S`/`gyro` に変更 |
| OpenCode が古い URL を呼ぶ | 再起動で URL／キーが変わる。`update_opencode_provider.py` を再実行し OpenCode を再起動 |

## 9. セキュリティ上の注意

- `~/.kaggle/kaggle.json`、`~/.config/opencode/opencode.json`（API キーを含む）、カーネルログの `API_KEY` は秘密情報です。コミット・共有しないでください。
- Strata の API キーはトンネルが生きている間のみ有効です。カーネルを停止すると破棄され、再起動時に新しいキーが発行されます。
- トンネル URL は公開ですが、Bearer キーがなければ `/v1/*` は開きません。キーが漏れた場合はカーネルを削除・再起動してローテーションしてください。
- `kernel-metadata.json` の `is_private: true` を維持してください。
- このリポジトリに秘密情報は含まれていません。ログ／バックアップ／`kaggle.json`／`.venv` は `.gitignore` で除外されます。

## 10. コピー＆ペースト用チェックリスト

```powershell
cd <repo-folder>
$env:PYTHONIOENCODING='utf-8'

# （初回のみ）
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 5

# サーバーを push
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4

# RUNNING + BENCH を監視（別ターミナル推奨）
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60

# ログから値を確認
Select-String -Path out\qwen4\follow.txt -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH'

# OpenCode 接続 + 検証
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <PUBLIC_URL> <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s

# 実測
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s

# 停止
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y
```

## 11. リポジトリ構成

```
kaggle-strata-opencode/
├─ README.md / README.ko.md / README.ja.md / README.zh-TW.md / README.zh-CN.md
├─ kernels/
│  ├─ kaggle-strata-qwen4/     Qwen4-35B-A3B（qwen4-35b-a3b / GSQ-RCO-IQ2_S）— デフォルト
│  ├─ kaggle-strata-qwen38/    Qwen3.8-Flash-Next（qwen / Q2_0）
│  ├─ kaggle-strata-inkling/   Inkling-2-Mini（inkling-2-mini / SQ-10）
│  └─ kaggle-strata-glimmer/   Muse Glimmer 1.5（glimmer / GSQ-RCO-IQ2_XS）
├─ tools/
│  ├─ watch_kernel.ps1             QUEUED→RUNNING 監視 + ログ tail
│  ├─ measure_stream.py            ストリーミング tok/s・TTFT・usage 計測
│  └─ update_opencode_provider.py  OpenCode プロバイダーの更新／バックアップ／検証
├─ examples/
│  ├─ opencode-provider.example.json
│  └─ chat-thinking-off.example.json
├─ .gitignore
└─ LICENSE
```

## 12. 参考／ライセンス

- Strata Terminal/engine：MIT — <https://github.com/Niko1221/Strata>（本リポジトリは Strata をインストール・実行するのみで、そのコードを含みません）
- Qwen4-35B-A3B、Glimmer、Qwen3.8-Flash-Next、Inkling-2-Mini の重みは各モデル／配布元のライセンスに従います。
- 本リポジトリのスクリプトとドキュメント：MIT（[`LICENSE`](LICENSE)）。
