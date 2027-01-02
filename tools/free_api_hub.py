#!/usr/bin/env python3
"""Free API Hub — priority failover GUI.

Priority: 1 Gemini (free) -> 2 EXAONE (free) -> 3 Kaggle -> 4 Colab -> 5 DeepSeek.

Features
--------
* Gemini / EXAONE: default API-key entry (saved to ~/.config/opencode/*.key),
  model selection, live probe.
* Kaggle / Colab: wait & connection notifications, quota / session time,
  engine & model selection (paste a kernel / GitHub URL to pick), API output.
* DeepSeek: API output (api.deepseek.com), web chat maintenance, blocking notice.
* API output panel: endpoint, masked key, curl + OpenCode JSON snippets, copy buttons.

Run:  .\\.venv\\Scripts\\python.exe free_api_hub.py   (or free_api_hub.bat)
"""

import json
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk

BASE = Path(__file__).resolve().parent
CONFIG = Path.home() / ".config" / "opencode" / "opencode.json"
KEY_DIR = Path.home() / ".config" / "opencode"
KAGGLE_EXE = BASE / ".venv" / "Scripts" / "kaggle.exe"
COLAB_EXE = BASE / ".venv-colab" / "Scripts" / "colab.exe"

GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/openai"
EXAONE_BASE = "https://api.exaone.ai/v1"
DEEPSEEK_BASE = "https://api.deepseek.com/v1"
DEEPSEEK_WEB = "https://chat.deepseek.com/"
GROQ_BASE = "https://api.groq.com/openai/v1"
NVIDIA_BASE = "https://integrate.api.nvidia.com/v1"
OPENROUTER_BASE = "https://openrouter.ai/api/v1"
CLOUDFLARE_BASE = "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/v1"

GROQ_KEY_URL = "https://console.groq.com/keys"
NVIDIA_KEY_URL = "https://build.nvidia.com/settings/api-keys"
OPENROUTER_KEY_URL = "https://openrouter.ai/keys"
CLOUDFLARE_KEY_URL = "https://dash.cloudflare.com/"

# Verified against each provider's /v1/models on 2027-01-02.
GROQ_MODELS = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b",
               "allam-2-7b", "openai/gpt-oss-safeguard-20b"]
NVIDIA_MODELS = ["nvidia/nemotron-3.5-lightning-30b-a3b",
                 "nvidia/nemotron-3.5-super-vl-120b-a12b",
                 "nvidia/nemotron-3-ultra-550b-a55b", "qwen/qwen4-35b-a3b",
                 "thinkingmachines/inkling-2-mini", "google/gemma-3-12b-it",
                 "z-ai/glm-5.3-flash", "minimaxai/minimax-m3.1-flash",
                 "stepfun-ai/step-5-preview", "poolside/laguna-xs-2.1",
                 "thinkingmachines/inkling-2-small",
                 "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning"]
OPENROUTER_MODELS = ["openrouter/free", "google/gemma-4-31b-it:free",
                     "google/gemma-4-26b-a4b-it:free",
                     "nvidia/nemotron-3.5-lightning:free",
                     "nvidia/nemotron-3-ultra-550b-a55b:free", "z-ai/glm-5.3:free",
                     "recursive/flint-v1.1:free", "prime-intellect/intellect-4:free",
                     "~recursive/flint-latest:free", "liquid/lfm-3-1.7b:free",
                     "nvidia/nemotron-3.5-super-vl:free", "~z-ai/glm-latest:free",
                     "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
                     "particle-ai/particle-1:free"]
CLOUDFLARE_MODELS = ["@cf/openai/gpt-oss-120b", "@cf/meta/llama-3.3-70b-instruct-fp8-fast"]


def cloudflare_account_id():
    """Account ID from the registered cloudflare provider baseURL, if any."""
    try:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
        base = ((cfg.get("providers") or {}).get("cloudflare") or {}).get("settings", {}).get("baseURL", "")
        m = re.search(r"/accounts/([0-9a-f]{32})/ai/v1", base)
        return m.group(1) if m else ""
    except Exception:
        return ""

GEMINI_MODELS = [  # recovery order (confirmed answering 2026-12-31 probe; 3.7-flash/4-helium/flash-latest added 2027-01-02)
    ("gemini-flash-lite-latest", "gemini-flash-lite-latest"),
    ("gemini-3-flash-preview", "gemini-3-flash-preview"),
    ("gemini-3.1-flash-lite", "gemini-3.1-flash-lite"),
    ("gemini-3.1-flash-lite-preview", "gemini-3.1-flash-lite-preview"),
    ("gemini-2.5-flash", "gemini-2.5-flash"),
    ("gemini-3.5-flash-lite", "gemini-3.5-flash-lite"),
    ("gemini-3.5-flash", "gemini-3.5-flash"),
    ("gemma-4-31b-it", "gemma-4-31b-it"),
    ("gemini-3.7-flash", "gemini-3.7-flash"),
    ("gemini-4-helium", "gemini-4-helium"),
    ("gemini-flash-latest", "gemini-flash-latest"),
]
# Free-tier spec (RPM, TPM input tokens/min, RPD) per model — stay inside these.
GEMINI_LIMITS = {
    "gemini-flash-lite-latest": (15, 250000, 500),
    "gemini-3-flash-preview": (5, 250000, 20),
    "gemini-3.1-flash-lite": (15, 250000, 500),
    "gemini-3.1-flash-lite-preview": (15, 250000, 500),
    "gemini-2.5-flash": (5, 250000, 20),
    "gemini-3.5-flash-lite": (15, 250000, 500),
    "gemini-3.5-flash": (5, 250000, 20),
    "gemma-4-31b-it": (30, 16000, 14400),
    # Flash-tier pattern (5 RPM / 250k TPM / 20 RPD); probe-verified 200 on 2027-01-02.
    "gemini-3.7-flash": (5, 250000, 20),
    "gemini-4-helium": (5, 250000, 20),
    "gemini-flash-latest": (5, 250000, 20),
}
EXAONE_MODEL = ("k-exaone-2.5", "k-exaone_v2.5")
DEEPSEEK_MODELS = [("deepseek-chat", "deepseek-chat"), ("deepseek-reasoner", "deepseek-reasoner")]

KAGGLE_KERNELS = [
    ("your-kaggle-username/kaggle-strata-qwen4", "Qwen4-35B-A3B", "qwen4-35b-a3b", "GSQ-RCO-IQ2_S"),
    ("your-kaggle-username/kaggle-strata-inkling", "Inkling-2-Mini", "inkling-2-mini", "SQ-10"),
    ("your-kaggle-username/kaggle-strata-qwen38", "Qwen3.8-Flash-Next", "qwen", "Q2_0"),
    ("your-kaggle-username/kaggle-strata-glimmer", "Muse Glimmer 1.5", "glimmer", "GSQ-RCO-IQ2_XS"),
]

STRATA_FAMILIES = {
    "qwen4-35b-a3b": ["GSQ-RCO-IQ2_S", "GSQ-RCO-IQ3_S", "GSQ-RCO-Q2_K_XL", "UD-Q4_K_XL"],
    "inkling-2-mini": ["SQ-10", "SQ-15", "SQ-20"],
    "qwen": ["Q2_0", "IQ2_XS", "IQ3_XXS", "IQ3_S"],
    "glimmer": ["GSQ-RCO-IQ2_XS", "GSQ-RCO-IQ2_S"],
}

ENGINE_URLS = {
    "niko1221/strata": "Strata",
    "simplexai-labs/polystata": "PolyStrata",
    "randoteam/4gbvramstrata": "4gbVramStrata",
    "randoteam/4gbvramstrata-linux": "4gbVramStrata-Linux",
    "jesdga95/basalt": "Basalt",
    "kurryndev13/basalt-ada": "Basalt-Ada",
    "fahadalalawi/basalt-rtx40": "basalt-RTX40",
    "artiik373/amperite": "amperite",
    "nixcat-dev/adamant": "adamant",
}

DEEPSEEK_NOTICE = """딥시크 웹 채팅 차단 안내 (DeepSeek blocking notice)

- 딥시크 웹 채팅(chat.deepseek.com)은 국가·네트워크·DNS 정책에 따라 접속이 차단되는 경우가 있다.
  접속 실패는 키/설정 문제가 아니라 네트워크 차단일 수 있다.
- 웹이 안 되면: 1) VPN/프록시로 우회, 2) 아래 '딥시크 API' 키로 API 경로 사용,
  3) 그 외에는 위 우선순위(제미나이 → 엑사원 → Kaggle → Colab) 중 살아있는 제공자로 전환하라.
- 웹 채팅은 유지 기능(열기/접속 확인)만 제공하며, API 키와 무관하다.
- 딥시크 API(api.deepseek.com)는 유료 키가 필요하다. 무료 등급은 웹 채팅뿐이다."""


# ---------------------------------------------------------------- helpers

def read_key(name):
    p = KEY_DIR / f"{name}.key"
    if not p.exists():
        return ""
    return p.read_text(encoding="utf-8", errors="replace").strip()


def write_key(name, value):
    KEY_DIR.mkdir(parents=True, exist_ok=True)
    (KEY_DIR / f"{name}.key").write_text(value.strip(), encoding="ascii")
    return KEY_DIR / f"{name}.key"


def load_providers():
    try:
        cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    except Exception:
        return {}, None
    out = {}
    for name, p in (cfg.get("providers") or {}).items():
        s = p.get("settings") or {}
        models = {}
        for alias, m in (p.get("models") or {}).items():
            models[alias] = m.get("modelID") or alias
        out[name] = {
            "name": p.get("name") or name,
            "baseURL": s.get("baseURL") or "",
            "apiKey": s.get("apiKey") or "",
            "models": models,
        }
    return out, cfg.get("model")


def resolve_key(raw):
    """{file:~/.config/opencode/x.key} -> file contents; else the raw value."""
    if isinstance(raw, str) and raw.startswith("{file:") and raw.endswith("}"):
        path = raw[6:-1].replace("~", str(Path.home()))
        try:
            return Path(path).read_text(encoding="utf-8", errors="replace").strip()
        except Exception:
            return ""
    return raw or ""


def http_json(method, url, key, body=None, timeout=20):
    headers = {}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read() or b"{}")
        except Exception:
            return e.code, {}
    except Exception as e:  # noqa: BLE001
        return 0, {"error": f"{type(e).__name__}: {e}"}


def probe_chat(base_url, key, model_id, timeout=20):
    body = {
        "model": model_id,
        "messages": [{"role": "user", "content": "ok"}],
        "max_tokens": 16,
        "temperature": 0,
        "stream": False,
    }
    url = base_url.rstrip("/") + "/chat/completions"
    for attempt in range(2):
        status, data = http_json("POST", url, key, body, timeout=timeout)
        choices = data.get("choices") or []
        msg = (choices[0].get("message") or {}) if choices else {}
        # Thinking models (NVIDIA NIM, DeepSeek, ...) may put the answer in
        # reasoning_content with an empty content field — that still proves
        # the key + model work.
        ok = bool(status == 200 and choices and (msg.get("content") or msg.get("reasoning_content")))
        if ok:
            return True, f"HTTP {status}"
        if status == 0:
            return False, str(data.get("error", "network error"))
        if status == 429 and attempt == 0:
            # Wait the API's "Please retry in <s>s" before one retry.
            m = re.search(r"retry in\s*([\d.]+)\s*s", json.dumps(data))
            time.sleep(min(35.0, (float(m.group(1)) + 1.0) if m else 5.0))
            continue
        return False, f"HTTP {status}: {json.dumps(data)[:160]}"
    return False, "HTTP 429"


GROQ_GUARD_MODELS = ["meta-llama/llama-prompt-guard-2-22m", "meta-llama/llama-prompt-guard-2-86m"]
GROQ_TTS_MODELS = [("canopylabs/orpheus-v1-english", "autumn"), ("canopylabs/orpheus-arabic-saudi", "adham")]
GROQ_STT_MODELS = ["whisper-large-v3", "whisper-large-v3-turbo"]


def probe_tts(base_url, key, model, voice="autumn", timeout=60):
    """Groq TTS (/audio/speech). 400 'requires terms acceptance' until the org
    admin accepts the model terms in the console playground."""
    body = {"model": model, "input": "Hello, this is a free tier test.",
            "voice": voice, "response_format": "wav"}
    req = urllib.request.Request(base_url.rstrip("/") + "/audio/speech",
                                 data=json.dumps(body).encode(),
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                                 method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read()
            return r.status == 200 and r.headers.get_content_type().startswith("audio"), \
                   f"HTTP {r.status} ({len(data)} bytes)"
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:160]}"
    except Exception as e:  # noqa: BLE001
        return False, f"{type(e).__name__}: {e}"


def _sine_wav(seconds=1.0, rate=44100):
    import math, struct
    frames = b"".join(struct.pack("<h", int(8000 * math.sin(2 * math.pi * 440 * i / rate)))
                      for i in range(int(rate * seconds)))
    return (b"RIFF" + struct.pack("<I", 36 + len(frames)) + b"WAVEfmt " +
            struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16) +
            b"data" + struct.pack("<I", len(frames)) + frames)


def probe_transcribe(base_url, key, model="whisper-large-v3-turbo", timeout=60):
    """Groq STT (/audio/transcriptions) with a generated 1s sine-wave WAV."""
    boundary = "----groqhubprobe"
    parts = [
        b"--" + boundary.encode() + b"\r\n" +
        f'Content-Disposition: form-data; name="model"\r\n\r\n'.encode() + model.encode() + b"\r\n",
        b"--" + boundary.encode() + b"\r\n" +
        b'Content-Disposition: form-data; name="file"; filename="test.wav"\r\nContent-Type: audio/wav\r\n\r\n' +
        _sine_wav(),
        b"\r\n--" + boundary.encode() + b"--\r\n",
    ]
    req = urllib.request.Request(base_url.rstrip("/") + "/audio/transcriptions",
                                 data=b"".join(parts),
                                 headers={"Authorization": f"Bearer {key}",
                                          "Content-Type": f"multipart/form-data; boundary={boundary}"},
                                 method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            j = json.loads(r.read())
            return r.status == 200, f"HTTP {r.status} text={j.get('text')!r}"
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:160]}"
    except Exception as e:  # noqa: BLE001
        return False, f"{type(e).__name__}: {e}"


def probe_models(base_url, key, timeout=20):
    status, data = http_json("GET", base_url.rstrip("/") + "/models", key, timeout=timeout)
    ids = [d.get("id") for d in data.get("data") or []]
    return bool(status == 200 and ids), f"HTTP {status} ({len(ids)} models)"


def run_cli(exe, args, timeout=60):
    if not Path(exe).exists():
        return f"CLI not found: {exe}"
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    try:
        r = subprocess.run([str(exe), *args], capture_output=True, text=True, timeout=timeout, env=env)
        return (r.stdout or "") + (r.stderr or "")
    except Exception as e:  # noqa: BLE001
        return f"{type(e).__name__}: {e}"


def parse_kernel_url(url):
    m = re.search(r"kaggle\.com/code/([^/?#]+)/([^/?#]+)", url or "", re.I)
    return f"{m.group(1)}/{m.group(2)}" if m else None


def parse_engine_url(url):
    m = re.search(r"github\.com/([^/]+)/([^/]+?)(?:\.git)?(?:[/?#]|$)", url or "", re.I)
    if not m:
        return None
    return ENGINE_URLS.get(f"{m.group(1)}/{m.group(2)}".lower())


def launch_command(family, model, port):
    return (
        f"strata launch --family {family} --model {model} "
        f"--gpu 0 --parallel 1 --vision off --context 256k "
        f"--access cloudflare --port {port} --new-key --yes --no-tui"
    )


def local_launch_command(family, model, port):
    """Strata-family local start (no cloudflare tunnel; loopback only)."""
    return (
        f"strata launch --family {family} --model {model} "
        f"--gpu 0 --parallel 1 --vision off --context 256k "
        f"--port {port} --yes --no-tui"
    )


def llama_launch_command(model_path, port, ctx=262144):
    return (
        f'llama-server -m "{model_path}" --port {port} -ngl 99 '
        f"--ctx-size {ctx} --host 127.0.0.1"
    )


def launcher_ps1(engine, port, start_cmd, dashboard_url, wait_seconds=300):
    """One-click launcher script (local-ai guide, Chapter 7).

    (a) terminate competing servers on <port> by PID and confirm freed,
    (b) start the engine with a timestamped log,
    (c) wait until 'weights loaded' (or a ready phrase) appears in the log,
    (d) open the dashboard URL in the browser.
    """
    esc = start_cmd.replace("'", "''")
    return f"""# launch-{engine}.ps1 — generated by Free API Hub (local-ai guide, Chapter 7)
$ErrorActionPreference = 'Continue'
$Port = {port}
$Engine = '{engine}'
$LogDir = Join-Path $PSScriptRoot '..\\logs'
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$Log = Join-Path $LogDir "$Engine-$(Get-Date -Format 'yyyyMMdd-HHmmss').log"

# (a) Terminate competing servers on <PORT> by PID and confirm the port is freed
$conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
foreach ($c in $conns) {{
    try {{
        Stop-Process -Id $c.OwningProcess -Force -ErrorAction Stop
        Write-Host "Stopped PID $($c.OwningProcess) on port $Port"
    }} catch {{
        Write-Host "Could not stop PID $($c.OwningProcess): $_"
    }}
}}
Start-Sleep -Seconds 1
if (Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) {{
    Write-Host "Port $Port is still in use. Aborting." -ForegroundColor Red
    exit 1
}}

# (b) Start the engine (log to a timestamped file)
$cmd = '{esc}'
Write-Host "Starting: $cmd"
Start-Process -FilePath 'powershell.exe' -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', $cmd -RedirectStandardOutput $Log -RedirectStandardError "$Log.err" -WindowStyle Hidden

# (c) Wait until 'weights loaded' (or a ready phrase) appears in the log
$deadline = (Get-Date).AddSeconds({wait_seconds})
$up = $false
while ((Get-Date) -lt $deadline) {{
    Start-Sleep -Seconds 2
    if (Test-Path $Log) {{
        $tail = Get-Content $Log -Tail 60 -ErrorAction SilentlyContinue
        if ($tail -match 'weights loaded|loaded and answering|Strata is serving|server is listening|listening on') {{
            $up = $true
            break
        }}
    }}
    try {{
        $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$Port/v1/models" -TimeoutSec 3 -ErrorAction Stop
        if ($resp) {{ $up = $true; break }}
    }} catch {{ }}
}}
if ($up) {{ Write-Host "Engine is up. Log: $Log" }} else {{ Write-Host "Timed out waiting for engine. Log: $Log" -ForegroundColor Yellow }}

# (d) Open the dashboard URL in the browser
Start-Process '{dashboard_url}'
"""


def shortcut_ps1(engine, ps1_path, workdir):
    """Helper that creates a Desktop .lnk pointing at a launcher .ps1."""
    return f"""$WshShell = New-Object -ComObject WScript.Shell
$Shortcut = $WshShell.CreateShortcut("$env:USERPROFILE\\Desktop\\launch-{engine}.lnk")
$Shortcut.TargetPath = 'powershell.exe'
$Shortcut.Arguments = '-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{ps1_path}"'
$Shortcut.WorkingDirectory = '{workdir}'
$Shortcut.Description = 'Launch {engine} (Free API Hub)'
$Shortcut.Save()
Write-Host "Created $env:USERPROFILE\\Desktop\\launch-{engine}.lnk"
"""


# ---------------------------------------------------------------- GUI

class Hub(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Free API Hub — 1 Gemini · 2 EXAONE · 3 Kaggle · 4 Colab · 5 DeepSeek")
        self.geometry("980x880")
        self.minsize(860, 720)
        self.active = None
        self.colab_first_seen = None
        self.auto_refresh = tk.BooleanVar(value=False)
        self._build_header()
        self._build_scroll()
        self._build_gemini()
        self._build_exaone()
        self._build_kaggle()
        self._build_colab()
        self._build_deepseek()
        self._build_local_launcher()
        self._build_api_output()
        self._build_log()
        self._tick_auto_refresh()

    # -- layout helpers -------------------------------------------------
    def _build_scroll(self):
        outer = ttk.Frame(self, padding=8)
        outer.pack(fill=tk.BOTH, expand=True)
        self.canvas = tk.Canvas(outer, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        self.body = ttk.Frame(self.canvas, padding=4)
        self.body.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0, 0), window=self.body, anchor="nw")
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

    def section(self, title, note=""):
        frame = ttk.LabelFrame(self.body, text=title, padding=8)
        frame.pack(fill=tk.X, pady=(6, 6))
        if note:
            ttk.Label(frame, text=note, wraplength=920, foreground="#555").pack(anchor="w", pady=(0, 6))
        return frame

    def row(self, parent, widgets):
        f = ttk.Frame(parent)
        f.pack(fill=tk.X, pady=3)
        for w in widgets:
            w.pack(side=tk.LEFT, padx=(0, 6))
        return f

    def log(self, msg):
        def _do():
            self.logbox.insert(tk.END, f"[{time.strftime('%H:%M:%S')}] {msg}\n")
            self.logbox.see(tk.END)
        self.after(0, _do)

    def thread(self, fn, *args):
        threading.Thread(target=fn, args=args, daemon=True).start()

    def set_status(self, widget, ok, text):
        color = "#1a7f37" if ok is True else ("#b45309" if ok is None else "#c0392b")
        widget.config(text=f"● {text}", foreground=color)

    def copy(self, text, what="복사됨"):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.log(f"{what}: {text[:80]}...")

    def _build_header(self):
        f = ttk.Frame(self, padding=(8, 8, 8, 0))
        f.pack(fill=tk.X)
        ttk.Label(f, text="우선순위: 1 Gemini → 2 EXAONE → 3 Kaggle → 4 Colab → 5 DeepSeek",
                  font=("", 12, "bold")).pack(side=tk.LEFT)
        self.active_label = ttk.Label(f, text="ACTIVE: —", font=("", 11, "bold"), foreground="#1a7f37")
        self.active_label.pack(side=tk.RIGHT)
        f2 = ttk.Frame(self, padding=(8, 4, 8, 0))
        f2.pack(fill=tk.X)
        ttk.Button(f2, text="전체 점검 (Failover)", command=self.failover).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Button(f2, text="1~6 전체 실행 (launch_all.py)", command=self.launch_all).pack(side=tk.LEFT, padx=(0, 6))
        ttk.Checkbutton(f2, text="자동 새로고침 (60초, Kaggle/Colab)", variable=self.auto_refresh).pack(side=tk.LEFT)

    def launch_all(self):
        script = BASE / "launch_all.py"
        if not script.exists():
            self.log(f"launch_all.py 없음: {script}")
            return
        subprocess.Popen([str(BASE / ".venv" / "Scripts" / "python.exe"), str(script)],
                         cwd=str(BASE), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.log("launch_all.py 실행됨 (1 Gemini → 2 EXAONE → 3 Kaggle → 4 Colab → 5 DeepSeek → 6 Local)")

    # -- 1. Gemini ------------------------------------------------------
    def _build_gemini(self):
        f = self.section("1 · Gemini (무료)",
                         "기본 키 입력 + 모델 선택. 끊기면 다음 모델로 전환 (flash-lite-latest → 2.5-flash → "
                         "3.1-flash-lite → 3.1-flash-lite-preview → 3.5-flash-lite).")
        self.g_status = ttk.Label(f, text="● 미검사", foreground="#b45309")
        self.g_status.pack(anchor="w")
        self.g_model = ttk.Combobox(f, values=[a for a, _ in GEMINI_MODELS], width=30, state="readonly")
        self.g_model.set("flash-lite")
        self.g_key = ttk.Entry(f, show="*", width=52)
        self.row(f, [
            ttk.Label(f, text="모델:"), self.g_model,
            ttk.Label(f, text="API 키:"), self.g_key,
            ttk.Button(f, text="키 저장", command=lambda: self.save_key("gemini", self.g_key, "Gemini")),
            ttk.Button(f, text="키 불러오기", command=lambda: self.load_key("gemini", self.g_key, "Gemini")),
            ttk.Button(f, text="모델 테스트", command=lambda: self.thread(self.test_gemini)),
        ])
        ttk.Label(f, text=f"엔드포인트: {GEMINI_BASE}", foreground="#555").pack(anchor="w")

    def test_gemini(self):
        alias = self.g_model.get()
        model_id = dict(GEMINI_MODELS).get(alias, alias)
        key = self.g_key.get().strip() or read_key("gemini")
        if not key:
            self.set_status(self.g_status, False, "키 없음 — 키를 입력/저장하세요")
            self.log("Gemini: 키가 없습니다.")
            return
        self.set_status(self.g_status, None, f"테스트 중: {model_id}")
        ok, info = probe_chat(GEMINI_BASE, key, model_id)
        self.set_status(self.g_status, ok, f"{model_id} — {info}")
        self.log(f"Gemini probe {model_id}: {'OK' if ok else 'FAIL'} ({info})")

    # -- 2. EXAONE ------------------------------------------------------
    def _build_exaone(self):
        f = self.section("2 · EXAONE (무료)", "기본 키 입력. 제공 모델은 딱 하나(k-exaone_v2.5)입니다.")
        self.e_status = ttk.Label(f, text="● 미검사", foreground="#b45309")
        self.e_status.pack(anchor="w")
        self.e_key = ttk.Entry(f, show="*", width=52)
        self.row(f, [
            ttk.Label(f, text="모델:"), ttk.Label(f, text=f"{EXAONE_MODEL[1]} (고정)"),
            ttk.Label(f, text="API 키:"), self.e_key,
            ttk.Button(f, text="키 저장", command=lambda: self.save_key("exaone", self.e_key, "EXAONE")),
            ttk.Button(f, text="키 불러오기", command=lambda: self.load_key("exaone", self.e_key, "EXAONE")),
            ttk.Button(f, text="모델 테스트", command=lambda: self.thread(self.test_exaone)),
        ])
        ttk.Label(f, text=f"엔드포인트: {EXAONE_BASE}", foreground="#555").pack(anchor="w")

    def test_exaone(self):
        key = self.e_key.get().strip() or read_key("exaone")
        if not key:
            self.set_status(self.e_status, False, "키 없음 — 키를 입력/저장하세요")
            self.log("EXAONE: 키가 없습니다.")
            return
        self.set_status(self.e_status, None, f"테스트 중: {EXAONE_MODEL[1]}")
        ok, info = probe_chat(EXAONE_BASE, key, EXAONE_MODEL[1])
        self.set_status(self.e_status, ok, f"{EXAONE_MODEL[1]} — {info}")
        self.log(f"EXAONE probe {EXAONE_MODEL[1]}: {'OK' if ok else 'FAIL'} ({info})")

    # -- 3. Kaggle ------------------------------------------------------
    def _build_kaggle(self):
        f = self.section("3 · Kaggle (무료 GPU)", "대기/접속 알림, 쿼터 잔여, 엔진·모델 표시, 커널 URL로 선택, API 출력.")
        self.k_status = ttk.Label(f, text="● 미검사", foreground="#b45309")
        self.k_status.pack(anchor="w")
        self.k_quota = ttk.Label(f, text="쿼터: —", foreground="#555")
        self.k_quota.pack(anchor="w")
        self.k_kernel = ttk.Combobox(f, values=[k[0] for k in KAGGLE_KERNELS], width=34, state="readonly")
        self.k_kernel.set(KAGGLE_KERNELS[0][0])
        self.k_url = ttk.Entry(f, width=52)
        self.row(f, [
            ttk.Label(f, text="커널:"), self.k_kernel,
            ttk.Button(f, text="상태 새로고침", command=lambda: self.thread(self.refresh_kaggle)),
            ttk.Button(f, text="쿼터 새로고침", command=lambda: self.thread(self.refresh_kaggle_quota)),
        ])
        self.row(f, [
            ttk.Label(f, text="커널 URL:"), self.k_url,
            ttk.Button(f, text="URL에서 커널 추출", command=self.kaggle_from_url),
        ])
        self.k_family = ttk.Combobox(f, values=list(STRATA_FAMILIES), width=20, state="readonly")
        self.k_family.set("qwen4-35b-a3b")
        self.k_model = ttk.Combobox(f, values=STRATA_FAMILIES["qwen4-35b-a3b"], width=20, state="readonly")
        self.k_model.set("GSQ-RCO-IQ2_S")
        self.k_family.bind("<<ComboboxSelected>>", lambda e: self._sync_model(self.k_family, self.k_model, self.k_cmd))
        self.row(f, [
            ttk.Label(f, text="엔진(family):"), self.k_family,
            ttk.Label(f, text="모델:"), self.k_model,
            ttk.Button(f, text="명령 복사", command=lambda: self.copy(self.k_cmd.get("1.0", "end").strip(), "Kaggle 실행 명령")),
        ])
        self.k_cmd = tk.Text(f, height=2, font=("Consolas", 9), wrap="word")
        self.k_cmd.insert("1.0", launch_command("qwen4-35b-a3b", "GSQ-RCO-IQ2_S", 8080))
        self.k_cmd.pack(fill=tk.X, pady=3)
        self.k_api = ttk.Label(f, text="API: —", foreground="#555")
        self.k_api.pack(anchor="w")
        self.row(f, [ttk.Button(f, text="API 테스트 (/v1/models)", command=lambda: self.thread(self.test_kaggle_api))])

    def _sync_model(self, fam_cb, mdl_cb, cmd_text):
        fam = fam_cb.get()
        models = STRATA_FAMILIES.get(fam, [])
        mdl_cb["values"] = models
        if models:
            mdl_cb.set(models[0])
        port = 8080 if cmd_text is self.k_cmd else 8081
        cmd_text.delete("1.0", "end")
        cmd_text.insert("1.0", launch_command(fam, mdl_cb.get(), port))

    def kaggle_from_url(self):
        slug = parse_kernel_url(self.k_url.get().strip())
        if not slug:
            self.log(f"Kaggle URL에서 커널을 찾지 못했습니다: {self.k_url.get()}")
            return
        self.k_kernel.set(slug)
        self.log(f"Kaggle 커널 선택: {slug}")
        self.thread(self.refresh_kaggle)

    def refresh_kaggle(self):
        kernel = self.k_kernel.get().strip()
        if not kernel:
            return
        out = run_cli(KAGGLE_EXE, ["kernels", "status", kernel], timeout=60)
        first = next((ln for ln in out.splitlines() if "KernelWorkerStatus" in ln), out.strip().splitlines()[0] if out.strip() else "")
        if "QUEUED" in first:
            self.set_status(self.k_status, None, f"⏳ 대기 중 — {first} (쿼터 소모 없음)")
        elif "RUNNING" in first:
            self.set_status(self.k_status, True, f"✅ 접속됨 — {first}")
        elif "COMPLETE" in first or "ERROR" in first:
            self.set_status(self.k_status, False, f"종료됨 — {first}")
        else:
            self.set_status(self.k_status, None, first or "상태 확인 실패")
        self.log(f"Kaggle {kernel}: {first}")
        self.thread(self.test_kaggle_api, quiet=True)

    def refresh_kaggle_quota(self):
        out = run_cli(KAGGLE_EXE, ["quota"], timeout=60)
        m = re.search(r"GPU\s+([\d.]+h)\s+([\d.]+h)\s+([\d.]+h)\s+(\S+)", out)
        if m:
            text = f"쿼터: GPU 사용 {m.group(1)} / 잔여 {m.group(2)} / 전체 {m.group(3)} (초기화: {m.group(4)})"
        else:
            text = f"쿼터: {out.strip().splitlines()[-1] if out.strip() else '확인 실패'}"
        self.k_quota.config(text=text)
        self.log(text)

    def _config_endpoint(self, provider_name):
        providers, _ = load_providers()
        p = providers.get(provider_name)
        if not p or not p.get("baseURL"):
            return "", "", None
        return p["baseURL"], resolve_key(p.get("apiKey", "")), p.get("models")

    def test_kaggle_api(self, quiet=False):
        base, key, models = self._config_endpoint("kaggle-qwen4")
        if not base:
            if not quiet:
                self.k_api.config(text="API: OpenCode 설정에 kaggle-qwen4 제공자가 없습니다.")
            return
        ok, info = probe_models(base, key)
        alias = next(iter(models or {}), "?")
        model_id = (models or {}).get(alias, alias)
        self.k_api.config(text=f"API: {base} | model={model_id} | {'✅ 응답' if ok else '❌ 응답 없음'} ({info})")
        if not quiet:
            self.log(f"Kaggle API {base}: {'OK' if ok else 'FAIL'} ({info})")

    # -- 4. Colab -------------------------------------------------------
    def _build_colab(self):
        f = self.section("4 · Colab (무료 GPU)", "대기/접속 알림, 세션 시간, 엔진·모델 표시, GitHub URL로 엔진 선택, API 출력.")
        self.c_status = ttk.Label(f, text="● 미검사", foreground="#b45309")
        self.c_status.pack(anchor="w")
        self.c_time = ttk.Label(f, text="세션 시간: —", foreground="#555")
        self.c_time.pack(anchor="w")
        self.c_engine = ttk.Entry(f, width=30)
        self.c_url = ttk.Entry(f, width=52)
        self.row(f, [
            ttk.Label(f, text="세션:"), ttk.Label(f, text="strata-t4"),
            ttk.Button(f, text="세션 새로고침", command=lambda: self.thread(self.refresh_colab)),
        ])
        self.row(f, [
            ttk.Label(f, text="엔진 URL:"), self.c_url,
            ttk.Button(f, text="URL에서 엔진 추출", command=self.colab_from_url),
            ttk.Label(f, text="엔진:"), self.c_engine,
        ])
        self.c_family = ttk.Combobox(f, values=list(STRATA_FAMILIES), width=20, state="readonly")
        self.c_family.set("inkling-2-mini")
        self.c_model = ttk.Combobox(f, values=STRATA_FAMILIES["inkling-2-mini"], width=20, state="readonly")
        self.c_model.set("SQ-10")
        self.c_family.bind("<<ComboboxSelected>>", lambda e: self._sync_model(self.c_family, self.c_model, self.c_cmd))
        self.row(f, [
            ttk.Label(f, text="엔진(family):"), self.c_family,
            ttk.Label(f, text="모델:"), self.c_model,
            ttk.Button(f, text="명령 복사", command=lambda: self.copy(self.c_cmd.get("1.0", "end").strip(), "Colab 실행 명령")),
        ])
        self.c_cmd = tk.Text(f, height=2, font=("Consolas", 9), wrap="word")
        self.c_cmd.insert("1.0", launch_command("inkling-2-mini", "SQ-10", 8081))
        self.c_cmd.pack(fill=tk.X, pady=3)
        self.c_api = ttk.Label(f, text="API: —", foreground="#555")
        self.c_api.pack(anchor="w")
        self.row(f, [ttk.Button(f, text="API 테스트 (/v1/models)", command=lambda: self.thread(self.test_colab_api))])

    def colab_from_url(self):
        engine = parse_engine_url(self.c_url.get().strip())
        if not engine:
            self.log(f"GitHub URL에서 엔진을 찾지 못했습니다: {self.c_url.get()}")
            return
        self.c_engine.delete(0, "end")
        self.c_engine.insert(0, engine)
        self.log(f"Colab 엔진 선택: {engine} ({self.c_url.get()})")

    def refresh_colab(self):
        out = run_cli(COLAB_EXE, ["sessions"], timeout=60)
        if "strata-t4" in out:
            now = time.time()
            if self.colab_first_seen is None:
                self.colab_first_seen = now
            elapsed = now - self.colab_first_seen
            remaining = max(0, 12 * 3600 - elapsed)
            self.set_status(self.c_status, True, "✅ 접속됨 — Colab 세션 strata-t4")
            self.c_time.config(text=f"세션 시간: 경과 {elapsed/3600:.2f}h / 남은 시간(로컬 추정, 최대 12h): {remaining/3600:.2f}h")
            self.log(f"Colab: 세션 strata-t4 접속됨 (경과 {elapsed/3600:.2f}h)")
        else:
            self.colab_first_seen = None
            self.set_status(self.c_status, None, "⏳ 대기 중 — 활성 세션 없음")
            self.c_time.config(text="세션 시간: — (colab new -s strata-t4 --gpu T4 로 시작)")
            self.log("Colab: 활성 세션 없음 (대기 중)")
        self.thread(self.test_colab_api, quiet=True)

    def test_colab_api(self, quiet=False):
        base, key, models = self._config_endpoint("colab-inkling")
        if not base:
            if not quiet:
                self.c_api.config(text="API: OpenCode 설정에 colab-inkling 제공자가 없습니다.")
            return
        ok, info = probe_models(base, key)
        alias = next(iter(models or {}), "?")
        model_id = (models or {}).get(alias, alias)
        self.c_api.config(text=f"API: {base} | model={model_id} | {'✅ 응답' if ok else '❌ 응답 없음'} ({info})")
        if not quiet:
            self.log(f"Colab API {base}: {'OK' if ok else 'FAIL'} ({info})")

    # -- 5. DeepSeek ----------------------------------------------------
    def _build_deepseek(self):
        f = self.section("5 · DeepSeek (웹 채팅 / API)", "API 출력 + 웹 채팅 유지 + 차단 안내. 웹은 무료, API는 유료 키 필요.")
        self.d_status = ttk.Label(f, text="● 미검사", foreground="#b45309")
        self.d_status.pack(anchor="w")
        self.d_model = ttk.Combobox(f, values=[a for a, _ in DEEPSEEK_MODELS], width=20, state="readonly")
        self.d_model.set("deepseek-chat")
        self.d_key = ttk.Entry(f, show="*", width=52)
        self.row(f, [
            ttk.Label(f, text="API 모델:"), self.d_model,
            ttk.Label(f, text="API 키:"), self.d_key,
            ttk.Button(f, text="키 저장", command=lambda: self.save_key("deepseek", self.d_key, "DeepSeek")),
            ttk.Button(f, text="키 불러오기", command=lambda: self.load_key("deepseek", self.d_key, "DeepSeek")),
            ttk.Button(f, text="API 테스트", command=lambda: self.thread(self.test_deepseek_api)),
        ])
        self.row(f, [
            ttk.Label(f, text=f"API: {DEEPSEEK_BASE}"),
            ttk.Button(f, text="웹 채팅 열기", command=lambda: webbrowser.open(DEEPSEEK_WEB)),
            ttk.Button(f, text="웹 접속 확인", command=lambda: self.thread(self.test_deepseek_web)),
        ])
        note = tk.Text(f, height=6, wrap="word", font=("", 9))
        note.insert("1.0", DEEPSEEK_NOTICE)
        note.configure(state="disabled")
        note.pack(fill=tk.X, pady=4)

    def test_deepseek_api(self):
        model_id = dict(DEEPSEEK_MODELS).get(self.d_model.get(), self.d_model.get())
        key = self.d_key.get().strip() or read_key("deepseek")
        if not key:
            self.set_status(self.d_status, False, "API 키 없음 — 키를 입력/저장하세요")
            self.log("DeepSeek API: 키가 없습니다.")
            return
        self.set_status(self.d_status, None, f"API 테스트 중: {model_id}")
        ok, info = probe_chat(DEEPSEEK_BASE, key, model_id)
        self.set_status(self.d_status, ok, f"API {model_id} — {info}")
        self.log(f"DeepSeek API {model_id}: {'OK' if ok else 'FAIL'} ({info})")

    def test_deepseek_web(self):
        try:
            req = urllib.request.Request(DEEPSEEK_WEB, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                ok, info = r.status in (200, 301, 302, 303, 307), f"HTTP {r.status}"
        except Exception as e:  # noqa: BLE001
            ok, info = False, f"{type(e).__name__}: {e} (차단/네트워크 의심 — 안내문 참고)"
        self.set_status(self.d_status, ok, f"웹 채팅 {DEEPSEEK_WEB} — {info}")
        self.log(f"DeepSeek web: {'OK' if ok else 'FAIL'} ({info})")

    # -- 6. Local AI one-click launcher (local-ai guide, Chapter 7) -----
    def _local_providers(self):
        providers, _ = load_providers()
        return [(n, p) for n, p in providers.items()
                if (p.get("baseURL") or "").startswith(("http://127.0.0.1", "http://localhost"))]

    def _build_local_launcher(self):
        f = self.section("6 · 로컬 AI 원클릭 런처 (local-ai 지시서 제7장)",
                         "포트 점유 PID 종료 → 엔진 시작(타임스탬프 로그) → 'weights loaded' 대기 → "
                         "대시보드 URL 열기. Strata 계열은 strata launch 자체가 원클릭 런처라 아이콘은 바로가기, "
                         "검증은 /v1/models·chat 요청으로 한다.")
        self.l_status = ttk.Label(f, text="● 미검사", foreground="#b45309")
        self.l_status.pack(anchor="w")
        locals_ = self._local_providers()
        names = [n for n, _ in locals_] + ["Strata (커스텀)", "llama.cpp (커스텀)"]
        self.l_provider = ttk.Combobox(f, values=names, width=28, state="readonly")
        self.l_provider.set(names[0] if names else "Strata (커스텀)")
        self.l_port = ttk.Entry(f, width=8)
        self.l_port.insert(0, "8080")
        self.l_family = ttk.Combobox(f, values=list(STRATA_FAMILIES), width=20, state="readonly")
        self.l_family.set("qwen4-35b-a3b")
        self.l_model = ttk.Combobox(f, values=STRATA_FAMILIES["qwen4-35b-a3b"], width=20, state="readonly")
        self.l_model.set("GSQ-RCO-IQ2_S")
        self.l_family.bind("<<ComboboxSelected>>", lambda e: self._local_sync_cmd())
        self.l_model.bind("<<ComboboxSelected>>", lambda e: self._local_sync_cmd())
        self.l_provider.bind("<<ComboboxSelected>>", lambda e: self._local_provider_changed())
        self.row(f, [
            ttk.Label(f, text="로컬 제공자:"), self.l_provider,
            ttk.Label(f, text="포트:"), self.l_port,
            ttk.Label(f, text="엔진(family):"), self.l_family,
            ttk.Label(f, text="모델:"), self.l_model,
            ttk.Button(f, text="상태 확인", command=lambda: self.thread(self.test_local_api)),
        ])
        self.l_cmd = tk.Text(f, height=3, font=("Consolas", 9), wrap="word")
        self.l_cmd.insert("1.0", local_launch_command("qwen4-35b-a3b", "GSQ-RCO-IQ2_S", 8080))
        self.l_cmd.pack(fill=tk.X, pady=3)
        self.row(f, [
            ttk.Button(f, text="런처 생성 (.ps1)", command=self.generate_launcher),
            ttk.Button(f, text="바탕화면 아이콘 (.lnk)", command=lambda: self.thread(self.make_desktop_icon)),
            ttk.Button(f, text="런처 실행", command=lambda: self.thread(self.run_launcher)),
        ])
        self.l_info = ttk.Label(f, text="런처 위치: free-gpu-tool\\launchers\\launch-<engine>.ps1  (로그: ..\\logs\\<engine>-<날짜>.log)", foreground="#555")
        self.l_info.pack(anchor="w")
        self._local_provider_changed()

    def _local_provider_changed(self):
        name = self.l_provider.get()
        providers, _ = load_providers()
        p = providers.get(name)
        if p and p.get("baseURL"):
            try:
                port = urllib.parse.urlparse(p["baseURL"]).port or 8080
                self.l_port.delete(0, "end")
                self.l_port.insert(0, str(port))
            except Exception:
                pass
            first_model = next(iter(p.get("models") or {}), "")
            if first_model and first_model in STRATA_FAMILIES:
                self.l_family.set(first_model)
                self.l_model.set(STRATA_FAMILIES[first_model][0])
        self._local_sync_cmd()

    def _local_sync_cmd(self):
        try:
            port = int(self.l_port.get() or 8080)
        except ValueError:
            port = 8080
        cmd = local_launch_command(self.l_family.get(), self.l_model.get(), port)
        self.l_cmd.delete("1.0", "end")
        self.l_cmd.insert("1.0", cmd)

    def _launcher_paths(self):
        engine = self.l_provider.get().replace(" ", "-").replace("(", "").replace(")", "")
        d = BASE / "launchers"
        return d, d / f"launch-{engine}.ps1"

    def generate_launcher(self):
        d, ps1 = self._launcher_paths()
        d.mkdir(parents=True, exist_ok=True)
        engine = self.l_provider.get().replace(" ", "-").replace("(", "").replace(")", "")
        try:
            port = int(self.l_port.get() or 8080)
        except ValueError:
            port = 8080
        text = launcher_ps1(engine, port, self.l_cmd.get("1.0", "end").strip(),
                            f"http://127.0.0.1:{port}/v1/models")
        ps1.write_text(text, encoding="utf-8")
        self.set_status(self.l_status, True, f"런처 생성됨: {ps1}")
        self.log(f"런처 생성: {ps1} (port {port})")
        return ps1

    def make_desktop_icon(self):
        ps1 = self.generate_launcher()
        d, _ = self._launcher_paths()
        helper = d / "_make_lnk.ps1"
        engine = self.l_provider.get().replace(" ", "-").replace("(", "").replace(")", "")
        helper.write_text(shortcut_ps1(engine, str(ps1), str(d)), encoding="utf-8")
        out = run_cli("powershell.exe", ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(helper)], timeout=60)
        lnk = Path.home() / "Desktop" / f"launch-{engine}.lnk"
        ok = lnk.exists()
        self.set_status(self.l_status, ok, f"바탕화면 아이콘: {lnk} ({'생성됨' if ok else '확인 실패'})")
        self.log(f"바탕화면 아이콘: {out.strip() or lnk}")

    def run_launcher(self):
        ps1 = self.generate_launcher()
        subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1)],
                         cwd=str(ps1.parent), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.log(f"런처 실행: {ps1} — /v1/models 폴링 중…")
        # Verify: poll /v1/models (doc: run the icon once and check server + port open)
        name = self.l_provider.get()
        base, key, _models = self._config_endpoint(name)
        if not base:
            base = f"http://127.0.0.1:{self.l_port.get() or 8080}/v1"
        for _ in range(30):
            time.sleep(4)
            ok, info = probe_models(base, key)
            if ok:
                self.set_status(self.l_status, True, f"서버 접속 확인됨: {base} ({info})")
                self.log(f"로컬 런처 검증 OK: {base}")
                return
        self.set_status(self.l_status, False, f"서버 접속 확인 실패: {base} (로그 확인)")
        self.log(f"로컬 런처 검증 실패: {base} — launchers/../logs 로그 확인")

    def test_local_api(self):
        name = self.l_provider.get()
        base, key, models = self._config_endpoint(name)
        if not base:
            base = f"http://127.0.0.1:{self.l_port.get() or 8080}/v1"
        ok, info = probe_models(base, key)
        alias = next(iter(models or {}), "?")
        self.set_status(self.l_status, ok, f"{name} {base} — {info} (model: {alias})")
        self.log(f"로컬 API {name} {base}: {'OK' if ok else 'FAIL'} ({info})")

    # -- key helpers ----------------------------------------------------
    def save_key(self, name, entry, label):
        value = entry.get().strip()
        if not value:
            self.log(f"{label}: 저장할 키가 비어 있습니다.")
            return
        path = write_key(name, value)
        self.log(f"{label} 키 저장됨: {path} ({len(value)} chars)")

    def load_key(self, name, entry, label):
        value = read_key(name)
        if not value:
            self.log(f"{label}: 저장된 키가 없습니다.")
            return
        entry.delete(0, "end")
        entry.insert(0, value)
        self.log(f"{label} 키 불러옴 ({len(value)} chars)")

    # -- API output -----------------------------------------------------
    def _build_api_output(self):
        f = self.section("API 출력", "선택한 제공자의 엔드포인트·키·curl·OpenCode JSON을 복사합니다.")
        self.o_provider = ttk.Combobox(
            f, values=["1 Gemini", "2 EXAONE", "3 Kaggle", "4 Colab", "5 DeepSeek API"],
            width=24, state="readonly")
        self.o_provider.set("1 Gemini")
        self.o_provider.bind("<<ComboboxSelected>>", lambda e: self.refresh_api_output())
        self.row(f, [ttk.Label(f, text="제공자:"), self.o_provider,
                     ttk.Button(f, text="새로고침", command=self.refresh_api_output)])
        self.o_info = ttk.Label(f, text="", foreground="#555")
        self.o_info.pack(anchor="w")
        self.o_curl = tk.Text(f, height=5, font=("Consolas", 9), wrap="word")
        self.o_curl.pack(fill=tk.X, pady=3)
        self.o_json = tk.Text(f, height=8, font=("Consolas", 9), wrap="word")
        self.o_json.pack(fill=tk.X, pady=3)
        self.row(f, [
            ttk.Button(f, text="curl 복사", command=lambda: self.copy(self.o_curl.get("1.0", "end").strip(), "curl")),
            ttk.Button(f, text="JSON 복사", command=lambda: self.copy(self.o_json.get("1.0", "end").strip(), "OpenCode JSON")),
            ttk.Button(f, text="키 보기/숨기기", command=self.toggle_key_visibility),
        ])
        self._key_shown = False
        self.refresh_api_output()

    def _api_output_data(self):
        choice = self.o_provider.get()
        if choice.startswith("1"):
            alias = self.g_model.get()
            return ("gemini", GEMINI_BASE, dict(GEMINI_MODELS).get(alias, alias), read_key("gemini"))
        if choice.startswith("2"):
            return ("exaone", EXAONE_BASE, EXAONE_MODEL[1], read_key("exaone"))
        if choice.startswith("3"):
            base, key, models = self._config_endpoint("kaggle-qwen4")
            alias = next(iter(models or {}), "qwen4-35b-a3b")
            return ("kaggle-qwen4", base, (models or {}).get(alias, alias), key)
        if choice.startswith("4"):
            base, key, models = self._config_endpoint("colab-inkling")
            alias = next(iter(models or {}), "inkling-2-mini")
            return ("colab-inkling", base, (models or {}).get(alias, alias), key)
        return ("deepseek", DEEPSEEK_BASE,
                dict(DEEPSEEK_MODELS).get(self.d_model.get(), self.d_model.get()),
                self.d_key.get().strip() or read_key("deepseek"))

    def refresh_api_output(self):
        name, base, model_id, key = self._api_output_data()
        shown = key if self._key_shown else ("••••" * 4 if key else "(키 없음)")
        self.o_info.config(text=f"제공자: {name} | Base URL: {base or '—'} | Model: {model_id or '—'} | Key: {shown}")
        curl = (
            f'curl.exe -s -m 60 "{base}/chat/completions" \\\n'
            f'  -H "Authorization: Bearer {key or "<API_KEY>"}" -H "Content-Type: application/json" -d \'\'\'\n'
            f'{{"model": "{model_id}", "messages": [{{"role": "user", "content": "Reply with exactly: OK"}}],\n'
            f'  "max_tokens": 200, "temperature": 0.1, "stream": true}}\n'
            f"'''"
        )
        snippet = json.dumps({
            name: {
                "name": name,
                "package": "@opencode/ai/providers/openai-compatible",
                "settings": {"baseURL": base, "apiKey": key or "<API_KEY>"},
                "models": {model_id: {"modelID": model_id, "limit": {"context": 262144, "output": 8192}}},
            }
        }, ensure_ascii=False, indent=2)
        self.o_curl.delete("1.0", "end")
        self.o_curl.insert("1.0", curl)
        self.o_json.delete("1.0", "end")
        self.o_json.insert("1.0", snippet)

    def toggle_key_visibility(self):
        self._key_shown = not self._key_shown
        self.refresh_api_output()

    # -- log ------------------------------------------------------------
    def _build_log(self):
        f = ttk.LabelFrame(self.body, text="점검 로그", padding=6)
        f.pack(fill=tk.BOTH, expand=True, pady=(6, 6))
        self.logbox = tk.Text(f, height=8, font=("Consolas", 9))
        self.logbox.pack(fill=tk.BOTH, expand=True)
        self.log("Free API Hub 시작 — '전체 점검 (Failover)'으로 우선순위를 확인하세요.")

    # -- failover -------------------------------------------------------
    def failover(self):
        def work():
            self.log("전체 점검 시작: Gemini → EXAONE → Kaggle → Colab → DeepSeek")
            steps = []
            # 1 Gemini (all models in recovery order; paced by each model's RPM)
            prev = None
            for alias, model_id in GEMINI_MODELS:
                if prev:
                    rpm = (GEMINI_LIMITS.get(prev) or (15, 0, 0))[0]
                    time.sleep(60.0 / rpm * 1.1)
                prev = model_id
                ok, info = probe_chat(GEMINI_BASE, self.g_key.get().strip() or read_key("gemini"), model_id)
                self.log(f"1 Gemini {model_id}: {'OK' if ok else 'FAIL'} ({info})")
                if ok:
                    steps.append(("1 Gemini", model_id))
                    break
            else:
                steps.append(("1 Gemini", None))
            # 2 EXAONE
            ok, info = probe_chat(EXAONE_BASE, self.e_key.get().strip() or read_key("exaone"), EXAONE_MODEL[1])
            self.log(f"2 EXAONE {EXAONE_MODEL[1]}: {'OK' if ok else 'FAIL'} ({info})")
            steps.append(("2 EXAONE", EXAONE_MODEL[1] if ok else None))
            # 3 Kaggle
            base, key, models = self._config_endpoint("kaggle-qwen4")
            ok, info = probe_models(base, key) if base else (False, "설정 없음")
            self.log(f"3 Kaggle {base}: {'OK' if ok else 'FAIL'} ({info})")
            steps.append(("3 Kaggle", next(iter(models or {}), "?") if ok else None))
            # 4 Colab
            base, key, models = self._config_endpoint("colab-inkling")
            ok, info = probe_models(base, key) if base else (False, "설정 없음")
            self.log(f"4 Colab {base}: {'OK' if ok else 'FAIL'} ({info})")
            steps.append(("4 Colab", next(iter(models or {}), "?") if ok else None))
            # 5 DeepSeek API
            key = self.d_key.get().strip() or read_key("deepseek")
            if key:
                ok, info = probe_chat(DEEPSEEK_BASE, key, dict(DEEPSEEK_MODELS).get(self.d_model.get(), "deepseek-chat"))
                self.log(f"5 DeepSeek API: {'OK' if ok else 'FAIL'} ({info})")
                steps.append(("5 DeepSeek API", dict(DEEPSEEK_MODELS).get(self.d_model.get(), "deepseek-chat") if ok else None))
            else:
                steps.append(("5 DeepSeek API", None))
                self.log("5 DeepSeek API: 키 없음 (웹 채팅만 사용 가능)")
            for label, model in steps:
                if model:
                    self.active = f"{label} / {model}"
                    self.active_label.config(text=f"ACTIVE: {self.active}")
                    self.log(f"ACTIVE 선택: {self.active}")
                    return
            self.active = None
            self.active_label.config(text="ACTIVE: 없음 (웹 딥시크만 확인)")
            self.log("ACTIVE 없음 — DeepSeek 웹 채팅 접속 확인을 권장합니다.")

        self.thread(work)

    def _tick_auto_refresh(self):
        if self.auto_refresh.get():
            self.thread(self.refresh_kaggle)
            self.thread(self.refresh_colab)
        self.after(60000, self._tick_auto_refresh)


if __name__ == "__main__":
    Hub().mainloop()
