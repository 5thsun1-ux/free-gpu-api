# Kaggle 免费 GPU + Strata + OpenCode

[English](README.md) | [한국어](README.ko.md) | [日本語](README.ja.md) | [繁體中文](README.zh-TW.md) | **简体中文**


在 Kaggle 免费 T4 GPU 上用 **Strata** 引擎运行 **Qwen4-35B-A3B**（MoE），
通过 Strata 内置的 Cloudflare 快速隧道对外提供服务，并以 OpenAI 兼容 API 接入 **OpenCode**
的完整操作手册。实测结果（2026-12-26）：**约 68 tok/s**，首个 token 0.5–1.3 秒。


## 📋 本仓库包含的内容

本仓库按 4 个系列组织。每个 API 系列的指南在开头都写明
**数据条件（提示词训练 / 保留）**和 **OpenCode 的数据条件**。

### 免费 API 系列

1. **Gemini（免费 API）** — [docs/RUN_GEMINI.md](docs/RUN_GEMINI.md)
2. **NVIDIA NIM（免费开发者）** — [docs/RUN_NVIDIA.md](docs/RUN_NVIDIA.md)
3. **Groq（免费）** — [docs/RUN_GROQ.md](docs/RUN_GROQ.md)
4. **OpenRouter（免费模型）** — [docs/RUN_OPENROUTER.md](docs/RUN_OPENROUTER.md)
5. **Cloudflare Workers AI（免费）** — [docs/RUN_CLOUDFLARE.md](docs/RUN_CLOUDFLARE.md)
6. **DeepSeek（网页聊天 API 绕行）** — [5thsun1-ux/ds-free-api](https://github.com/5thsun1-ux/ds-free-api) · [docs/DEEPSEEK.md](docs/DEEPSEEK.md)
7. **EXAONE（免费 API）** — [docs/RUN_EXAONE.md](docs/RUN_EXAONE.md)

### 租赁系列（免费租赁 GPU/TPU）

1. **Kaggle（免费租赁 GPU）** — [README（本文件）](#2-initial-setup-once) · [docs/INSTALL_AND_USE_256K.md](docs/INSTALL_AND_USE_256K.md)
2. **Kaggle TPU v5e-8（免费租赁 TPU）** — [docs/KAGGLE_TPU.md](docs/KAGGLE_TPU.md) · `kernels/kaggle-tpu-v5e8/`
3. **Colab（免费租赁 GPU）** — [docs/RUN_COLAB.md](docs/RUN_COLAB.md)

### 模型自动配置系列（本地）

1. **语言模型** — [local-ai/LOCAL_AI_AGENT_GUIDE.zh-CN.md](local-ai/LOCAL_AI_AGENT_GUIDE.zh-CN.md)
2. **图像模型** — [universal-guides/image-studio.md](universal-guides/image-studio.md)
3. **视频模型** — [universal-guides/video-studio.md](universal-guides/video-studio.md)
4. **语音模型** — [universal-guides/tts.md](universal-guides/tts.md)
5. **音乐模型** — [universal-guides/ace-music.md](universal-guides/ace-music.md)

### 自动运行启动器系列

1. **一键启动器** — [docs/LAUNCHER.md](docs/LAUNCHER.md) · `tools/api_buttons.py` · `tools/launch_all.py`
2. **编排启动器（Pool Gateway + GUI）** — [docs/POOL_GATEWAY.md](docs/POOL_GATEWAY.md) · [docs/MULTI_AGENT_PLAN.ko.md](docs/MULTI_AGENT_PLAN.ko.md) · `tools/pool_gateway.py` · `tools/pool_dashboard.py` · `tools/pool_config.json` · `examples/test_google_set.mjs`

### 🤖 将本仓库交给代理时

代理（如 OpenCode）收到本仓库时，应**先询问要设置哪些，或选择全部**，再只设置选中的项目：

> 「本仓库收录了 1. Gemini（免费 API） 2. EXAONE（免费 API） 3. Kaggle（免费租用 GPU）
> 4. Colab（免费租用 GPU） 5. DeepSeek（聊天 API 绕道） 6. 本地语言模型设置
> 7. 本地图像模型设置 8. 本地视频模型设置 9. 本地语音模型设置
> 10. 本地音乐模型设置 11. 一键启动器。请问要设置哪些？请选择编号，或选择『全部』。」

代理规则：**一次只设置一项**；能自动化的自动执行，其余按链接指南执行，并报告需要用户处理的部分（API 密钥、OAuth、账号）。
DeepSeek 网页聊天 API 绕道必须使用**专用账号**（有封锁风险）。不要提交密钥或令牌。
免费 API（Gemini 等）仅在模型各自的 **RPM、TPM、RPD 规格内**调用；遇到 429 时先等待提示的重试时间，再切换其他模型。

> **256K 上下文（Kaggle + Colab）：** 内核默认 --context 256k，并附 Colab 脚本。完整指南见 [docs/SETUP_256K.md](docs/SETUP_256K.md)（含内存规划、基准与使用条款注意事项）。下方 Kaggle 步骤仍然适用，现以 256K 运行。

> **从头安装：** [docs/INSTALL_AND_USE_256K.zh-CN.md](docs/INSTALL_AND_USE_256K.zh-CN.md) 涵盖初次安装、Google 免费 T4 的模型选定、OpenCode 与 API 使用。

## 0. 总览

```
[本机 PC]                        [Kaggle 免费 GPU 工作节点]             [互联网]
Python venv + kaggle CLI  push   serve_strata.py（1 张 T4，12 小时会话）
~/.kaggle/kaggle.json  ─────────▶  ├ 自动安装 Strata Terminal（无需 sudo）
OpenCode                           ├ 下载/加载 Qwen4 GGUF（约 36 GB）
~/.config/opencode/opencode.json   ├ strata launch --access cloudflare ──▶ https://<random>.trycloudflare.com
  （kaggle-qwen4 provider）  ◀─────┤  + --new-key（必须有 API 密钥）
                                    └ /v1/models、/v1/chat/completions（Bearer 认证）
```

- GPU：Kaggle 免费 `NvidiaTeslaT4` 只用 **1 张**（`--gpu 0 --parallel 1`，16 GB VRAM）。
- 引擎：Strata Terminal v0.2.42 / engine 0.1.94（MIT），安装到启动全部由 kernel 自动完成。
- 模型：`qwen4-35b-a3b` 系列 `GSQ-RCO-IQ2_S`（2.75 bpw，最低 14 GiB VRAM，**256K 上下文**）。
- 隧道：Strata 内置 `--access cloudflare`（cloudflared quick tunnel）＋ API 密钥。
- 每周额度：GPU 30 小时/周。**QUEUED 等待时间不计费。**
- 最大变量：**Kaggle T4 工作节点队列**。启动可能需要 30–60 分钟以上。

## 1. 前置条件

| 项目 | 说明 |
|---|---|
| Kaggle 账号 | 免费，且已可使用 GPU |
| Kaggle API 令牌 | Kaggle → Settings → API → **Create New Token** → 下载 `kaggle.json` |
| PC | 以 Windows PowerShell 为主（Linux/macOS 只需调整路径） |
| Python | 3.10 以上（使用 venv） |
| 磁盘（PC） | 几十 MB（模型由 Kaggle 端下载） |

> 引擎与模型（约 36 GB）会下载到 Kaggle 容器的磁盘。

## 2. 初始设置（仅需一次）

```powershell
git clone <repo-url> kaggle-strata-opencode
cd kaggle-strata-opencode
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle
```

放置 Kaggle 凭据：

```powershell
New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.kaggle" | Out-Null
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 5
.\.venv\Scripts\kaggle.exe quota
```

- `~/.kaggle/kaggle.json` 等同于密码，切勿提交或分享。
- 在 Windows PowerShell 若出现乱码或编码错误，请先设置 `$env:PYTHONIOENCODING='utf-8'`（避免 cp949 崩溃）。
- `kernel-metadata.json` 中的 `id`/`title` 以及命令里的 `your-kaggle-username` 是本项目作者的 Kaggle 账号。
  若使用其他账号，请把所有 `kernels/*/kernel-metadata.json` 的 `id`/`title` 改为 `你的账号/<slug>`。

## 3. 启动服务器 Kernel（Qwen4）

### 3.1 检查并发会话

Kaggle 免费账号最多可同时运行 **2 个 GPU 会话**。基准测试请 **一次只跑一个**。

```powershell
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 10
```

> 若已有 2 个在运行，push 会报 `Maximum batch GPU session count of 2 reached`。
> 不用的 kernel 请用 `kaggle kernels delete <owner/slug> -y` 删除。

### 3.2 Push

```powershell
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4
.\.venv\Scripts\kaggle.exe kernels status your-kaggle-username/kaggle-strata-qwen4
```

### 3.3 等待 RUNNING 并监视日志

`kaggle kernels logs -f` 在 **服务器存活期间不会结束**（每 60 秒输出 heartbeat）。
且 QUEUED 期间日志流 API 会返回 400。`tools/watch_kernel.ps1` 同时处理这两种情况。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60
```

- 日志出现 `BENCH ...` 或 `Traceback`/`RuntimeError` 时结束；可放到后台运行。
- 状态变化：`out\qwen4\status.txt`；原始日志：`out\qwen4\follow.txt`。
- **QUEUED 可能持续 30–60 分钟以上。** 等待不消耗 GPU 额度，重新 push 也不能插队。
- 可随时用 `kaggle kernels status <owner/slug>` 查看：`QUEUED → RUNNING → COMPLETE/ERROR`。

### 3.4 从日志读取的值

进入 RUNNING 后，kernel 会自动安装 cloudflared 与 Strata Terminal，下载引擎和模型，
启动服务器与隧道，并输出（首次加载模型约 60 秒）：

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

- **`PUBLIC_URL` 与 `API_KEY` 每次重启 kernel 都会变化。** 每次都要重做 3.5 和第 5 节。

### 3.5 验证隧道/API 并测速

```powershell
curl.exe -s -m 30 -w "`nHTTP:%{http_code} time:%{time_total}s`n" `
  <PUBLIC_URL>/v1/models -H "Authorization: Bearer <API_KEY>"

$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
# 可选参数："<提示词>" <max_tokens>
```

## 4. 连接 OpenCode

### 4.1 自动配置（推荐）

```powershell
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <PUBLIC_URL> <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
```

脚本会：
1. 以时间戳备份 `~/.config/opencode/opencode.json`
2. 更新 `providers["kaggle-qwen4"]` 的 `baseURL` / `apiKey` / 模型 ID
3. 将顶层默认模型设为 `kaggle-qwen4/qwen4-35b-a3b`
4. 调用新 `baseURL` 的 `/v1/models`，验证 HTTP 200 及模型 ID 存在

### 4.2 手动配置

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

完整示例见 [`examples/opencode-provider.example.json`](examples/opencode-provider.example.json)。
同时设置顶层 `"model": "kaggle-qwen4/qwen4-35b-a3b"`。
校验 JSON：

```powershell
.\.venv\Scripts\python.exe -c "import json,os; json.load(open(os.path.expanduser('~/.config/opencode/opencode.json'),encoding='utf-8')); print('ok')"
```

### 4.3 端到端验证

```powershell
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s "Reply with exactly: OPENCODE_KAGGLE_OK" 200
```

之后在 OpenCode 选择模型 `kaggle-qwen4/qwen4-35b-a3b` 即可对话。

## 5. 特性与实测性能（2026-12-26）

| 模型 | Strata family / model | 结果 |
|---|---|---|
| Muse Glimmer 1.5 30B（llama.cpp IQ2_XS，参考） | — | 1–2 tok/s（太慢，放弃） |
| **Qwen4-35B-A3B** | `qwen4-35b-a3b` / `GSQ-RCO-IQ2_S` | **840 tokens / 12.36 秒 ≈ 68 tok/s**，TTFT 0.5–1.3 秒 |
| Muse Glimmer 1.5 30B（Strata） | `glimmer` / `GSQ-RCO-IQ2_XS` | 在 GPU 队列等待 44 分钟后放弃，未测 |
| Qwen3.8-Flash-Next | `qwen` / `Q2_0` | kernel 已备好，待测 |
| Inkling-2-Mini | `inkling-2-mini` / `SQ-10` | kernel 已备好，待测 |

- **Qwen4 默认是思考（thinking）模式**，短问题也可能消耗数百个推理 token。
  - 关闭：请求 body 加入 `"chat_template_kwargs": {"enable_thinking": false}`（验证：回复 4 个 token）
  - 降低：`"reasoning_effort": "low"`（Strata 支持）。示例：[`examples/chat-thinking-off.example.json`](examples/chat-thinking-off.example.json)
  - 若要在 OpenCode 默认关闭，在 provider 加入 `"body": {"chat_template_kwargs": {"enable_thinking": false}}`（当前默认开启）
- 服务器上下文：`262144` token。OpenCode provider limit：context 262144、output 8192。
- Cloudflare 快速隧道在约 100 秒无数据时返回 524。OpenCode 使用流式不受影响，
  但测试请始终使用 `"stream": true`。

## 6. 会话运维

- kernel 最长运行 **12 小时**；结束后隧道与密钥也随之失效。
- GPU 额度每周 30 小时（以 `kaggle quota` 的 `refreshAt` 为准）。QUEUED 等待不扣额度。
- 免费账号最多同时 **2 个 GPU 会话**；基准测试请一次一个。

### 重启（轮换隧道 URL/密钥）

```powershell
# 1) 停止旧 kernel（CLI 没有 stop 命令，delete 会结束会话；隧道会返回 HTTP 530）
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y
# 2) 重新 push
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4
# 3) 监视
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60
# 4) 用新的 PUBLIC_URL / API_KEY 更新 OpenCode
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <NEW_PUBLIC_URL> <NEW_API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s
```

> 若 Kaggle 拒绝复用已删除的 slug，请把 `kernel-metadata.json` 的 `id`/`title` 改为新名称。

## 7. 切换模型

直接使用 `kernels/` 中的其他文件夹。**一次一个**：先删除前一个 kernel，再 push 下一个。

| 模型 | 文件夹 | family / model | 大小/要求 | 备注 |
|---|---|---|---|---|
| Qwen4-35B-A3B | `kaggle-strata-qwen4` | `qwen4-35b-a3b` / `GSQ-RCO-IQ2_S` | 约 36 GB，最低 14 GiB VRAM | **已验证，68 tok/s** |
| Qwen3.8-Flash-Next | `kaggle-strata-qwen38` | `qwen` / `Q2_0` | 下载 66.4 GB，arena 34 GB，建议 RAM 48 GB | 若 Kaggle 磁盘/RAM 不足，可改试 `coder`/`IQ1_M`（58.4 GB）或 `gyro`/`Gyro-S`（58.5 GB） |
| Inkling-2-Mini | `kaggle-strata-inkling` | `inkling-2-mini` / `SQ-10` | 10.47 GB `.strata` | 12 GiB 显卡 100% VRAM 版本，含 DFlash2。`SQ-15`（14.35 GB）在 T4 上偏紧 |
| Muse Glimmer 1.5 30B | `kaggle-strata-glimmer` | `glimmer` / `GSQ-RCO-IQ2_XS` | 约 10 GiB | dense 30B |

新增模型 kernel：复制文件夹并修改三处。
1. `serve_strata.py` 的 `STRATA_FAMILY` 默认值
2. `serve_strata.py` 的 `STRATA_MODEL` 默认值
3. `kernel-metadata.json` 的 `id` 与 `title`

Qwen4 其他版本：`GSQ-RCO-Q3_K_XXS`（15 GiB）、`GSQ-RCO-Q2_K_XL`（15 GiB）、`UD-IQ3_XXS`（16 GiB）。
在 16 GB T4 上偏紧或较慢，因此默认使用 `GSQ-RCO-IQ2_S`。

### kernel 实际执行的命令

```bash
~/.local/bin/strata launch \
  --family <FAMILY> --model <MODEL> \
  --gpu 0 --parallel 1 --vision off --context 256k \
  --access cloudflare --port 8080 \
  --new-key --yes --no-tui
```

- `--access cloudflare` 会查找 cloudflared 并启动快速隧道（可用 `STRATA_CLOUDFLARED` 指定路径）。
- `--new-key` 为必需：没有密钥时，隧道主机会被 Strata 的 DNS 重绑定保护拦截，
  出现 `403 forbidden ... DNS rebinding protection`。有密钥后此检查关闭，但所有请求都需带
  `Authorization: Bearer <key>`。
- 查看密钥：`strata launch --show-key`。
- `--no-tui` 结束后服务器仍在后台运行；kernel 脚本每 60 秒输出一次 heartbeat。

## 8. 故障排查

| 症状 | 原因/处理 |
|---|---|
| 一直 `QUEUED` | 等待 Kaggle 免费 T4 工作节点；可能 30–60 分钟以上，不扣额度，重新 push 无效 |
| `logs -f` 一直不结束 | 服务器存活期间属正常（60 秒 heartbeat）。像 `watch_kernel.ps1` 一样用 `BENCH` 模式跳出 |
| QUEUED 时日志空白／`400 Bad Request ... /logs/stream` | QUEUED 期间日志流 API 返回 400。请在 RUNNING 后再追日志 |
| `403 forbidden ... DNS rebinding protection` | 以 `--no-api-key` 启动。改用 `--new-key` 并携带 Bearer 密钥 |
| 取得密钥后本机 `/v1/models` 返回 `401 Unauthorized` | 设置密钥后，本机轮询/测试也需 `Authorization: Bearer <key>`（最新 `serve_strata.py` 已包含） |
| `Maximum batch GPU session count of 2 reached` | 并发 GPU 会话超过 2 个。用 `kaggle kernels delete <owner/slug> -y` 删除不用的 kernel |
| `'cp949' codec can't encode character ...` | PowerShell 编码问题。设置 `$env:PYTHONIOENCODING='utf-8'` 后重跑 |
| 隧道返回 `HTTP 530` | kernel 已停止或 12 小时会话到期。执行重启流程 |
| 非流式请求 524／超时 | Cloudflare 快速隧道 100 秒限制。改用 `"stream": true` |
| `kaggle kernels status ... 404 Not Found` | slug 拼错或 kernel 已删除。用 `kaggle kernels list --mine` 确认 |
| kernel 状态 `ERROR` | 已结束的 kernel 用 `kaggle kernels logs <owner/slug>`（不加 `-f`）查看完整日志，检查下载失败/磁盘不足 |
| Qwen3.8 `Q2_0` 下载/加载失败 | 可能是 Kaggle 磁盘/RAM 上限。把 `serve_strata.py` 的 `STRATA_MODEL`/`STRATA_FAMILY` 改为 `IQ1_M`/`coder` 或 `Gyro-S`/`gyro` |
| OpenCode 仍调用旧 URL | 重启后 URL/密钥会轮换。重跑 `update_opencode_provider.py` 并重启 OpenCode |

## 9. 安全注意事项

- `~/.kaggle/kaggle.json`、`~/.config/opencode/opencode.json`（含 API 密钥）和 kernel 日志中的 `API_KEY` 都是机密。切勿提交或分享。
- Strata API 密钥仅在隧道存活期间有效；停止 kernel 即作废，重启会签发新密钥。
- 隧道 URL 是公开的，但没有 Bearer 密钥无法访问 `/v1/*`。若密钥泄露，请删除并重启 kernel 以轮换。
- 请保持 `kernel-metadata.json` 的 `is_private: true`。
- 本仓库不包含任何机密；日志、备份、`kaggle.json`、`.venv` 均由 `.gitignore` 排除。

## 10. 复制粘贴检查清单

```powershell
cd <repo-folder>
$env:PYTHONIOENCODING='utf-8'

# （一次）
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle
Copy-Item "<Downloads>\kaggle.json" "$env:USERPROFILE\.kaggle\kaggle.json"
.\.venv\Scripts\kaggle.exe kernels list --mine --page-size 5

# 推送服务器 kernel
.\.venv\Scripts\kaggle.exe kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4

# 监视 RUNNING + BENCH（建议另开终端）
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\watch_kernel.ps1 `
  -Kernel your-kaggle-username/kaggle-strata-qwen4 -OutDir out\qwen4 -MaxMinutes 60

# 从日志读取数值
Select-String -Path out\qwen4\follow.txt -Pattern 'PUBLIC_URL|API_KEY|MODELS:|BENCH'

# 连接 OpenCode 并验证
.\.venv\Scripts\python.exe tools\update_opencode_provider.py <PUBLIC_URL> <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s

# 实测
.\.venv\Scripts\python.exe tools\measure_stream.py <PUBLIC_URL>/v1 <API_KEY> qwen4-35b-a3b-gsq-rco-iq2_s

# 停止
.\.venv\Scripts\kaggle.exe kernels delete your-kaggle-username/kaggle-strata-qwen4 -y
```

## 11. 仓库结构

```
kaggle-strata-opencode/
├─ README.md / README.ko.md / README.ja.md / README.zh-TW.md / README.zh-CN.md
├─ kernels/
│  ├─ kaggle-strata-qwen4/     Qwen4-35B-A3B（qwen4-35b-a3b / GSQ-RCO-IQ2_S）— 默认
│  ├─ kaggle-strata-qwen38/    Qwen3.8-Flash-Next（qwen / Q2_0）
│  ├─ kaggle-strata-inkling/   Inkling-2-Mini（inkling-2-mini / SQ-10）
│  └─ kaggle-strata-glimmer/   Muse Glimmer 1.5（glimmer / GSQ-RCO-IQ2_XS）
├─ tools/
│  ├─ watch_kernel.ps1             监视 QUEUED→RUNNING + 日志 tail
│  ├─ measure_stream.py            流式 tok/s、TTFT、usage 测量
│  └─ update_opencode_provider.py  更新/备份/验证 OpenCode provider
├─ examples/
│  ├─ opencode-provider.example.json
│  └─ chat-thinking-off.example.json
├─ .gitignore
└─ LICENSE
```

## 12. 参考/许可证

- Strata Terminal/engine：MIT — <https://github.com/Niko1221/Strata>（本仓库仅安装和运行 Strata，不包含其代码）
- Qwen4-35B-A3B、Glimmer、Qwen3.8-Flash-Next、Inkling-2-Mini 的权重遵循各自模型/发布方的许可证。
- 本仓库脚本与文档：MIT（[`LICENSE`](LICENSE)）。
