# 安装与使用 — Kaggle + Google Colab 的 Strata 256K（OpenCode + API）

[English](INSTALL_AND_USE_256K.md) | [한국어](INSTALL_AND_USE_256K.ko.md) | [日本語](INSTALL_AND_USE_256K.ja.md) | [繁體中文](INSTALL_AND_USE_256K.zh-TW.md) | **简体中文**

从头安装到使用：在 Google 免费 GPU 上用 **Strata** 引擎提供 **256K 上下文**模型，
并从 **OpenCode** 或任何 **OpenAI 兼容 API** 客户端使用。两个已验证的配置：

| 路径 | 免费硬件（2026-12-26） | 模型 | 上下文 | 实测 |
|---|---|---|---|---|
| **Kaggle** | 2 张 Tesla T4 15 GiB VRAM、RAM 约 29 GB（只用 **1 张**） | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | **256K** | 32K 基线 **约 68 tok/s**；256K 核心在免费 T4 队列中 QUEUED 75 分钟以上，基准测试待完成 |
| **Colab** | Tesla T4 15 GiB VRAM、**RAM 12 GiB** | Inkling-2-Mini `SQ-10` | **256K** | **20.37–20.58 tok/s**，首个 token 约 1 秒，43,265 个 token 记忆测验通过 |

> 详细故障排除与内存规划数字：[`SETUP_256K.md`](SETUP_256K.md) / [`SETUP_256K.ko.md`](SETUP_256K.ko.md)。Kaggle 基础操作手册：[`../README.md`](../README.md)。
>
> **一次只做一个：** GPU 会话 / 基准测试一次只跑一个。开始 Kaggle 核心前先停止 Colab，反之亦然。

---

## 0. 你会得到什么

```
[你的 PC]                        [免费 GPU 工作节点]              [互联网]
Python venv + kaggle CLI  push    Kaggle 核心 / Colab 运行时       Cloudflare 快速隧道
~/.kaggle/kaggle.json ─────────▶  ├ Strata Terminal（无需 sudo） ──▶ https://<random>.trycloudflare.com
google-colab-cli OAuth         ──▶  ├ strata launch --context 256k
OpenCode (~/.config/opencode)  ◀──┤  └ /v1/models、/v1/chat/completions（Bearer 密钥）
  kaggle-qwen4 / colab-inkling
```

- 每个请求都需要 `Authorization: Bearer <API_KEY>`（Strata 的 `--new-key`）。
- 隧道 URL **与** 密钥在每次重启时都会轮换 — 每次都要从日志重新读取。
- 请始终以 `"stream": true` 测试（Cloudflare 快速隧道会在约 100 秒无数据时中断非流式请求）。

---

## 1. 为什么这些模型适合 Google 的免费硬件

Google 免费方案目前提供 **Tesla T4**（VRAM 15 GiB）。两个平台的差异主要在主机 RAM，决定了模型选择：

| | Colab 免费 | Kaggle 免费 |
|---|---|---|
| VRAM | T4 15 GiB | T4 15 GiB 2 张（核心只用 **1 张**） |
| RAM | **12 GiB** | **约 29 GB** |
| 磁盘 | 约 113 GB | 充裕 |

依 Strata 自身规划器（Terminal 0.1.95，`strata_control/inkling_fit.py`、`qwen4_fit.py`）：

- **Inkling-2-Mini `SQ-10`**（`.strata` 10.47 GB，专家 100% 在 VRAM）→ 适合 Colab：
  在 256K 时全局 KV 池为 **4.295 GB（FP8）**，卸载到主机 RAM
  （`--kv-offload auto`，固定 4.29 GiB）；规划器判定 `fits: True, refuse: False`。
  实测：GPU 12,999 MiB / 15,360 MiB，主机 RAM 可用 10,076 MiB。
- **Qwen4-35B-A3B `GSQ-RCO-IQ2_S`**（下载约 36 GB，VRAM + RAM 混合，最低 VRAM 14 GiB）→ 适合 Kaggle：
  在 256K 时 KV / 状态为 **2.949 GiB**（int8）；引擎在 VRAM 中保留
  32,768 个 token 的窗口（0.693 GiB），并将 **2.578 GiB** 溢出到主机 RAM
  （`kv_spill_plan` → `hot_expert_floor`）。在 Colab 的 12 GiB RAM 上太紧张。
- **Qwen3.8-Flash-Next `Q2_0`** 建议 RAM 48 GB / arena 34 GB → 从免费方案中 **排除**
  （核心附作参考；备用方案为 `coder/IQ1_M`、`gyro/Gyro-S`）。

启动命令（两个平台通用，仅 family / model / port 不同）：

```bash
~/.local/bin/strata launch \
  --family <FAMILY> --model <MODEL> \
  --gpu 0 --parallel 1 --vision off --context 256k \
  --access cloudflare --port <8080|8081> \
  --new-key --yes --no-tui
```

- `--context 256k` = 262,144 个 token（两个 family 的上下文菜单都有 256K）。
- Colab 虚拟机上 **8080 端口已被 `node` 进程占用**，因此 Colab 请用 **8081**。
- `--new-key` 为必填：没有密钥时，隧道主机名会在 Strata 的 DNS 重新绑定检查中失败
  （`403 forbidden … DNS rebinding protection`）。

---

## 2. 前置条件

| 项目 | 备注 |
|---|---|
| Kaggle 账号 | 免费、已启用 GPU（手机验证） |
| Google 账号 | 免费，首次 OAuth 时在浏览器接受 Colab 服务条款 |
| 电脑 | Windows 11 + PowerShell（已测试），或 Linux/macOS（仅需调整路径） |
| Python | 3.10+（Windows 上以 3.14 测试） |
| 本地磁盘 | 数百 MB（venv）；模型只下载到远程工作节点 |

## 3. 初次安装（只做一次）

```powershell
git clone <repo-url> kaggle-strata-opencode
cd kaggle-strata-opencode

# 两个环境：Kaggle / 工具 与 Colab CLI
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle

python -m venv .venv-colab
.\.venv-colab\Scripts\python.exe -m pip install --upgrade pip google-colab-cli
.\.venv-colab\Scripts\colab.exe version          # Version: 0.8.1
```

### 3.1 Kaggle 凭据

Kaggle → **Settings → API → Create New Token** → 下载 `kaggle.json`。

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.kaggle" | Out-Null
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"

$env:PYTHONIOENCODING = 'utf-8'   # 避免 Windows cp949 编码崩溃
.\.venv\Scripts\kaggle.exe whoami
.\.venv\Scripts\kaggle.exe quota   # 免费方案：GPU 每周 30.00 小时
```

`~/.kaggle/kaggle.json` 是密码级的秘密 — 绝对不要提交或分享。

### 3.2 Colab CLI 首次 OAuth（浏览器一次性授权）

默认 `oauth2` 流程为 **远程复制粘贴** 流程（打印 URL，在 `Enter the authorization code:`
处等待；令牌存入操作系统钥匙圈）。

```powershell
# 最简单：交互式终端
.\.venv-colab\Scripts\colab.exe sessions
# 打开打印的 https://accounts.google.com/... URL，登录并批准
# （若出现“未验证的应用程序”请选择 Advanced -> Go to ...），再粘贴代码
```

或使用辅助工具（适合脚本 / 代理）：

```powershell
# 终端 1：驱动 CLI，将 URL 写入 colab-auth\url.txt（最多等 15 分钟）
.\.venv-colab\Scripts\python.exe .\colab\colab_auth_helper.py colab-auth .\.venv-colab\Scripts\colab.exe sessions

# 终端 2：等待期间
Get-Content .\colab-auth\url.txt
Set-Content -Path .\colab-auth\code.txt -Value '<authorization-code>' -Encoding ascii

.\.venv-colab\Scripts\colab.exe whoami   # 邮箱 + 权限 + 过期时间
.\.venv-colab\Scripts\colab.exe usage    # 免费账号：Current balance: 0.00 compute units
```

- 令牌存放在操作系统钥匙圈（Windows：凭据管理器）。仓库不会产生令牌文件。
- `colab-auth/` 与 `.venv-colab/` 已列入 `.gitignore`。
- 官方仅支持 Linux/macOS；Windows 11 + Python 3.14 venv 测试可运行。

---

## 4. Kaggle — Qwen4-35B-A3B 256K

### 4.1 Push 与监控

```powershell
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 10
# 一次只做一个：先删除先前的 GPU 核心（删除 = 停止；没有停止命令）
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y   # 若存在

# kernels/kaggle-strata-qwen4/serve_strata.py 默认 CONTEXT="256k"
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4

# 另一个终端 / 后台：QUEUED -> RUNNING 监视 + 日志跟踪
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4-256k -MaxMinutes 240
```

- `QUEUED` 等待不消耗配额，但免费 T4 工作节点队列可能超过 75 分钟（2026-12-26 实测）。
  重新 push 不会跳队列。
- 监视器在 `BENCH ...` 或错误时结束，并将日志写入 `out\qwen4-256k\follow.txt`。

### 4.2 读取端点并验证 256K

```powershell
Select-String -Path out\qwen4-256k\follow.txt -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH|heartbeat' | Select-Object -First 8

$url = '<日志中的 PUBLIC_URL>'
$key = '<日志中的 API_KEY>'

curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  "$url/v1/models" -H "Authorization: Bearer $key"
# 预期："max_model_len": 262144, "context_length": 262144, "n_ctx": 262144
```

### 4.3 基准测试

```powershell
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s `
  "Write a clear explanation of how GPU memory bandwidth affects LLM token generation speed. About 400 words." 700

# 约 36K 个 token 的提示词：必须超过旧 32K 上限并记住开头的暗号
.\.venv\Scripts\python.exe tools\long_context_probe.py "$url/v1" $key qwen4-35b-a3b-gsq-rco-iq2_s 3600 64
```

`long_context_probe.py` 只有在 `prompt_tokens > 32768` **且** 答案中有暗号时才会回报 `OK=True`。

### 4.4 连接 OpenCode

```powershell
.\.venv\Scripts\python.exe tools\update_opencode_provider.py $url $key qwen4-35b-a3b-gsq-rco-iq2_s
# 提供者 kaggle-qwen4，别名 qwen4-35b-a3b -> modelID qwen4-35b-a3b-gsq-rco-iq2_s
# baseURL <url>/v1、apiKey、reasoningField reasoning_content、上下文上限 262144
# 备份 ~/.config/opencode/opencode.json 并验证 GET /v1/models
```

手动替代：[`examples/opencode-provider.example.json`](../examples/opencode-provider.example.json)。

### 4.5 重新启动 / 停止 / 登出

```powershell
# 重新启动（URL / 密钥轮换）：删除 -> push -> 监视 -> 重新执行 update_opencode_provider.py
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y

# 登出：停用 CLI 凭据（改回 kaggle.json 即可重新登录）
Move-Item "$env:USERPROFILE\.kaggle\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json.disabled" -Force
```

---

## 5. Google Colab — Inkling-2-Mini `SQ-10` 256K

### 5.1 启动免费 T4 运行时并探测

```powershell
$colab = ".\.venv-colab\Scripts\colab.exe"
& $colab new -s strata-t4 --gpu T4      # -> Session READY（免费，0.00 compute units）
& $colab status -s strata-t4            # Hardware: T4 | Variant: GPU | Status: IDLE
& $colab exec -s strata-t4 -f .\colab\colab_probe.py
```

预期探测结果：`Tesla T4, 15360 MiB`、`Mem: 12Gi`、磁盘 `113G`、Python 3.13、
`strata: None`、`cloudflared: None`。若得到仅 CPU 的运行时，请停止并稍后再试 —
免费 T4 的可用性并不保证。

### 5.2 以 256K 上下文启动 Strata

`colab/serve_strata_colab.py` 会下载 cloudflared、安装 Strata Terminal，接着执行
`strata launch … --context 256k --port 8081 --new-key …`，用 `strata launch --show-key`
提取 `API_KEY`，等待 `/v1/models`，打印 `MODELS:` / `BENCH`，并每 60 秒 heartbeat。
启动器以 **分离（detached）** 方式启动服务器（日志：
`/content/strata-colab.log`、`/content/strata-work/strata-launch.log`）。

```powershell
# 启动器以路径执行，因此先上传到 /content/serve_strata_colab.py
& $colab upload -s strata-t4 .\colab\serve_strata_colab.py /content/serve_strata_colab.py

# 分离启动（立即返回："launched pid ... log /content/strata-colab.log"）
& $colab exec -s strata-t4 -f .\colab\colab_launch_server.py

# 循环轮询，直到出现 PUBLIC_URL / API_KEY / MODELS / BENCH（冷启动约 6–7 分钟，热重启约 4 分钟）
& $colab exec -s strata-t4 -f .\colab\colab_poll.py
```

调用之间 `colab status` 显示 `IDLE` 是正常的 — 分离服务器仍在运行。

### 5.3 验证、基准测试、长上下文探测

```powershell
$url = '<轮询中的 PUBLIC_URL>'
$key = '<轮询中的 API_KEY>'

curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  "$url/v1/models" -H "Authorization: Bearer $key"
# 预期：id inkling-2-mini-sq-10，max_model_len / context_length / n_ctx = 262144

.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key inkling-2-mini-sq-10 `
  "Count from 1 to 20, one number per line." 200
.\.venv\Scripts\python.exe tools\measure_stream.py "$url/v1" $key inkling-2-mini-sq-10 `
  "Write a clear explanation of how GPU memory bandwidth affects LLM token generation speed. About 400 words." 700
.\.venv\Scripts\python.exe tools\long_context_probe.py "$url/v1" $key inkling-2-mini-sq-10 3600 64
```

256K 验证结果（2026-12-26）：20.58 tok/s（首个 token 0.96 秒）、20.37 tok/s
（首个 token 0.98 秒）；长上下文探测：prompt 43,265 个 token，首个 token 113.49 秒
（预填约 381 tok/s），暗号回忆成功，`OK=True`。

### 5.4 连接 OpenCode

```powershell
.\.venv\Scripts\python.exe .\colab\update_opencode_colab.py $url $key inkling-2-mini-sq-10
# 提供者 colab-inkling，别名 inkling-2-mini -> modelID inkling-2-mini-sq-10
# baseURL <url>/v1、apiKey、reasoningField reasoning_content、上下文上限 262144
```

手动替代：[`examples/opencode-provider-colab.example.json`](../examples/opencode-provider-colab.example.json)。

### 5.5 重新启动 / 停止 / 登出

```powershell
# 在同一运行时重新启动（停止当前 Strata，以 256K 重新启动，轮询新 URL / 密钥）
& $colab exec -s strata-t4 -f .\colab\colab_stop_server.py
& $colab exec -s strata-t4 -f .\colab\colab_launch_server.py
& $colab exec -s strata-t4 -f .\colab\colab_poll.py

# 全部停止（释放 GPU），再登出
& $colab exec -s strata-t4 -f .\colab\colab_stop_server.py
& $colab stop -s strata-t4
& $colab sessions
& $colab logout          # 清除本地 OAuth2 令牌
```

---

## 6. API 使用（两个平台通用）

Base URL：`https://<random-words>.trycloudflare.com/v1` · 标头：`Authorization: Bearer <API_KEY>`

### 6.1 列出模型

```powershell
curl.exe -s -m 30 <BASE_URL>/models -H "Authorization: Bearer <API_KEY>"
```

### 6.2 聊天补全（建议流式）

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

请使用该平台提供的模型 ID（Colab 为 `inkling-2-mini-sq-10`）。响应以 SSE `data: {...}`
块流式传输；启用 `stream_options.include_usage` 时，最后一块会带 `usage`。

### 6.3 Thinking 控制

两个模型默认都是 thinking 模式（`reasoning_content` 块先于 `content`）。要减少短提示词的
reasoning token：

```json
"chat_template_kwargs": {"enable_thinking": false}
```

或降低强度：

```json
"reasoning_effort": "low"
```

示例：[`examples/chat-thinking-off.example.json`](../examples/chat-thinking-off.example.json)。
在 OpenCode 中，可在提供者加入 `"body": {"chat_template_kwargs": {"enable_thinking": false}}`
以默认停用 thinking（示例中目前默认启用）。

### 6.4 实用上限

- 输入上下文：**262,144 个 token**（OpenCode 示例的 `limit.input`）。
- 输出：服务器报告最多 262,136 个输出 token，但请使用合理值（200–4,096）—
  生成速度约 20 tok/s（Colab）/ 约 68 tok/s（Kaggle 32K 基线）。
- 长提示词：在 256K 下 T4 的预填很慢（Colab 实测 43K 个 token 约 381 tok/s；
  主机 KV 溢出另加 PCIe 成本）。超过 32K 的提示词请预留几分钟。

### 6.5 常见错误

| 症状 | 原因 / 解决方法 |
|---|---|
| `401 Unauthorized` | Bearer 密钥丢失 / 错误。密钥在每次重启时都会轮换 — 从日志或 `strata launch --show-key` 重新读取 |
| `403 … DNS rebinding protection` | 未以 `--new-key` 启动。请以 `--new-key` 重新启动，且每个请求都带 Bearer 密钥 |
| `524` / 超时（非流式） | Cloudflare 快速隧道约 100 秒限制。请使用 `"stream": true` |
| `HTTP 530` | 会话 / 核心已停止或过期（Kaggle 12 小时；Colab 运行时停止 / 被回收）。重新启动后重新执行 OpenCode 更新脚本 |
| `max_model_len` 为 32768 | 目前是 32K 启动。请以 `--context 256k`（`CONTEXT="256k"`）重新启动 |

---

## 7. OpenCode 使用

- 选择提供者模型：`kaggle-qwen4/qwen4-35b-a3b`（Kaggle）或
  `colab-inkling/inkling-2-mini`（Colab）。更新脚本会将其设为默认模型。
- 编辑 `~/.config/opencode/opencode.json` 后请重新启动 OpenCode。
- 隧道 URL / 密钥变更时，重新执行对应的更新脚本（§4.4 / §5.4）— 旧 URL 会返回 530，旧密钥会返回 401。
- 手动编辑后验证 JSON：

```powershell
.\.venv\Scripts\python.exe -c "import json,os; json.load(open(os.path.expanduser('~/.config/opencode/opencode.json'),encoding='utf-8')); print('ok')"
```

---

## 8. 实测结果（2026-12-26）

所有结果皆经 Cloudflare 快速隧道流式测量。

| 平台 | 模型 | 上下文 | 测试 | 首个 token | 总时间 | 完成 | 速度 |
|---|---|---|---|---|---|---|---|
| Kaggle T4 | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | 32K | 基线 | 0.5–1.3 秒 | 12.36 秒 | 840 | **约 68 tok/s** |
| Kaggle T4 | Qwen4-35B-A3B `GSQ-RCO-IQ2_S` | **256K** | 免费 T4 队列 QUEUED 75 分钟以上 | _pending_ | _pending_ | _pending_ | _pending_ |
| Colab T4 | Inkling-2-Mini `SQ-10` | 32K | 短 / 700 个 token | 0.94–1.02 秒 | 4.17–4.39 秒 / 33.0–34.3 秒 | 117 / 700 | 20.1–21.8 tok/s |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | 数 1–20 | **0.96 秒** | **4.42 秒** | 117 | **20.58 tok/s** |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | 约 400 字的解释 | **0.98 秒** | **33.87 秒** | 700 | **20.37 tok/s** |
| Colab T4 | Inkling-2-Mini `SQ-10` | **256K** | 43,265 个 token 的暗号回忆 | **113.49 秒** | 116.72 秒 | 62 | OK=True |

- **Colab 32K → 256K：** 解码速度几乎不变（约 20.5 tok/s）；成本在于预填
  （主机 KV 溢出）与固定约 4.3 GiB 主机 RAM。
- **Kaggle 256K：** 核心默认值为 256K，但 2026-12-26 的免费 T4 队列让它 `QUEUED` 超过
  75 分钟（等待期间不消耗配额）。队列较短时请用 `tools/watch_kernel.ps1` 重新 push 并监视。

---

## 9. 故障排除

| 症状 | 解决方法 |
|---|---|
| Kaggle 一直 `QUEUED` | 免费 T4 工作节点队列；30–60 分钟以上（实测 75 分钟以上）属正常。不消耗配额；重新 push 不会跳队列 |
| Kaggle 256K 启动时 OOM | 确认 `kaggle kernels logs <owner/slug>`（结尾不加 `-f`）。在启动列表中尝试 `--kv q4_0`（KV 约 1.72 GiB），或退回 `CONTEXT="128k"` |
| Colab `strata launch` 以代码 6 / "address already in use" 结束 | Colab 虚拟机上 8080 已被 `node` 占用。脚本使用 **8081** |
| Colab `SyntaxError: invalid non-printable character U+FEFF` | 本地脚本以 **含 BOM** 的 UTF-8 保存（Windows PowerShell 5.1 的 `Set-Content -Encoding UTF8`）。请以无 BOM 的 UTF-8 保存 |
| Colab 首次 `colab sessions` 停在 "Enter the authorization code:" | OAuth 远程复制粘贴流程。打开 URL 并批准后粘贴代码 — 或使用 `colab/colab_auth_helper.py`（§3.2）。代码很快过期 |
| Colab `colab new --gpu T4` 得到仅 CPU 的运行时 | 免费 T4 无空位。用 `colab status -s strata-t4` + `colab exec -f colab/colab_probe.py` 检查 `nvidia-smi`；停止后稍后再试 |
| Colab 256K 启动时 OOM / 运行时死亡 | RAM 12 GiB 中固定约 4.3 GiB 主机 KV。请使用全新会话；仍不行则在 `colab_launch_server.py` 中退回 `CONTEXT="128k"` |
| 服务器运行中 `colab status` 仍显示 `IDLE` | 调用之间的正常状态 — 分离服务器仍在运行。请用 `colab_poll.py` / `/v1/models` 确认 |
| `long_context_probe.py` 回报 `OK=False` | 确认 `prompt_tokens`；若 ≤ 32768，表示服务器不是 256K。确认 `/v1/models` 是否显示 `max_model_len: 262144`，编辑 `CONTEXT` 后重新启动 |

---

## 10. 安全性与 Colab 免费方案条款

- `PUBLIC_URL` + `API_KEY`、`~/.kaggle/kaggle.json`、`~/.config/opencode/opencode.json`
  （含备份）、`colab-auth/`、`out/`、`colab-output/` 都是秘密 / 本地状态 —
  已由 `.gitignore` 排除。绝对不要提交含有有效 URL / 密钥的日志。
- Colab OAuth 令牌存放在操作系统钥匙圈；`colab-auth/code.txt` 为一次性，使用后请删除。
- **Colab 免费方案（0 compute unit）：** Google 的 FAQ 禁止诸多事项，包括绕过笔记本
  UI 以主要通过网页 UI 互动、使用 SSH shell / 远程桌面等远程控制、与互动式计算无关的
  文件托管 / 媒体传输或其他网络服务，以及连接远程代理。违反者可能使运行时 **不经
  警告即被终止**。请将 Colab 路径视为短时间互动 / 实验用途，而非全天候 24/7 后端 —
  持续服务请以 Kaggle（公开每周 30 小时、核心 API、RAM 约 29 GB）为主。

---

## 11. 仓库结构

```
kaggle-strata-opencode/
├─ README.md / README.ko.md / README.ja.md / README.zh-TW.md / README.zh-CN.md
├─ docs/
│  ├─ INSTALL_AND_USE_256K.md    ← 本指南（English）
│  ├─ INSTALL_AND_USE_256K.ko.md ← 韩文版
│  ├─ INSTALL_AND_USE_256K.ja.md ← 日文版
│  ├─ INSTALL_AND_USE_256K.zh-TW.md ← 繁體中文版
│  ├─ INSTALL_AND_USE_256K.zh-CN.md ← 本指南（简体中文）
│  ├─ SETUP_256K.md              ← Kaggle + Colab 256K 设置指南（English）
│  └─ SETUP_256K.ko.md           ← 韩文版
├─ kernels/
│  ├─ kaggle-strata-qwen4/       Qwen4-35B-A3B (qwen4-35b-a3b / GSQ-RCO-IQ2_S) — CONTEXT 256k
│  ├─ kaggle-strata-inkling/     Inkling-2-Mini (inkling-2-mini / SQ-10) — CONTEXT 256k
│  ├─ kaggle-strata-qwen38/      Qwen3.8-Flash-Next (qwen / Q2_0) — 需要 RAM 48 GB
│  └─ kaggle-strata-glimmer/     Muse Glimmer 1.5 (glimmer / GSQ-RCO-IQ2_XS)
├─ colab/
│  ├─ serve_strata_colab.py      Strata + cloudflared 运行时 (256K, 端口 8081)
│  ├─ colab_launch_server.py     分离启动器 (inkling-2-mini / SQ-10 / 256k / 8081)
│  ├─ colab_stop_server.py       停止服务器
│  ├─ colab_poll.py / colab_probe.py / colab_auth_helper.py
│  └─ update_opencode_colab.py   OpenCode 提供者 "colab-inkling"
├─ tools/
│  ├─ watch_kernel.ps1           QUEUED -> RUNNING 监视 + 日志跟踪
│  ├─ measure_stream.py          流式 tok/s、首个 token、usage 测量
│  ├─ long_context_probe.py      超过 32K 的提示词 + 暗号回忆测试
│  └─ update_opencode_provider.py  OpenCode 提供者 "kaggle-qwen4"
├─ examples/
│  ├─ opencode-provider.example.json
│  ├─ opencode-provider-colab.example.json
│  └─ chat-thinking-off.example.json
├─ .gitignore
└─ LICENSE
```
