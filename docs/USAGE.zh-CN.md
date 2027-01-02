# 使用方法 — API 与本地的交叉活用

**简体中文** | [English](USAGE.md) | [한국어](USAGE.ko.md) | [日本語](USAGE.ja.md) | [繁體中文](USAGE.zh-TW.md)

这个仓库的核心是 **用免费 API 像本地 AI 一样工作**。本地有时慢、有时
卡住，API 有配额，租用 GPU 每次都是空的。所以交叉使用：**API 调度，
本地做重活，API 判定**。

只需记住三个工具：

| 工具 | 用途 |
|---|---|
| **仪表盘** `pool_dashboard.py`（桌面 `AI 풀 컨트롤.lnk`） | 启动网关、检查链路、连接租赁、检查本地 |
| **Free API 启动器** `api_buttons.py`（桌面 `api-buttons.lnk`） | 连接各 API 密钥、加载/卸载本地引擎 |
| **OpenCode** `pool/orchestrator` · `pool/worker` · `pool/verifier` · `pool/quick` · `pool/burst` | 实际工作（网关在背后） |

网关运行在 `http://127.0.0.1:8095/v1`。在仪表盘点击 **▶ 启动**，
网关就会启动并注册到 OpenCode。

## 1. 完全用 API

本地关着、没有租赁，只有 API 的池也能运转。网关按 Flash-Lite →
免费 API（Groq/NVIDIA/OpenRouter/Cloudflare）→ Flash 的顺序回退。

- 单发问答：`pool/quick`（仅 Flash-Lite 4 种，无子代理）
- 规划、验证、拆解：`pool/orchestrator`
- 大量重复：`pool/worker`，突发：`pool/burst`

免费上限很小（例如 Groq 10 RPM / 100 RPD，OpenRouter 20 RPM /
50 RPD）。禁止并行猛打。429 时网关会自动切换到下一个模型。

## 2. 用 API 编写编排来活用

编排器拆解任务，交给工作者，验证者交叉确认。由 API 调度，所以本地
关着也能跑通整个流水线。

1. 仪表盘 **▶ 启动** → 在 OpenCode 中 `/agent pool-orchestrator`
2. 一次把任务丢过去。编排器会拆解。
3. 结果以“结论 + 证据 + 不确定性”回收。

所有代理共用同一个配额池，不要把同一个问题重复发给多个工作者。轻量
问题用 `pool/quick`，完整编排器只用于规划、验证和拆解。

## 3. API 与本地的交叉活用

本地（Amperite/Basalt）擅长韩语专精、私有数据、无限调用；API 快且
判定干净。分工如下：

| 工作 | 交给 |
|---|---|
| 规划、拆解、调度 | API（编排器） |
| 长文生成、重复工作、私有数据 | 本地 |
| 判定、验证、摘要 | API（验证者） |
| 媒体生成 | 本地（ComfyUI/Wan/TTS/ACE） |
| 媒体指令、队列管理 | API（见第 6 条） |

仪表盘工作者的 4 层就是这个顺序：Flash-Lite/Gemma → 免费 API →
租赁（Kaggle→TPU→Colab）→ 本地 → DeepSeek（OpenCode）。

## 4. 本地不工作时 — 先用 API 整理状态，再回到本地

本地卡住或回答异常时，不要先花时间修。**先用 API 整理当前状态**。

1. 问 `pool/quick` 或编排器，拿到**摘要（进度 + 下一步）**。
2. 在仪表盘查看本地状态（DOWN 就进第 3 步）。
3. 在 Free API 启动器的本地栏目点 **停止**，再按模型按钮重新加载。
4. 把摘要交给本地，继续工作。

有了摘要，本地重启后上下文也不会断。这就是交叉活用 的核心。

## 5. 本地模型从 RAM 下不来时 — 用 API 卸下后再重新加载

本地模型留在内存里下不来时，就没地方装下一个模型，陷入无法工作状态。
这时用 API 整理状态后卸下。

1. 让 API 整理当前工作状态（同第 4 条）。
2. 点 Free API 启动器本地栏目的 **停止** 按钮。结束占用端口的 PID，
   卸下引擎进程。
3. 确认 RAM 空了后，再按模型按钮重新加载。
4. 把摘要交给本地，继续工作。

仪表盘的本地加载也是先杀端口 PID 再启动，所以切换引擎用同样方式。
不要另开窗口直接再启一次 — 两个进程占一个端口会一起乱掉。

## 6. 媒体模型用本地，控制用 API

本地同时做媒体生成和控制（提示词、队列、判定）时，本地会忙得两边都
慢。**媒体用本地，控制用 API** 效果更强。

- 媒体：Kaggle/Colab/本地 ComfyUI（图像 Anima/MOSS、视频 Wan2.1、
  TTS Qwen3、音乐 ACE）。租赁卡选 **语言/媒体模式**。
- 控制：API 编排器整理提示词、定生成顺序、判定结果。判定用 OpenRouter
  decider（`/decisions`）或 Groq Prompt Guard。
- 转录：`gemini-transcribe-1`（仅音频）或 Groq Whisper 负责。

## 7. 本地基准测试、吃资源的作业 — 判定交给 API

本地模型吃掉大部分电脑资源时（基准测试、长文生成），让本地自己判定
结果会发糊。**生成用本地，判定用 API** 分开。

- 把本地生成结果交给 `pool/verifier` 交叉验证。
- 基准数值（速度、上下文）直接读本地日志，优劣判断交给 API。
- 判定专用模型：Gemini decision-1/2、OpenRouter decider、Groq Prompt
  Guard — 在仪表盘工作者 **判定** 栏里。

## 基本规则

- 只在免费上限内：超过 RPM、TPM、RPD 就是 429。网关会控制间隔，
  但不要并行猛打。
- 私密数据留在本地：免费 API 可能记录提示词（见 `MODEL_SPECS`）。
  私有数据走本地/租赁 GPU。
- 租赁每次都是空的：连接 → 安装模型 → 使用。三重同时队列只保留
  第一个成功。
- 密钥只放 `~/.config/opencode/<name>.key`。不要提交。
