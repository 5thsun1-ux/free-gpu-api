# Button Launcher — `tools/api_buttons.py`

**English** | [한국어](LAUNCHER.ko.md)

A Tkinter GUI (no terminal) that connects one free-API source at a time,
in priority order. Each source is a name row with action buttons; clicking
the name expands a detail panel below it.

| # | Source | Panel |
|---|---|---|
| 1 | Gemini (free) | Key-issuing link, API address / model / API key, **Save**, **Connection test**, **Model list**, **Model connection check**, verified-model buttons |
| 2 | EXAONE (free) | Docs link, API address / model (`k-exaone_v2.5`) / API key, **Save**, **Connection test** |
| 3 | Kaggle (free GPU) | Quota, kernel status, **Apply connection**, kernel-URL → kernel extraction, **Engine·model upload**, API address / key output (show / hide / copy) |
| 4 | Colab (free GPU) | Session status + remaining time, **Apply connection**, **Engine·model upload**, API address / key output |
| 5 | DeepSeek | **Chat connection** (browser), model selection, API key save / test / output, web-access check, blocking notice |
| 6 | Local AI | Engine selection (local providers in the OpenCode config) → model button grid; one active at a time, previous engine stopped by port PID |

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
- `tools/launch_all.py` (+ `tools/launch-all.ps1`) — run all six in priority
  order from one click: Gemini → EXAONE → Kaggle → Colab → DeepSeek → Local.
  Options: `--skip-kaggle --skip-colab --skip-local --kaggle-wait 60
  --colab-wait 15 --local-provider <name> --no-browser`.
