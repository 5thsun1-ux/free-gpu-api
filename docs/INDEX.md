# Documentation index

**English** | [한국어](INDEX.ko.md)

Organized 2027-01-02. `RUN_*` files are the canonical how-to guides;
`GEMINI.md` is the detailed Gemini reference. Deleted duplicates:
`COLAB.*` (merged into `RUN_COLAB.*`), `EXAONE.*` (merged into
`RUN_EXAONE.*`).

## Start here

| Doc | What |
|---|---|
| [USAGE.md](USAGE.md) | How to cross-use APIs and local: orchestration, recovery, RAM unload, media control, API judgement |
| [MODEL_SPECS.md](MODEL_SPECS.md) | Per-provider model tables: input / output / context / RPM / TPM / RPD, live-verified |
| [POOL_GATEWAY.md](POOL_GATEWAY.md) | Pool Gateway + dashboard GUI: routes, quotas, measured results |
| [MULTI_AGENT_PLAN.ko.md](MULTI_AGENT_PLAN.ko.md) | Multi-agent resource plan (Korean only) |
| [LAUNCHER.md](LAUNCHER.md) | Button launcher (`tools/api_buttons.py`): 11 sections, 5 languages |

## Free API series

| Doc | What |
|---|---|
| [RUN_GEMINI.md](RUN_GEMINI.md) | Gemini: key, automated setup, probe |
| [GEMINI.md](GEMINI.md) | Gemini detailed reference: model list, recovery order, probe method |
| [RUN_NVIDIA.md](RUN_NVIDIA.md) | NVIDIA NIM: free developer, 12 chat models |
| [RUN_GROQ.md](RUN_GROQ.md) | Groq: Free Plan limits, signup_blocked fix, TTS/STT/guard |
| [RUN_OPENROUTER.md](RUN_OPENROUTER.md) | OpenRouter: `:free` models, ZDR, decisions endpoint |
| [RUN_CLOUDFLARE.md](RUN_CLOUDFLARE.md) | Cloudflare Workers AI: account ID, free allocation |
| [RUN_EXAONE.md](RUN_EXAONE.md) | EXAONE: free key, provider |

## Rental series (free rented GPU/TPU)

| Doc | What |
|---|---|
| [INSTALL_AND_USE_256K.md](INSTALL_AND_USE_256K.md) | Strata 256K on Kaggle (Qwen4) + Colab (Inkling), 5 languages |
| [SETUP_256K.md](SETUP_256K.md) | 256K runbook: memory plan, Kaggle + Colab steps |
| [KAGGLE_SPECS.md](KAGGLE_SPECS.md) | Kaggle free GPU measured machine specs |
| [KAGGLE_TPU.md](KAGGLE_TPU.md) | Kaggle TPU v5e-8: specs, Persona, kernel |
| [RUN_COLAB.md](RUN_COLAB.md) | Colab CLI setup + verified measurements |

## Local / launcher series

- Local model setup lives in `local-ai/` and `universal-guides/`
  (language / image / video / voice / music).
- `tools/launch_all.py` is legacy (original six sources only);
  the button launcher covers all 11 sections.

## Conventions

- Every `RUN_*` guide opens with data conditions (prompt training /
  retention) and the OpenCode data conditions for free models.
- Korean pairs use the `.ko.md` suffix; README translations exist in
  English, 한국어, 日本語, 简体中文, 繁體中文.
- Numbers in these docs are ping-verified on the date shown; re-probe
  before relying on a limit that changed.
