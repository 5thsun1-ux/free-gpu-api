# Button Launcher — `tools/api_buttons.py`

**English** | [한국어](LAUNCHER.ko.md)

A Tkinter GUI (no terminal) that connects one free-API source at a time,
in priority order. Each source is a name row with action buttons; clicking
the name expands a detail panel below it.

| # | Source | Panel |
|---|---|---|
| 1 | Gemini (free) | Key-issuing link, API address / model / API key, **Save**, **Connection test**, **Model list**, **Model connection check**, verified-model buttons |
| 2 | NVIDIA NIM (free developer) | Key link, model combobox, **Connection test**, **Save** |
| 3 | Groq (free) | Key link, model combobox, **Connection test**, **Save**; plus TTS / STT / Prompt Guard test buttons |
| 4 | OpenRouter (free models) | Key link, `:free` model combobox, **Connection test**, **Save** |
| 5 | Cloudflare Workers AI (free) | Key link, account ID from dashboard URL, free-allocation models, **Connection test**, **Save** |
| 6 | EXAONE (free) | Docs link, API address / model (`k-exaone_v2.5`) / API key, **Save**, **Connection test** |
| 7 | Kaggle (free GPU) | Quota, kernel status, **Apply connection**, kernel-URL → kernel extraction, **Engine·model upload**, API address / key output (show / hide / copy) |
| 8 | Kaggle TPU v5e-8 (free TPU) | TPU quota (20h/week), Persona auth, **Apply connection**, API address / key output |
| 9 | Colab (free GPU) | Session status + remaining time, **Apply connection**, **Engine·model upload**, API address / key output |
| 10 | DeepSeek | **Chat connection** (browser), model selection, API key save / test / output, web-access check, blocking notice |
| 11 | Local AI | Engine selection (local providers in the OpenCode config) → model button grid; one active at a time, previous engine stopped by port PID |

The right-hand panel lists each provider's data conditions (prompt training /
retention) and top free-tier limits, in 5 languages (English / 한국어 /
日本語 / 简体中文 / 繁體中文 — language selector at the top).

Keys are stored as files referenced from the OpenCode config
(`~/.config/opencode/<name>.key`), never committed.

## Run

From the repository root (Windows):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip kaggle
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe tools\api_buttons.py
```

Dependencies: `tools/free_api_hub.py` and `tools/setup_gemini_provider.py`
(same folder), plus the Kaggle runner in `kernels/kaggle-strata-qwen4/` and
the Colab runner in `colab/`. The launcher resolves both layouts
(`serve-strata/` / `serve-strata-colab/` in a local work tree, or
`kernels/` / `colab/` in this repository).

## Desktop icon

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\make_api_buttons_icon.ps1
```

Creates `~/Desktop/api-buttons.lnk` pointing at `pythonw.exe` (GUI only,
no console window).

## Other launchers

- `tools/free_api_hub.py` — detailed failover GUI (sections 1–6, probe,
  auto-refresh, local one-click launcher from `local-ai` Chapter 7).
- `tools/launch_all.py` (+ `tools/launch-all.ps1`) — legacy: runs the original
  six sources in priority order from one click: Gemini → EXAONE → Kaggle →
  Colab → DeepSeek → Local. The new free APIs (NVIDIA/Groq/OpenRouter/
  Cloudflare) and Kaggle TPU are only in the button launcher.
  Options: `--skip-kaggle --skip-colab --skip-local --kaggle-wait 60
  --colab-wait 15 --local-provider <name> --no-browser`.
