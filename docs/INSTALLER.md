# Installer — `tools/installer.py`

**English** | [한국어](INSTALLER.ko.md)

A Tkinter GUI installer. Pick any of the six categories (or all), and for
Free API pick sub-items (or all). Automatable steps run automatically;
everything else becomes a ready-made task file for **OpenCode + DeepSeek**.

| # | Category | Automatable | Left for OpenCode + DeepSeek |
|---|---|---|---|
| 1 | Free API | venv + `kaggle` CLI; Gemini provider if a key file exists; Kaggle/Colab status checks | Key issuing (Gemini / EXAONE / DeepSeek), `kaggle.json`, Colab OAuth, kernel push, provider wiring |
| 2 | Local LLM | GPU detection, folder creation | Engine choice (Basalt / Strata / llama.cpp) per `local-ai/LOCAL_AI_AGENT_GUIDE.ko.md` |
| 3 | Local image | ComfyUI `git clone` | Anima 1.1 / MOSS SFT models + LoRA (`universal-guides/image-studio.md`) |
| 4 | Local video | (shares ComfyUI clone) | Wan2.1-T2V-1.3B + umt5-xxl fp8 + VAE (`universal-guides/video-studio.md`) |
| 5 | Local TTS | venv + `pip install qwen-tts` | Qwen3-TTS model download + voice test (`universal-guides/tts.md`) |
| 6 | Local music | Folder creation | ACE Music V1 Flash install (`universal-guides/ace-music.md`) |

OpenCode itself is installed automatically when `npm` is available
(`npm install -g opencode-ai`); otherwise it becomes task `00-opencode`.

## Run

```powershell
python -m venv .venv
$env:PYTHONIOENCODING = 'utf-8'
.\.venv\Scripts\python.exe tools\installer.py
```

Desktop icon:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\tools\make_installer_icon.ps1
```

## Output

- `install-tasks\NN-*.md` — one Korean prompt per non-automatable item.
- `install-tasks\run_with_deepseek.ps1` — opens OpenCode and loads the
  prompts (one at a time).

## DeepSeek web-chat API bypass

The installer shows this warning on every run when DeepSeek is selected:

> Web-chat API bypass can get the account blocked. Use a **dedicated
> account created only for API bypass** — not your main account. Even a
> dedicated account can be blocked, so prefer the official DeepSeek API
> key when available.
