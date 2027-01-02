#!/usr/bin/env python3
"""AI 풀 컨트롤 GUI — pool_gateway.py + OpenCode 멀티 에이전트 대시보드.

상단: 오케스트레이션 IP/포트 설정 → 게이트웨이 가동 + OpenCode 등록
중간: 오케스트레이션(Flash / Flash-Lite / 로컬 / DeepSeek) · 워커(판정/언어/미디어)
하단: Kaggle GPU · Colab · DeepSeek 웹 · TPU 접속/설치/종료

Run:  .\\.venv\\Scripts\\pythonw.exe pool_dashboard.py   (바탕화면: AI 풀 컨트롤.lnk)
"""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

import tkinter as tk
from tkinter import messagebox, ttk

import free_api_hub as hub
import pool_gateway as pg

BASE = Path(__file__).resolve().parent
PY = BASE / ".venv" / "Scripts" / "python.exe"
PYW = BASE / ".venv" / "Scripts" / "pythonw.exe"
KAGGLE_EXE = BASE / ".venv" / "Scripts" / "kaggle.exe"
COLAB_EXE = BASE / ".venv-colab" / "Scripts" / "colab.exe"
OPENCODE_CONFIG = Path.home() / ".config" / "opencode" / "opencode.json"
KAGGLE_JSON = Path.home() / ".kaggle" / "kaggle.json"
PARENT = BASE.parent

FLASH_MODELS = [
    "gemini-3-flash-preview", "gemini-2.5-flash", "gemini-3.5-flash",
    "gemini-3.6-flash", "gemini-3.8-flash", "gemini-helium", "gemini-4-hydrogen",
]
LITE_MODELS = [
    "gemini-flash-lite-latest", "gemini-3.1-flash-lite",
    "gemini-3.1-flash-lite-preview", "gemini-3.5-flash-lite",
]
DEEPSEEK_OPENCODE = "opencode/deepseek-v4.1-flash-free"
OK, WAIT, OFF = "#1a7f37", "#b45309", "#c0392b"


def lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return ""


def kaggle_username() -> str:
    try:
        return (json.loads(KAGGLE_JSON.read_text(encoding="utf-8")).get("username") or "fifthsun")
    except Exception:
        return "fifthsun"


def kernel_src_dir() -> Path:
    for cand in (BASE / "serve-strata", PARENT / "kernels" / "kaggle-strata-qwen4",
                 BASE / "kernels" / "kaggle-strata-qwen4"):
        if (cand / "serve_strata.py").exists():
            return cand
    return BASE / "serve-strata"


def colab_dir() -> Path:
    for cand in (BASE / "serve-strata-colab", PARENT / "colab", BASE / "colab"):
        if (cand / "serve_strata_colab.py").exists():
            return cand
    return BASE / "serve-strata-colab"


def tpu_src_dir() -> Path:
    for cand in (PARENT / "kaggle-strata-opencode" / "kernels" / "kaggle-tpu-v5e8",
                 BASE / "kernels" / "kaggle-tpu-v5e8"):
        if (cand / "serve_tpu.py").exists():
            return cand
    return PARENT / "kaggle-strata-opencode" / "kernels" / "kaggle-tpu-v5e8"


def build_kernel_dir(family: str, model: str) -> Path:
    """Copy serve-strata into a temp kernel dir with family/model defaults set."""
    src = kernel_src_dir()
    slug = f"kaggle-strata-{family}"
    dst = BASE / "kernel-push" / slug
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    script = (src / "serve_strata.py").read_text(encoding="utf-8")
    script = re.sub(r'FAMILY = os\.environ\.get\("STRATA_FAMILY", "[^"]+"\)',
                    f'FAMILY = os.environ.get("STRATA_FAMILY", "{family}")', script)
    script = re.sub(r'MODEL = os\.environ\.get\("STRATA_MODEL", "[^"]+"\)',
                    f'MODEL = os.environ.get("STRATA_MODEL", "{model}")', script)
    script = re.sub(r'CONTEXT = os\.environ\.get\("CONTEXT", "[^"]+"\)',
                    'CONTEXT = os.environ.get("CONTEXT", "256k")', script)
    (dst / "serve_strata.py").write_text(script, encoding="utf-8", newline="")
    (dst / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{kaggle_username()}/{slug}", "title": slug, "code_file": "serve_strata.py",
        "language": "python", "kernel_type": "script", "is_private": True,
        "enable_gpu": True, "enable_internet": True, "machine_shape": "NvidiaTeslaT4",
        "dataset_sources": [], "kernel_sources": [], "competition_sources": [], "model_sources": [],
    }, indent=2), encoding="utf-8")
    return dst


def colab_launch_script(family: str, model: str, port: str = "8081") -> str:
    return f'''import os, subprocess, sys

log = "/content/strata-colab.log"
env = dict(os.environ)
env["PYTHONUNBUFFERED"] = "1"
env["WORK_DIR"] = "/content/strata-work"
env["STRATA_FAMILY"] = "{family}"
env["STRATA_MODEL"] = "{model}"
env["PORT"] = "{port}"
env["CONTEXT"] = "256k"

out = open(log, "w")
proc = subprocess.Popen(
    [sys.executable, "/content/serve_strata_colab.py"],
    stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
    start_new_session=True, env=env, cwd="/content",
)
print("launched pid", proc.pid, "log", log)
'''

# Media rentals follow the free-gpu-api universal-guides: ComfyUI 0.49 on a
# CUDA GPU + HuggingFace model weights + Cloudflare quick tunnel (PUBLIC_URL).
MEDIA_KINDS = {
    "이미지 (Anima/MOSS)": "image",
    "영상 (Wan2.1)": "video",
    "TTS (Qwen3)": "tts",
    "음악 (ACE)": "music",
}
MEDIA_MODELS = {
    # (huggingface repo, filename, target subdir under ComfyUI/models/)
    "image": [
        ("Comfy-Org/Anima", "anima_1.1.safetensors", "checkpoints"),
        ("Comfy-Org/MOSS", "moss_sft.safetensors", "checkpoints"),
    ],
    "video": [
        ("Comfy-Org/Wan_2.1_ComfyUI_repackaged", "wan2.1_t2v_1.3B_fp16.safetensors", "checkpoints"),
        ("Comfy-Org/Wan_2.1_ComfyUI_repackaged", "umt5_xxl_fp8_e4m3fn_scaled.safetensors", "clip"),
    ],
    "tts": [
        ("Qwen/Qwen3-TTS-1.7B-CustomVoice", "model.safetensors", "checkpoints"),
    ],
    "music": [
        ("ACE-Step/ACE-Step-v1-flash", "ace_step_v1_flash.safetensors", "checkpoints"),
    ],
}

MEDIA_KERNEL = '''"""Kaggle media kernel: ComfyUI + model weights + Cloudflare tunnel.

Follows free-gpu-api universal-guides (image-studio / video-studio / tts /
ace-music): ComfyUI 0.49 on a CUDA GPU, HuggingFace weights, then a
quick tunnel printing PUBLIC_URL / API_KEY.
"""
import os, subprocess, sys, time, urllib.request

KIND = os.environ.get("MEDIA_KIND", "image")
PORT = os.environ.get("MEDIA_PORT", "8188")
API_KEY = os.environ.get("MEDIA_API_KEY", "sk-media-kaggle")
ROOT = os.environ.get("WORK_DIR", "/kaggle/working")
COMFY = os.path.join(ROOT, "ComfyUI")

if not os.path.exists(os.path.join(COMFY, "main.py")):
    subprocess.run(["git", "clone", "--depth", "1",
                    "https://github.com/comfyanonymous/ComfyUI.git", COMFY], check=True)
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r",
                os.path.join(COMFY, "requirements.txt")], check=False)

MODELS = __MODELS__

try:
    from huggingface_hub import hf_hub_download
except Exception:
    hf_hub_download = None

for repo, fname, sub in MODELS.get(KIND, []):
    if hf_hub_download is None:
        continue
    try:
        hf_hub_download(repo_id=repo, filename=fname,
                        local_dir=os.path.join(COMFY, "models", sub))
        print("downloaded", repo, fname, flush=True)
    except Exception as exc:
        print("model download failed:", repo, fname, exc, flush=True)

cf = os.path.join(ROOT, "cloudflared")
if not os.path.exists(cf):
    urllib.request.urlretrieve(
        "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64", cf)
os.chmod(cf, 0o755)
tunnel = subprocess.Popen([cf, "tunnel", "--url", f"http://127.0.0.1:{PORT}"],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

proc = subprocess.Popen([sys.executable, "main.py", "--listen", "--port", PORT],
                        cwd=COMFY, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("PUBLIC_URL=" + "", flush=True)
print("API_KEY=" + API_KEY, flush=True)
for line in tunnel.stdout:
    if "trycloudflare.com" in line:
        url = line.split("trycloudflare.com")[1].split()[0]
        print("PUBLIC_URL=https://" + "trycloudflare.com" + url, flush=True)
        break
while proc.poll() is None:
    time.sleep(60)
'''


def build_media_kernel_dir(kind_label: str) -> Path:
    kind = MEDIA_KINDS.get(kind_label, "image")
    slug = f"kaggle-media-{kind}"
    dst = BASE / "kernel-push" / slug
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    script = MEDIA_KERNEL.replace("__MODELS__", repr(MEDIA_MODELS))
    (dst / "serve_media.py").write_text(script, encoding="utf-8", newline="")
    (dst / "kernel-metadata.json").write_text(json.dumps({
        "id": f"{kaggle_username()}/{slug}", "title": slug, "code_file": "serve_media.py",
        "language": "python", "kernel_type": "script", "is_private": True,
        "enable_gpu": True, "enable_internet": True, "machine_shape": "NvidiaTeslaT4",
        "dataset_sources": [], "kernel_sources": [], "competition_sources": [], "model_sources": [],
    }, indent=2), encoding="utf-8")
    return dst


def media_launch_script(kind_label: str) -> str:
    kind = MEDIA_KINDS.get(kind_label, "image")
    return f'''import os, subprocess, sys

env = dict(os.environ)
env["PYTHONUNBUFFERED"] = "1"
env["WORK_DIR"] = "/content"
env["MEDIA_KIND"] = "{kind}"
env["MEDIA_PORT"] = "8188"

out = open("/content/media.log", "w")
proc = subprocess.Popen(
    [sys.executable, "/content/serve_media.py"],
    stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
    start_new_session=True, env=env, cwd="/content",
)
print("launched pid", proc.pid, "log", "/content/media.log")
'''


def port_open(host: str, port: int, timeout: float = 1.5) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def http_ok(url: str, timeout: float = 3.0) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status == 200
    except Exception:
        return False


def run_cli(exe, args, timeout=60) -> str:
    """Console-exe runner with NO console window (avoids flashing terminals)."""
    if not Path(exe).exists():
        return f"CLI not found: {exe}"
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    try:
        r = subprocess.run([str(exe), *args], capture_output=True, text=True,
                           timeout=timeout, env=env,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        return (r.stdout or "") + (r.stderr or "")
    except Exception as exc:  # noqa: BLE001
        return f"{type(exc).__name__}: {exc}"


class Dashboard(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("AI 풀 컨트롤 — 오케스트레이션 · 워커 · 심판 · 임대 GPU/TPU")
        self.geometry("1220x960")
        self.minsize(1020, 760)
        try:
            self.option_add("*Font", ("Segoe UI", 10))
        except Exception:
            pass
        self.gw = None
        self.gateway_proc: subprocess.Popen | None = None
        self.ds_proc: subprocess.Popen | None = None
        self.colab_first_seen: float | None = None
        self._known_ok: dict[str, bool] = {}   # last confirmed reachability per upstream
        self._auto_paused = False              # all OK → stop pinging until manual refresh
        self._alerted: set[str] = set()        # upstreams already popped up for
        self._connected: dict[str, bool] = {"kaggle-qwen4": False, "colab-inkling": False,
                                            "kaggle-tpu": False, "deepseek-web": False}
        self._build_scroll()
        self._build()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._load_settings()
        self.after(400, lambda: self.thread(self.refresh_all))

    def set_conn_btn(self, btn, alias: str, on_text: str = "접속 해제", off_text: str = "접속"):
        """접속 버튼을 접속/접속 해제 토글 상태로 갱신한다."""
        if btn is not None:
            self.ui(btn.config, text=on_text if self._connected.get(alias) else off_text)

    # ---- layout helpers -------------------------------------------------- #
    def _build_scroll(self):
        outer = ttk.Frame(self)
        outer.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(outer, highlightthickness=0)
        vsb = ttk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vsb.set)
        vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = ttk.Frame(self.canvas, padding=(8, 6), width=1200)
        self.win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw", width=1200)
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.win, width=1200))

    def thread(self, fn, *args):
        threading.Thread(target=fn, args=args, daemon=True).start()

    def ui(self, fn, *args, **kwargs):
        self.after(0, lambda: fn(*args, **kwargs))

    def log(self, msg: str):
        line = f"[{time.strftime('%H:%M:%S')}] {msg}"
        if not hasattr(self, "log_text"):
            return

        def _append():
            t = self.log_text
            t.insert("end", line + "\n")
            t.see("end")

        self.ui(_append)

    def section(self, title: str) -> ttk.LabelFrame:
        f = ttk.LabelFrame(self.inner, text=title, padding=5)
        f.pack(fill="x", pady=(5, 0))
        return f

    def btn(self, parent, text, command, row, column, **kw):
        b = ttk.Button(parent, text=text, command=command, **kw)
        b.grid(row=row, column=column, sticky="ew", padx=3, pady=1)
        return b

    def label(self, parent, text, row, column, color="#333", colspan=1, wraplength=0, **kw):
        if wraplength:
            kw["wraplength"] = wraplength
        l = ttk.Label(parent, text=text, foreground=color, **kw)
        l.grid(row=row, column=column, columnspan=colspan, sticky="w", padx=3, pady=1)
        return l

    def _load_settings(self):
        try:
            cfg = json.loads(pg.DEFAULT_CONFIG.read_text(encoding="utf-8"))
            self.host_var.set(str(cfg.get("settings", {}).get("host", "127.0.0.1")))
            self.port_var.set(str(cfg.get("settings", {}).get("port", 8095)))
        except Exception:
            pass

    # ---- top bar --------------------------------------------------------- #
    def _build(self):
        top = ttk.Frame(self.inner)
        top.pack(fill="x", pady=(2, 1))
        ttk.Label(top, text="게이트웨이", font=("", 12, "bold")).pack(side="left", padx=(0, 6))
        ttk.Label(top, text="IP:").pack(side="left")
        self.host_var = tk.StringVar(value="127.0.0.1")
        ip_box = ttk.Combobox(top, textvariable=self.host_var, width=14, state="readonly",
                              values=["127.0.0.1", "0.0.0.0"] + ([lan_ip()] if lan_ip() else []))
        ip_box.pack(side="left", padx=(4, 8))
        ttk.Label(top, text="포트:").pack(side="left")
        self.port_var = tk.StringVar(value="8095")
        ttk.Entry(top, textvariable=self.port_var, width=7).pack(side="left", padx=(4, 10))
        ttk.Button(top, text="▶ 가동 (게이트웨이 + OpenCode 등록)", command=lambda: self.thread(self.gateway_start)).pack(side="left", padx=3)
        ttk.Button(top, text="■ 정지", command=self.gateway_stop).pack(side="left", padx=3)
        ttk.Button(top, text="OpenCode 등록", command=lambda: self.thread(self.register_opencode)).pack(side="left", padx=3)
        ttk.Button(top, text="새로고침", command=lambda: self.thread(self.refresh_all, True)).pack(side="left", padx=3)
        self.auto_refresh = tk.BooleanVar(value=False)
        ttk.Checkbutton(top, text="60초 자동 새로고침 (무인 작업용)", variable=self.auto_refresh,
                        command=self._auto_toggle).pack(side="left", padx=6)
        self.after(60000, self._tick_auto)
        self.gw_status = ttk.Label(top, text="게이트웨이: 확인 중…", foreground=WAIT, font=("", 10, "bold"))
        self.gw_status.pack(side="right", padx=(8, 0))
        self.endpoint_label = ttk.Label(self.inner, text="", foreground="#555")
        self.endpoint_label.pack(fill="x", pady=(0, 2))
        self._log_panel()

        self._orchestration()
        self._worker()
        self._verifier()
        self._connections()

    def _tick_auto(self):
        if self.auto_refresh.get():
            self.thread(self.refresh_all)
        self.after(60000, self._tick_auto)

    def endpoint_host(self) -> str:
        host = (self.host_var.get() or "127.0.0.1").strip()
        if host == "0.0.0.0":
            return lan_ip() or "127.0.0.1"
        return host

    def bind_host(self) -> str:
        return (self.host_var.get() or "127.0.0.1").strip() or "127.0.0.1"

    def gateway_url(self) -> str:
        try:
            port = int(self.port_var.get())
        except ValueError:
            port = 8095
        return f"http://{self.endpoint_host()}:{port}/v1"

    # ---- orchestration --------------------------------------------------- #
    def _orchestration(self):
        f = self.section("1 · 오케스트레이션  —  Flash-Lite → Flash(폴백) → 로컬 → DeepSeek(오픈코드)")
        f.columnconfigure(0, weight=1); f.columnconfigure(1, weight=1)
        f.columnconfigure(2, weight=1); f.columnconfigure(3, weight=1)
        self.o_lite_btn = self.btn(f, "Gemini Flash-Lite 4종\n500 RPD × 4 = 2,000/일 (1순위)", lambda: self.thread(self.probe_ref, "gemini/gemini-flash-lite-latest", "Flash-Lite"), 0, 0)
        self.o_flash_btn = self.btn(f, "Gemini Flash 7종\n20 RPD × 7 = 140/일 (어려운 계획 폴백)", lambda: self.thread(self.probe_ref, "gemini/gemini-3-flash-preview", "Flash"), 0, 1)
        self.o_local_btn = self.btn(f, "로컬 (Amperite / Basalt)\n쿼터 없음 — 로컬 티어", lambda: self.thread(self.check_local), 0, 2)
        self.btn(f, "DeepSeek (OpenCode)\n고급 계획 한정 · 게이트웨이 밖", self.deepseek_opencode_click, 0, 3)
        self.o_status = self.label(f, "체인: Flash-Lite 4종 → Flash 7종(어려운 계획 폴백) → (로컬 티어: pool_config.json에서 추가) → DeepSeek은 수동 전환 · 단발은 pool/quick", 1, 0, "#555", colspan=4)
        self.o_active = self.label(f, "현재 사용 중: —", 2, 0, WAIT, colspan=4)

    # ---- worker ----------------------------------------------------------- #
    def _worker(self):
        """판정 / 언어(4계층: Gemma → 임대 → 로컬 → DeepSeek) / 미디어."""
        f = self.section("2 · 워커  —  판정 / 언어 모델 (4계층) / 미디어")
        for c in range(3):
            f.columnconfigure(c, weight=1)
        self.label(f, "판정 모델 AI", 0, 0, color="#111", font=("", 10, "bold"))
        self.label(f, "언어 모델 AI — 4계층", 0, 1, color="#111", font=("", 10, "bold"))
        self.label(f, "미디어 모델 AI", 0, 2, color="#111", font=("", 10, "bold"))
        # 판정
        self.btn(f, "gemini-decision-1\n10,000/일 · YES/NO 확인", lambda: self.thread(self.probe_yesno, "gemini/gemini-decision-1", "decision-1"), 1, 0)
        self.btn(f, "gemini-decision-2\n10,000/일 · YES/NO 확인", lambda: self.thread(self.probe_yesno, "gemini/gemini-decision-2", "decision-2"), 2, 0)
        self.btn(f, "로컬 판정\nAmperite / Basalt", lambda: self.thread(self.check_local), 3, 0)
        # 언어 모델 4계층
        self.btn(f, "1 · Flash-Lite 4종 → Gemma 31b/26b\n2,000/일 + 28,800/일", lambda: self.thread(self.probe_ref, "gemini/gemini-flash-lite-latest", "Worker Flash-Lite"), 1, 1)
        self.btn(f, "2 · Kaggle → TPU → Colab\n버스트 / 추가 자원", lambda: self.thread(self.check_burst), 2, 1)
        self.btn(f, "3 · 로컬 언어모델\nAmperite / Basalt", lambda: self.thread(self.check_local), 3, 1)
        self.btn(f, "4 · DeepSeek (오픈코드 / 웹)\n전용 계정 · 18081", lambda: self.thread(self.deepseek_both), 4, 1)
        # 미디어
        self.btn(f, "Kaggle → TPU → Colab\n미디어 렌더", lambda: self.thread(self.check_burst), 1, 2)
        self.btn(f, "로컬 이미지/영상/TTS/음악\nComfyUI · Wan · TTS · ACE", lambda: self.thread(self.check_media), 2, 2)
        self.btn(f, "gemini-transcribe-1\n전사 (STT) · 오디오 전용", lambda: self.thread(self.check_transcribe), 3, 2)
        self.w_status = self.label(f, "판정 모델은 채팅 API 미지원(404) 확인됨 · 미디어는 툴 계층에서 호출", 5, 0, "#555", colspan=3, wraplength=400)

    def check_transcribe(self):
        """gemini-transcribe-1 (audio-only): native generateContent reachability."""
        try:
            key = pg.resolve_key("{file:~/.config/opencode/gemini.key}")
            if not key:
                self.log("전사 모델: Gemini 키 없음")
                return
            req = urllib.request.Request(
                "https://generativelanguage.googleapis.com/v1beta/models/gemini-transcribe-1:generateContent",
                data=json.dumps({"contents": [{"parts": [{"text": "transcribe test"}]}]}).encode("utf-8"),
                headers={"Content-Type": "application/json", "x-goog-api-key": key}, method="POST")
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read())
            self.log(f"전사 모델: 연결됨 (HTTP 200, 오디오 전용) — 응답: {str(data.get('candidates'))[:80]}")
            self.ui(self.w_status.config, text="전사 모델: 연결됨 (gemini-transcribe-1, 오디오 전용)", foreground=OK)
        except urllib.error.HTTPError as exc:
            self.log(f"전사 모델: HTTP {exc.code} — {pg.read_limited(exc).decode('utf-8', 'replace')[:120]}")
            self.ui(self.w_status.config, text=f"전사 모델: HTTP {exc.code} (연결 안 됨)", foreground=OFF)
        except Exception as exc:
            self.log(f"전사 모델 확인 실패: {exc}")

    def deepseek_both(self):
        """언어 4계층 마지막: DeepSeek 웹(18081) 확인 + 오픈코드 모델 ID 복사."""
        self.check_deepseek_web()
        self.clipboard_clear()
        self.clipboard_append(DEEPSEEK_OPENCODE)
        self.log(f"OpenCode DeepSeek 모델 ID 복사됨: {DEEPSEEK_OPENCODE} (고급 계획 한정)")

    # ---- bottom connection cards ----------------------------------------- #
    def _connections(self):
        f = self.section("4 · 하단 접속 — 임대할 때마다 비워서 나옵니다. 접속 → 모델 설치·업로드 → 사용")
        f.columnconfigure(0, weight=1); f.columnconfigure(1, weight=1)
        rent_row = ttk.Frame(f)
        rent_row.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 4))
        ttk.Button(rent_row, text="3중 동시 큐 (Kaggle GPU + Colab + TPU) — 첫 성공만 유지",
                   command=lambda: self.thread(self.rent_all)).pack(side="left", padx=3)
        self.rent_status = ttk.Label(rent_row, text="미실행", foreground="#555")
        self.rent_status.pack(side="left", padx=6)
        self._kaggle_card(f, 1)   # row 1, col 0
        self._colab_card(f, 1)    # row 1, col 1
        self._ds_card(f, 2)       # row 2, col 0
        self._tpu_card(f, 2)      # row 2, col 1

    def _card(self, parent, row, col, title):
        card = ttk.LabelFrame(parent, text=title, padding=6)
        card.grid(row=row, column=col, sticky="nsew", padx=4, pady=4)
        card.columnconfigure(0, weight=1)
        card.columnconfigure(1, weight=1)
        card.columnconfigure(2, weight=1)
        return card

    def _mode_row(self, c, row):
        """언어 모델 / 미디어 모델 선택. 미디어 선택 시 종류 콤보 활성화."""
        ttk.Label(c, text="모드:").grid(row=row, column=0, padx=3, pady=2, sticky="w")
        mode = ttk.Combobox(c, values=["언어 모델", "미디어 모델"], width=14, state="readonly")
        mode.set("언어 모델"); mode.grid(row=row, column=1, padx=3, pady=2, sticky="ew")
        kind = ttk.Combobox(c, values=list(MEDIA_KINDS), width=16, state="disabled")
        kind.set(next(iter(MEDIA_KINDS))); kind.grid(row=row, column=2, padx=3, pady=2, sticky="ew")
        mode.bind("<<ComboboxSelected>>", lambda e, k=kind, m=mode: k.configure(state="readonly" if m.get() == "미디어 모델" else "disabled"))
        return mode, kind

    def _kaggle_card(self, parent, row):
        c = self._card(parent, row, 0, "Kaggle GPU · Qwen4-35B-A3B (T4)  [30h/주 · 세션 12h]")
        self.k_status = self.label(c, "상태: 미확인", 0, 0, WAIT, colspan=3, wraplength=400)
        self.k_usage = self.label(c, "한도/사용량: —", 1, 0, "#555", colspan=3, wraplength=400)
        self.k_conn_btn = self.btn(c, "접속", lambda: self.thread(self.kaggle_toggle), 2, 0)
        self.btn(c, "상태 새로고침", lambda: self.thread(self.kaggle_refresh), 2, 1)
        self.btn(c, "모델 설치·업로드", lambda: self.thread(self.kaggle_upload), 2, 2)
        self.k_mode, self.k_media_kind = self._mode_row(c, 3)
        self.label(c, "언어: 커널 푸시 → QUEUED 대기 → PUBLIC_URL/API_KEY → OpenCode 갱신 · 미디어: ComfyUI + 모델 다운로드 → 터널", 4, 0, "#555", colspan=3, wraplength=400)
        self.k_family = ttk.Combobox(c, values=list(hub.STRATA_FAMILIES), width=18, state="readonly")
        self.k_family.set("qwen4-35b-a3b"); self.k_family.grid(row=5, column=0, padx=3, pady=2, sticky="ew")
        self.k_model = ttk.Combobox(c, values=hub.STRATA_FAMILIES["qwen4-35b-a3b"], width=18, state="readonly")
        self.k_model.set("GSQ-RCO-IQ2_S"); self.k_model.grid(row=5, column=1, padx=3, pady=2, sticky="ew")
        self.k_family.bind("<<ComboboxSelected>>", lambda e: self._sync_combo(self.k_family, self.k_model))

    def _colab_card(self, parent, row):
        c = self._card(parent, row, 1, "Colab · Inkling-2-Mini (T4)  [무료 · 세션 최대 12h]")
        self.c_status = self.label(c, "상태: 미확인", 0, 0, WAIT, colspan=3, wraplength=400)
        self.c_usage = self.label(c, "한도/사용량: —", 1, 0, "#555", colspan=3, wraplength=400)
        self.c_conn_btn = self.btn(c, "접속", lambda: self.thread(self.colab_toggle), 2, 0)
        self.btn(c, "상태 새로고침", lambda: self.thread(self.colab_refresh), 2, 1)
        self.btn(c, "OAuth 로그인", self.colab_login, 2, 2)
        self.c_mode, self.c_media_kind = self._mode_row(c, 3)
        self.label(c, "언어: T4 세션 → serve_strata_colab → PUBLIC_URL/API_KEY → OpenCode 갱신 · 미디어: ComfyUI 셋업 → 터널", 4, 0, "#555", colspan=3, wraplength=400)
        self.c_family = ttk.Combobox(c, values=list(hub.STRATA_FAMILIES), width=18, state="readonly")
        self.c_family.set("inkling-2-mini"); self.c_family.grid(row=5, column=0, padx=3, pady=2, sticky="ew")
        self.c_model = ttk.Combobox(c, values=hub.STRATA_FAMILIES["inkling-2-mini"], width=18, state="readonly")
        self.c_model.set("SQ-10"); self.c_model.grid(row=5, column=1, padx=3, pady=2, sticky="ew")
        self.c_family.bind("<<ComboboxSelected>>", lambda e: self._sync_combo(self.c_family, self.c_model))

    def _ds_card(self, parent, row):
        c = self._card(parent, row, 0, "DeepSeek 웹 · ds-free-api (18081)  [전용 계정만]")
        self.ds_status = self.label(c, "상태: 미확인", 0, 0, WAIT, colspan=3, wraplength=400)
        self.ds_usage = self.label(c, "한도/사용량: 세션 기반 · 일일/주간 한도 없음 (차단 위험)", 1, 0, "#555", colspan=3, wraplength=400)
        self.ds_conn_btn = self.btn(c, "접속(서버 시작)", lambda: self.thread(self.ds_toggle), 2, 0)
        self.btn(c, "상태 새로고침", lambda: self.thread(self.check_deepseek_web), 2, 1)
        self.label(c, "설치 절차: 1) 전용 계정 로그인(브라우저) → 2) deepseek-free-api 서버 시작 → 3) 18081 /v1 확인", 3, 0, "#555", colspan=3, wraplength=400)

    def _tpu_card(self, parent, row):
        c = self._card(parent, row, 1, "Kaggle TPU v5e-8 · Muse Glimmer 30B  [20h/주 · 세션 9h]")
        self.t_status = self.label(c, "상태: 미확인", 0, 0, WAIT, colspan=3, wraplength=400)
        self.t_usage = self.label(c, "한도/사용량: —", 1, 0, "#555", colspan=3, wraplength=400)
        self.t_conn_btn = self.btn(c, "접속", lambda: self.thread(self.tpu_toggle), 2, 0)
        self.btn(c, "상태 새로고침", lambda: self.thread(self.tpu_refresh), 2, 1)
        self.btn(c, "Persona 인증", lambda: webbrowser.open("https://www.kaggle.com/settings"), 2, 2)
        self.t_mode, self.t_media_kind = self._mode_row(c, 3)
        self.label(c, "언어: TpuV5E8 푸시 → 대기 → serve_tpu 모델 다운로드·vLLM-TPU 기동 → 터널 · 미디어는 CUDA 필요 (TPU 미지원)", 4, 0, "#555", colspan=3, wraplength=400)

    def _log_panel(self):
        f = self.section("로그")
        self.log_text = tk.Text(f, height=3, wrap="word", font=("Consolas", 9))
        sb = ttk.Scrollbar(f, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=sb.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

    def _verifier(self):
        f = self.section("3 · 독립 검증 / 심판 체인 — Flash-Lite → 임대 → DeepSeek(오픈코드) → 로컬")
        for c in range(4):
            f.columnconfigure(c, weight=1)
        self.btn(f, "1 · Gemini Flash-Lite 4종\n소진 시 gemma-4-31b → 26b-a4b",
                 lambda: self.thread(self.probe_ref, "gemini/gemini-flash-lite-latest", "Verifier Flash-Lite"), 0, 0)
        self.btn(f, "2 · 임대 모델\nKaggle → TPU → Colab", lambda: self.thread(self.check_burst), 0, 1)
        self.btn(f, "3 · OpenCode DeepSeek 1214\n고급 계획 한정", self.deepseek_opencode_click, 0, 2)
        self.btn(f, "4 · 로컬 언어모델\n모두 끊겼을 때", lambda: self.thread(self.check_local), 0, 3)
        self.v_active = self.label(f, "verifier active: —", 1, 0, WAIT, colspan=4)

    @staticmethod
    def _sync_combo(family_box, model_box):
        vals = hub.STRATA_FAMILIES.get(family_box.get(), [])
        model_box["values"] = vals
        if vals:
            model_box.set(vals[0])

    # ---- gateway ---------------------------------------------------------- #
    def _gw(self) -> pg.PoolGateway:
        if self.gw is None:
            self.gw = pg.PoolGateway(pg.DEFAULT_CONFIG, quiet=True)
        return self.gw

    def _save_settings(self):
        try:
            cfg = json.loads(pg.DEFAULT_CONFIG.read_text(encoding="utf-8"))
            cfg.setdefault("settings", {})["host"] = self.bind_host()
            cfg["settings"]["port"] = int(self.port_var.get())
            tmp = pg.DEFAULT_CONFIG.with_name(pg.DEFAULT_CONFIG.name + ".tmp")
            tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            os.replace(tmp, pg.DEFAULT_CONFIG)
        except Exception as exc:
            self.log(f"설정 저장 실패: {exc}")

    def gateway_start(self):
        self._save_settings()
        url = self.gateway_url()
        if http_ok(f"http://{self.endpoint_host()}:{self.port_var.get()}/health"):
            self.log(f"게이트웨이 이미 실행 중 — OpenCode 등록: {url}")
            self.register_opencode()
            return
        if self.gateway_proc and self.gateway_proc.poll() is None:
            self.log("게이트웨이 프로세스가 이미 떠 있습니다.")
            return
        self.log(f"게이트웨이 가동 중 — bind {self.bind_host()}:{self.port_var.get()} …")
        out = open(BASE / "pool-gateway.out", "ab", buffering=0)
        err = open(BASE / "pool-gateway.err", "ab", buffering=0)
        self.gateway_proc = subprocess.Popen(
            [str(PY), str(BASE / "pool_gateway.py"), "serve",
             "--host", self.bind_host(), "--port", str(int(self.port_var.get()))],
            cwd=str(BASE), stdout=out, stderr=err,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW)
        for _ in range(30):
            if http_ok(f"http://{self.endpoint_host()}:{self.port_var.get()}/health", timeout=2):
                self.log(f"게이트웨이 활성화 — {url}")
                self.register_opencode()
                self.refresh_all(True)
                return
            time.sleep(1)
        self.log("게이트웨이 시작 시간 초과 — pool-gateway.log 확인")

    def register_opencode(self):
        try:
            import contextlib, io
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = pg.install_opencode(self.endpoint_host(), int(self.port_var.get()))
            self.log(f"OpenCode 등록 완료 (rc={rc}): {self.gateway_url()} — pool-orchestrator 사용 가능")
            self.log(buf.getvalue().strip())
        except Exception as exc:
            self.log(f"OpenCode 등록 실패: {exc}")

    def gateway_stop(self):
        if self.gateway_proc and self.gateway_proc.poll() is None:
            self.gateway_proc.terminate()
            try:
                self.gateway_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.gateway_proc.kill()
            self.log("게이트웨이 정지")
        else:
            self.log("게이트웨이 프로세스 없음 (외부에서 실행 중일 수 있음)")
        self.gateway_proc = None

    # ---- probes / checks --------------------------------------------------- #
    def probe_ref(self, ref: str, label: str):
        try:
            ok, detail = self._gw().probe_model(ref)
            self.log(f"{label} ({ref}): {'OK' if ok else 'FAIL'} — {detail[:140]}")
            self.ui(self.o_active.config, text=f"최근 확인: {label} {ref} → {'OK' if ok else 'FAIL'} ({detail[:80]})",
                    foreground=OK if ok else OFF)
        except Exception as exc:
            self.log(f"{label} 확인 실패: {exc}")

    def probe_yesno(self, ref: str, label: str):
        """판정 모델 확인: 'YES 또는 NO로만 답하세요' 프롬프트를 실제로 보낸다."""
        gw = self._gw()
        try:
            up_alias, model_alias = pg.split_ref(ref)
            up = gw.config["upstreams"][up_alias]
            mcfg = up["models"][model_alias]
            if gw._model_state(ref, time.time())["cooldown_until"] > time.time():
                self.log(f"{label} ({ref}): 쿨다운 중 — 잠시 후 다시 확인")
                return
            payload = {"messages": [{"role": "user", "content": "YES 또는 NO로만 답하세요: 하늘은 파란가요?"}],
                       "max_tokens": 10, "temperature": 0, "stream": False}
            try:
                resp = gw.open_upstream(ref, payload, False)
                data = json.loads(resp.read())
                ans = ((data["choices"][0].get("message") or {}).get("content") or "").strip()
                gw.record_success(ref, None, 10)
                self.log(f"{label} ({ref}): 연결됨 — 답: {ans!r}")
                self.ui(self.w_status.config, text=f"{label} 연결됨 — 답: {ans!r}", foreground=OK)
            except urllib.error.HTTPError as exc:
                body = pg.read_limited(exc).decode("utf-8", "replace")
                gw.mark_failure(ref, None, exc.code, exc.headers, body)
                self.log(f"{label} ({ref}): HTTP {exc.code} — {body[:120]}")
                self.ui(self.w_status.config, text=f"{label}: HTTP {exc.code} (연결 안 됨)", foreground=OFF)
        except Exception as exc:
            self.log(f"{label} 확인 실패: {exc}")

    def check_local(self):
        parts = []
        for alias in ("amperite", "basalt"):
            try:
                info = self._gw().check_upstream(alias, self._gw().config["upstreams"][alias])
                parts.append(f"{alias}: {'OK' if info.get('reachable') else 'DOWN'}")
            except Exception as exc:
                parts.append(f"{alias}: {exc}")
        self.log("로컬: " + " · ".join(parts))
        self.ui(self.o_active.config, text="로컬 확인: " + " · ".join(parts), foreground=OK if all("OK" in p for p in parts) else WAIT)

    def check_burst(self):
        parts = []
        for alias in ("kaggle-qwen4", "kaggle-tpu", "colab-inkling"):
            try:
                up = self._gw().config["upstreams"].get(alias) or {}
                if up.get("disabled"):
                    parts.append(f"{alias}: 비활성"); continue
                info = self._gw().check_upstream(alias, up)
                parts.append(f"{alias}: {'OK' if info.get('reachable') else 'DOWN'}")
            except Exception as exc:
                parts.append(f"{alias}: {exc}")
        self.log("버스트: " + " · ".join(parts))
        self.ui(self.w_status.config, text="버스트 확인: " + " · ".join(parts),
                foreground=OK if any(": OK" in p for p in parts) else WAIT)

    def check_deepseek_web(self):
        try:
            info = self._gw().check_upstream("deepseek-web", self._gw().config["upstreams"]["deepseek-web"])
            ok = bool(info.get("reachable"))
            self._known_ok["deepseek-web"] = ok
            self._connected["deepseek-web"] = ok
            self.set_conn_btn(self.ds_conn_btn, "deepseek-web", off_text="접속(서버 시작)")
            self.ui(self.ds_status.config, text=f"상태: {'활성화중' if ok else '대기중 — 서버 꺼짐 (18081)'}",
                    foreground=OK if ok else WAIT)
            self.log(f"DeepSeek 웹: {'활성화' if ok else '꺼짐'} ({info.get('error') or 'OK'})")
            return ok
        except Exception as exc:
            self.ui(self.ds_status.config, text=f"상태: 확인 실패 ({exc})", foreground=OFF)
            return False

    def check_media(self):
        bits = []
        for name, port in (("ComfyUI(8188)", 8188), ("Amperite(8091)", 8091), ("Basalt(8070)", 8070)):
            bits.append(f"{name}: {'OK' if port_open('127.0.0.1', port) else 'DOWN'}")
        self.log("미디어 로컬: " + " · ".join(bits) + " · Wan/TTS/ACE Music은 툴로 호출")
        self.ui(self.w_status.config, text="미디어 로컬 확인: " + " · ".join(bits), foreground=OK if any("OK" in b for b in bits) else WAIT)

    def deepseek_opencode_click(self):
        self.clipboard_clear()
        self.clipboard_append(DEEPSEEK_OPENCODE)
        messagebox.showinfo("DeepSeek (OpenCode)", f"게이트웨이 체인 밖 — 고급 계획 한정.\n\n모델 ID 복사됨:\n{DEEPSEEK_OPENCODE}\n\nOpenCode 세션 모델을 수동으로 전환하세요.")

    # ---- refresh ----------------------------------------------------------- #
    def _auto_toggle(self):
        if self.auto_refresh.get():
            self._auto_paused = False
            self.log("자동 새로고침 켜짐 — 연결이 끊기면 팝업으로 확인 후에만 재확인합니다.")
            self.thread(self.refresh_all, True)
        else:
            self.log("자동 새로고침 꺼짐")

    def refresh_all(self, force: bool = False):
        """Gateway health + upstream /models checks (no external CLIs, no chat quota).

        When auto-refresh is on and every upstream was last confirmed OK, the
        ping loop pauses (no usage). A True→False transition pops up a dialog;
        only a user-confirmed re-check pings again.
        """
        try:
            port = int(self.port_var.get())
            if http_ok(f"http://{self.endpoint_host()}:{port}/health", timeout=2):
                self.ui(self.gw_status.config, text=f"게이트웨이: 실행 중 ({self.gateway_url()})", foreground=OK)
                self.ui(self.endpoint_label.config, text=f"OpenCode가 받는 주소: {self.gateway_url()}  ·  bind: {self.bind_host()}:{port}")
            else:
                self.ui(self.gw_status.config, text="게이트웨이: 꺼짐 — ▶ 가동", foreground=OFF)
                self.ui(self.endpoint_label.config, text=f"OpenCode 등록 주소(예정): {self.gateway_url()}  ·  bind: {self.bind_host()}:{port}")
            gw = self._gw()
            if self.auto_refresh.get() and self._auto_paused and not force:
                snap = gw.status_snapshot()
                self.ui(self.o_active.config, text=f"오케스트레이터 active: {snap['routes']['orchestrator']['active'] or '없음'}")
                self.ui(self.v_active.config, text=f"verifier active: {snap['routes']['verifier']['active'] or '없음'}")
                self.log("모든 API 연결 확인됨 — 자동 새로고침 일시정지 중 (수동 새로고침으로 재개)")
                return
            transitions: list[str] = []
            for alias, up in (gw.config.get("upstreams") or {}).items():
                if up.get("disabled"):
                    continue
                info = gw.check_upstream(alias, up)
                ok = bool(info.get("reachable"))
                if self._known_ok.get(alias) is True and not ok and alias not in self._alerted:
                    transitions.append(alias)
                    self._alerted.add(alias)
                if ok:
                    self._alerted.discard(alias)
                self._known_ok[alias] = ok
            snap = gw.status_snapshot()
            self.ui(self.o_active.config, text=f"오케스트레이터 active: {snap['routes']['orchestrator']['active'] or '없음'}")
            self.ui(self.v_active.config, text=f"verifier active: {snap['routes']['verifier']['active'] or '없음'}")
            if self._known_ok and all(self._known_ok.values()):
                self._auto_paused = True
                self.log("모든 API 연결됨 — 자동 새로고침 일시정지")
            else:
                self._auto_paused = False
            # 접속 전에는 외부 CLI(Kaggle/Colab/TPU/DeepSeek 웹)를 건드리지 않는다.
            # 각 카드의 "상태 새로고침" / "접속" 버튼에서만 실행한다.
            if transitions:
                self.ui(self._disconnect_popup, transitions)
        except Exception as exc:
            self.log(f"새로고침 실패: {exc}")

    def _disconnect_popup(self, aliases: list[str]):
        msg = ("다음 API의 연결이 끊겼습니다:\n" + "\n".join(f"• {a}" for a in aliases) +
               "\n\n다시 확인하시겠습니까?\n(아니오: 로컬 폴백으로 계속하고 자동 확인은 멈춥니다.)")
        if messagebox.askyesno("API 연결 끊김", msg):
            self.thread(self._recheck, aliases)
        else:
            self.log("연결 끊김 확인 보류 — 로컬 폴백 유지 (수동 새로고침으로 재개)")

    def _recheck(self, aliases: list[str]):
        gw = self._gw()
        for alias in aliases:
            up = (gw.config.get("upstreams") or {}).get(alias) or {}
            if up.get("disabled"):
                continue
            info = gw.check_upstream(alias, up)
            ok = bool(info.get("reachable"))
            self._known_ok[alias] = ok
            if ok:
                self._alerted.discard(alias)
                self.log(f"{alias} 복구됨 — 연결 확인")
            else:
                self.log(f"{alias} 여전히 끊김 — {info.get('error') or ''}")
        if self._known_ok and all(self._known_ok.values()):
            self._auto_paused = True

    # ---- Kaggle ------------------------------------------------------------ #
    def _kaggle_kernel(self) -> str:
        return f"{kaggle_username()}/kaggle-strata-qwen4"

    def _kaggle_quota_text(self) -> str:
        out = run_cli(KAGGLE_EXE, ["quota"], timeout=60)
        m = re.search(r"GPU\s+([\d.]+h)\s+([\d.]+h)\s+([\d.]+h)\s+(\S+)", out)
        if m:
            return f"한도/사용량: GPU 사용 {m.group(1)} / 잔여 {m.group(2)} / 전체 {m.group(3)} (초기화: {m.group(4)})"
        return f"한도/사용량: {out.strip().splitlines()[-1] if out.strip() else '확인 실패'}"

    def kaggle_refresh(self):
        try:
            out = run_cli(KAGGLE_EXE, ["kernels", "status", self._kaggle_kernel()], timeout=60)
            first = next((ln for ln in out.splitlines() if "KernelWorkerStatus" in ln),
                         out.strip().splitlines()[0] if out.strip() else "")
            if "QUEUED" in first:
                self.ui(self.k_status.config, text=f"상태: 접속 대기중 — {first}", foreground=WAIT)
            elif "RUNNING" in first:
                self.ui(self.k_status.config, text=f"상태: 활성화중 — {first}", foreground=OK)
            elif "COMPLETE" in first or "ERROR" in first:
                self.ui(self.k_status.config, text=f"상태: 종료 — {first}", foreground=OFF)
            else:
                self.ui(self.k_status.config, text=f"상태: {first or '미확인'}", foreground=WAIT)
            self._known_ok["kaggle-qwen4"] = "RUNNING" in first
            self._connected["kaggle-qwen4"] = "RUNNING" in first
            self.set_conn_btn(self.k_conn_btn, "kaggle-qwen4")
            self.ui(self.k_usage.config, text=self._kaggle_quota_text())
        except Exception as exc:
            self.ui(self.k_status.config, text=f"상태: 확인 실패 ({exc})", foreground=OFF)

    def _kaggle_read_api(self):
        out = run_cli(KAGGLE_EXE, ["kernels", "logs", self._kaggle_kernel()], timeout=90)
        m_url = re.search(r"PUBLIC_URL=(https://\S+)", out)
        m_key = re.search(r"API_KEY=(sk-strata-\S+)", out)
        return (m_url.group(1), m_key.group(1)) if m_url and m_key else None

    def kaggle_toggle(self):
        if self._connected.get("kaggle-qwen4"):
            self.kaggle_disconnect()
        else:
            self.kaggle_connect()

    def kaggle_disconnect(self):
        slugs = [self._kaggle_kernel()] + [f"{kaggle_username()}/kaggle-media-{k}" for k in MEDIA_KINDS.values()]
        out = ""
        for slug in slugs:
            out = run_cli(KAGGLE_EXE, ["kernels", "delete", slug, "-y"], timeout=60)
        self._connected["kaggle-qwen4"] = False
        self.set_conn_btn(self.k_conn_btn, "kaggle-qwen4")
        self.ui(self.k_status.config, text=f"상태: 종료 (접속 해제) — {out.strip().splitlines()[-1] if out.strip() else ''}", foreground=OFF)
        self.log("Kaggle 접속 해제 — 커널 삭제 요청")

    def kaggle_media_connect(self, kind_label: str):
        dst = build_media_kernel_dir(kind_label)
        kernel = f"{kaggle_username()}/{dst.name}"
        self.ui(self.k_status.config, text=f"상태: 접속 대기중 — 미디어 {kind_label} 커널 푸시…", foreground=WAIT)
        run_cli(KAGGLE_EXE, ["kernels", "push", "-p", str(dst), "--accelerator", "NvidiaTeslaT4"], timeout=180)
        for _ in range(60):
            out = run_cli(KAGGLE_EXE, ["kernels", "status", kernel], timeout=60)
            if "RUNNING" in out:
                break
            time.sleep(20)
        else:
            self.ui(self.k_status.config, text="상태: 아직 QUEUED — 나중에 새로고침", foreground=WAIT)
            return
        for _ in range(18):
            logs = run_cli(KAGGLE_EXE, ["kernels", "logs", kernel], timeout=90)
            m_url = re.search(r"PUBLIC_URL=(https://\S+)", logs)
            m_key = re.search(r"API_KEY=(sk-media-\S+)", logs)
            if m_url and m_key:
                self._connected["kaggle-qwen4"] = True
                self.set_conn_btn(self.k_conn_btn, "kaggle-qwen4")
                self.ui(self.k_status.config, text=f"상태: 활성화중 (미디어 {kind_label}) — {m_url.group(1)}", foreground=OK)
                self.log(f"Kaggle 미디어 접속 완료 — {kind_label} {m_url.group(1)}")
                self.refresh_all(True)
                return
            time.sleep(20)
        self.ui(self.k_status.config, text="상태: RUNNING — 터널 URL 미확인", foreground=WAIT)

    def kaggle_connect(self):
        if self.k_mode.get() == "미디어 모델":
            self.kaggle_media_connect(self.k_media_kind.get())
            return
        kernel = self._kaggle_kernel()
        self.ui(self.k_status.config, text="상태: 접속 대기중 — 커널 푸시…", foreground=WAIT)
        out = run_cli(KAGGLE_EXE, ["kernels", "status", kernel], timeout=60)
        if "RUNNING" not in out and "QUEUED" not in out:
            run_cli(KAGGLE_EXE, ["kernels", "push", "-p", str(kernel_src_dir()),
                                     "--accelerator", "NvidiaTeslaT4"], timeout=180)
        for _ in range(120):
            out = run_cli(KAGGLE_EXE, ["kernels", "status", kernel], timeout=60)
            if "QUEUED" in out:
                self.ui(self.k_status.config, text="상태: 접속 대기중 (QUEUED — 쿼터 소모 없음)", foreground=WAIT)
            elif "RUNNING" in out:
                break
            time.sleep(15)
        else:
            self.ui(self.k_status.config, text="상태: 아직 QUEUED — 나중에 새로고침", foreground=WAIT)
            return
        for _ in range(18):
            api = self._kaggle_read_api()
            if api:
                subprocess.run([str(PY), "update_opencode_provider.py", api[0], api[1],
                                "qwen4-35b-a3b-gsq-rco-iq2_s"], cwd=str(BASE),
                               capture_output=True, timeout=120,
                               creationflags=subprocess.CREATE_NO_WINDOW)
                self._connected["kaggle-qwen4"] = True
                self.set_conn_btn(self.k_conn_btn, "kaggle-qwen4")
                self.ui(self.k_status.config, text=f"상태: 활성화중 — {api[0]}", foreground=OK)
                self.ui(self.k_usage.config, text=self._kaggle_quota_text())
                self.log(f"Kaggle 접속 완료 — {api[0]} (OpenCode 갱신)")
                self.refresh_all(True)
                return
            time.sleep(20)
        self.ui(self.k_status.config, text="상태: RUNNING — 로그에서 URL/키 미확인", foreground=WAIT)

    def kaggle_upload(self):
        dst = build_kernel_dir(self.k_family.get(), self.k_model.get())
        self.ui(self.k_status.config, text=f"상태: 접속 대기중 — {dst.name} 업로드…", foreground=WAIT)
        out = run_cli(KAGGLE_EXE, ["kernels", "push", "-p", str(dst),
                                       "--accelerator", "NvidiaTeslaT4"], timeout=180)
        self.ui(self.k_status.config, text=f"상태: 업로드 완료 — {dst.name} ({self.k_family.get()} / {self.k_model.get()})",
                foreground=OK)
        self.log(f"Kaggle 모델 설치·업로드: {dst.name} — {out.strip().splitlines()[-1] if out.strip() else ''}")
        self.kaggle_refresh()

    # (접속 해제 = kaggle_toggle → kaggle_disconnect; 별도 종료 버튼 없음)

    # ---- Colab ------------------------------------------------------------- #
    def colab_refresh(self):
        try:
            out = run_cli(COLAB_EXE, ["sessions"], timeout=60)
        except Exception as exc:
            self.ui(self.c_status.config, text=f"상태: 확인 실패 ({exc})", foreground=OFF)
            return
        if "strata-t4" in out:
            if self.colab_first_seen is None:
                self.colab_first_seen = time.time()
            elapsed = time.time() - self.colab_first_seen
            self._known_ok["colab-inkling"] = True
            self._connected["colab-inkling"] = True
            self.set_conn_btn(self.c_conn_btn, "colab-inkling")
            self.ui(self.c_status.config, text="상태: 활성화중 — Colab 세션 strata-t4", foreground=OK)
            self.ui(self.c_usage.config, text=f"한도/사용량: 세션 경과 {elapsed/3600:.2f}h / 최대 12h (로컬 추정) · 선점 종료 가능")
        else:
            self.colab_first_seen = None
            self._known_ok["colab-inkling"] = False
            self._connected["colab-inkling"] = False
            self.set_conn_btn(self.c_conn_btn, "colab-inkling")
            self.ui(self.c_status.config, text="상태: 접속 대기중 — 활성 세션 없음", foreground=WAIT)
            self.ui(self.c_usage.config, text="한도/사용량: 무료 T4 · 세션 최대 12h · 단기 대화형만")

    def colab_login(self):
        if not COLAB_EXE.exists():
            messagebox.showwarning("Colab CLI 없음", f"{COLAB_EXE} 가 없습니다.")
            return
        subprocess.Popen([str(COLAB_EXE), "login"])
        self.log("Colab OAuth 로그인 창을 열었습니다.")

    def colab_toggle(self):
        if self._connected.get("colab-inkling"):
            self.colab_disconnect()
        else:
            self.colab_connect()

    def colab_disconnect(self):
        out = run_cli(COLAB_EXE, ["delete", "-s", "strata-t4"], timeout=60)
        self._connected["colab-inkling"] = False
        self.set_conn_btn(self.c_conn_btn, "colab-inkling")
        self.ui(self.c_status.config, text=f"상태: 종료 (접속 해제) — {out.strip().splitlines()[-1] if out.strip() else ''}", foreground=OFF)
        self.log("Colab 접속 해제 — 세션 삭제 요청")

    def colab_media_connect(self, kind_label: str):
        kind = MEDIA_KINDS.get(kind_label, "image")
        poll = colab_dir() / "media_poll.py"
        poll.write_text('try:\n    print(open("/content/media.log").read())\nexcept Exception as e:\n    print("no media log yet:", e)\n',
                        encoding="utf-8", newline="")
        local = colab_dir() / f"media_launch_{kind}.py"
        local.write_text(media_launch_script(kind_label), encoding="utf-8", newline="")
        self.ui(self.c_status.config, text=f"상태: 접속 대기중 — 미디어 {kind_label} 셋업…", foreground=WAIT)
        run_cli(COLAB_EXE, ["new", "-s", "strata-t4", "--gpu", "T4"], timeout=180)
        run_cli(COLAB_EXE, ["upload", "-s", "strata-t4", str(local), f"/content/{local.name}"], timeout=120)
        run_cli(COLAB_EXE, ["exec", "-s", "strata-t4", "-f", str(local)], timeout=120)
        for _ in range(60):
            out = run_cli(COLAB_EXE, ["exec", "-s", "strata-t4", "-f", str(poll)], timeout=120)
            m_url = re.search(r"PUBLIC_URL=(https://\S+)", out)
            m_key = re.search(r"API_KEY=(sk-media-\S+)", out)
            if m_url and m_key:
                self._connected["colab-inkling"] = True
                self.set_conn_btn(self.c_conn_btn, "colab-inkling")
                self.ui(self.c_status.config, text=f"상태: 활성화중 (미디어 {kind_label}) — {m_url.group(1)}", foreground=OK)
                self.log(f"Colab 미디어 접속 완료 — {kind_label} {m_url.group(1)}")
                self.refresh_all(True)
                return
            time.sleep(15)
        self.ui(self.c_status.config, text="상태: 서버 시작 타임아웃 — 새로고침으로 확인", foreground=OFF)

    def colab_connect(self):
        if self.c_mode.get() == "미디어 모델":
            self.colab_media_connect(self.c_media_kind.get())
            return
        self.ui(self.c_status.config, text="상태: 접속 대기중 — 세션 확인…", foreground=WAIT)
        out = run_cli(COLAB_EXE, ["sessions"], timeout=60)
        if "strata-t4" not in out:
            run_cli(COLAB_EXE, ["new", "-s", "strata-t4", "--gpu", "T4"], timeout=180)
        run_cli(COLAB_EXE, ["upload", "-s", "strata-t4",
                                str(colab_dir() / "serve_strata_colab.py"), "/content/serve_strata_colab.py"], timeout=120)
        run_cli(COLAB_EXE, ["exec", "-s", "strata-t4", "-f",
                                str(colab_dir() / "colab_launch_server.py")], timeout=120)
        for _ in range(60):
            out = run_cli(COLAB_EXE, ["exec", "-s", "strata-t4", "-f",
                                          str(colab_dir() / "colab_poll.py")], timeout=120)
            m_url = re.search(r"PUBLIC_URL=(https://\S+)", out)
            m_key = re.search(r"API_KEY=(sk-strata-\S+)", out)
            if m_url and m_key:
                subprocess.run([str(PY), str(colab_dir() / "update_opencode_colab.py"),
                                m_url.group(1), m_key.group(1), "inkling-2-mini-sq-10"],
                               cwd=str(BASE), capture_output=True, timeout=120,
                               creationflags=subprocess.CREATE_NO_WINDOW)
                self._connected["colab-inkling"] = True
                self.set_conn_btn(self.c_conn_btn, "colab-inkling")
                self.ui(self.c_status.config, text=f"상태: 활성화중 — {m_url.group(1)}", foreground=OK)
                self.log(f"Colab 접속 완료 — {m_url.group(1)}")
                self.refresh_all(True)
                return
            time.sleep(15)
        self.ui(self.c_status.config, text="상태: 서버 시작 타임아웃 — 새로고침으로 확인", foreground=OFF)

    def colab_upload(self):
        local = colab_dir() / f"colab_launch_{self.c_family.get()}.py"
        local.write_text(colab_launch_script(self.c_family.get(), self.c_model.get()), encoding="utf-8", newline="")
        self.ui(self.c_status.config, text=f"상태: 접속 대기중 — {self.c_family.get()} / {self.c_model.get()} 업로드…", foreground=WAIT)
        run_cli(COLAB_EXE, ["upload", "-s", "strata-t4", str(local),
                                f"/content/colab_launch_{self.c_family.get()}.py"], timeout=120)
        out = run_cli(COLAB_EXE, ["exec", "-s", "strata-t4", "-f", str(local)], timeout=120)
        self.ui(self.c_status.config, text=f"상태: {'활성화중' if 'launched pid' in out else '업로드 확인 필요'} — {self.c_family.get()} / {self.c_model.get()}",
                foreground=OK if "launched pid" in out else WAIT)
        self.log(f"Colab 모델 설치·업로드: {self.c_family.get()} / {self.c_model.get()}")

    # ---- DeepSeek 웹 -------------------------------------------------------- #
    def ds_toggle(self):
        if self._connected.get("deepseek-web") or (self.ds_proc and self.ds_proc.poll() is None):
            self.ds_stop()
        else:
            self.ds_start()

    def ds_start(self):
        if self.ds_proc and self.ds_proc.poll() is None:
            self.log("DeepSeek 웹 서버 이미 실행 중")
            self.check_deepseek_web()
            return
        venv_py = PARENT / "deepseek-free-api" / ".venv" / "Scripts" / "python.exe"
        if not venv_py.exists():
            venv_py = PY
        self.ui(self.ds_status.config, text="상태: 접속 대기중 — 서버 시작…", foreground=WAIT)
        out = open(BASE / "ds-free-api.log", "ab", buffering=0)
        self.ds_proc = subprocess.Popen([str(venv_py), "server.py"], cwd=str(PARENT / "deepseek-free-api"),
                                        stdout=out, stderr=subprocess.STDOUT,
                                        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW)
        for _ in range(20):
            if port_open("127.0.0.1", 18081):
                self.check_deepseek_web()
                return
            time.sleep(1)
        self.ui(self.ds_status.config, text="상태: 접속 대기중 — 18081 미응답 (로그 확인)", foreground=WAIT)

    def ds_stop(self):
        if self.ds_proc and self.ds_proc.poll() is None:
            self.ds_proc.terminate()
            try:
                self.ds_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.ds_proc.kill()
            self.log("DeepSeek 웹 서버 정지")
        else:
            self.log("DeepSeek 웹 프로세스 없음")
        self.ds_proc = None
        self._connected["deepseek-web"] = False
        self.set_conn_btn(self.ds_conn_btn, "deepseek-web", off_text="접속(서버 시작)")
        self.check_deepseek_web()

    # ---- TPU --------------------------------------------------------------- #
    def _tpu_kernel(self) -> str:
        return f"{kaggle_username()}/kaggle-tpu-v5e8"

    def tpu_refresh(self):
        try:
            out = run_cli(KAGGLE_EXE, ["kernels", "status", self._tpu_kernel()], timeout=60)
            first = next((ln for ln in out.splitlines() if "KernelWorkerStatus" in ln),
                         out.strip().splitlines()[0] if out.strip() else "")
            if "QUEUED" in first:
                self.ui(self.t_status.config, text=f"상태: 접속 대기중 — {first}", foreground=WAIT)
            elif "RUNNING" in first:
                self.ui(self.t_status.config, text=f"상태: 활성화중 — {first}", foreground=OK)
            elif "COMPLETE" in first or "ERROR" in first:
                self.ui(self.t_status.config, text=f"상태: 종료 — {first}", foreground=OFF)
            else:
                self.ui(self.t_status.config, text=f"상태: {first or '미확인 (Persona 인증 필요)'}", foreground=WAIT)
            self._known_ok["kaggle-tpu"] = "RUNNING" in first
            self._connected["kaggle-tpu"] = "RUNNING" in first
            self.set_conn_btn(self.t_conn_btn, "kaggle-tpu")
            q = run_cli(KAGGLE_EXE, ["quota"], timeout=60)
            m = re.search(r"TPU\s+([\d.]+h)\s+([\d.]+h)\s+([\d.]+h)\s+(\S+)", q)
            self.ui(self.t_usage.config, text=(f"한도/사용량: TPU 사용 {m.group(1)} / 잔여 {m.group(2)} / 전체 {m.group(3)} (초기화: {m.group(4)})"
                                               if m else "한도/사용량: TPU 20h/주 (별도 풀) · 세션 최대 9h"))
        except Exception as exc:
            self.ui(self.t_status.config, text=f"상태: 확인 실패 ({exc})", foreground=OFF)

    def _prepare_tpu_dst(self) -> Path:
        src = tpu_src_dir()
        if not (src / "serve_tpu.py").exists():
            raise FileNotFoundError(f"TPU 커널 소스 없음: {src}")
        dst = BASE / "kernel-push" / "kaggle-tpu-v5e8"
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
        meta = json.loads((dst / "kernel-metadata.json").read_text(encoding="utf-8"))
        meta["id"] = self._tpu_kernel()
        (dst / "kernel-metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return dst

    def tpu_toggle(self):
        if self._connected.get("kaggle-tpu"):
            self.tpu_disconnect()
        else:
            self.tpu_connect()

    def tpu_disconnect(self):
        out = run_cli(KAGGLE_EXE, ["kernels", "delete", self._tpu_kernel(), "-y"], timeout=60)
        self._connected["kaggle-tpu"] = False
        self.set_conn_btn(self.t_conn_btn, "kaggle-tpu")
        self.ui(self.t_status.config, text=f"상태: 종료 (접속 해제) — {out.strip().splitlines()[-1] if out.strip() else ''}", foreground=OFF)
        self.log("TPU 접속 해제 — 커널 삭제 요청")

    def tpu_connect(self):
        if self.t_mode.get() == "미디어 모델":
            self.log("TPU는 CUDA 미디어(ComfyUI) 미지원 — 언어 모델로 접속합니다.")
            self.ui(self.t_status.config, text="상태: 미디어 미지원 — 언어 모델로 접속 중…", foreground=WAIT)
        try:
            dst = self._prepare_tpu_dst()
        except FileNotFoundError as exc:
            self.ui(self.t_status.config, text=f"상태: 소스 없음 — {exc}", foreground=OFF)
            return
        self.ui(self.t_status.config, text="상태: 접속 대기중 — 커널 푸시…", foreground=WAIT)
        run_cli(KAGGLE_EXE, ["kernels", "push", "-p", str(dst), "--accelerator", "TpuV5E8"], timeout=300)
        for _ in range(60):
            out = run_cli(KAGGLE_EXE, ["kernels", "status", self._tpu_kernel()], timeout=60)
            if "QUEUED" in out:
                self.ui(self.t_status.config, text="상태: 접속 대기중 (QUEUED)", foreground=WAIT)
            elif "RUNNING" in out:
                break
            time.sleep(20)
        else:
            self.ui(self.t_status.config, text="상태: 아직 QUEUED — 나중에 새로고침", foreground=WAIT)
            return
        self.ui(self.t_status.config, text="상태: 활성화중 — 모델 다운로드/컴파일 중 (수 분)", foreground=OK)
        for _ in range(30):
            logs = run_cli(KAGGLE_EXE, ["kernels", "logs", self._tpu_kernel()], timeout=90)
            m_url = re.search(r"PUBLIC_URL=(https://\S+)", logs)
            m_key = re.search(r"API_KEY=(sk-tpu-\S+)", logs)
            if m_url and m_key:
                self._register_tpu_provider(m_url.group(1), m_key.group(1))
                self._connected["kaggle-tpu"] = True
                self.set_conn_btn(self.t_conn_btn, "kaggle-tpu")
                self.ui(self.t_status.config, text=f"상태: 활성화중 — {m_url.group(1)}", foreground=OK)
                self.log(f"TPU 접속 완료 — {m_url.group(1)}")
                self.refresh_all(True)
                return
            time.sleep(20)
        self.ui(self.t_status.config, text="상태: RUNNING — 터널 URL 미확인", foreground=WAIT)

    def _register_tpu_provider(self, url: str, key: str):
        try:
            oc = json.loads(OPENCODE_CONFIG.read_text(encoding="utf-8"))
        except Exception:
            return
        prov = oc.setdefault("providers", {}).setdefault("kaggle-tpu", {})
        prov.setdefault("name", "Kaggle TPU v5e-8 — Muse Glimmer 30B (vLLM-TPU)")
        prov.setdefault("package", "@opencode/ai/providers/openai-compatible")
        prov.setdefault("compatibility", {"reasoningField": "reasoning_content"})
        prov["settings"] = {"baseURL": (url.rstrip("/") if url.endswith("/v1") else url.rstrip("/") + "/v1"),
                            "apiKey": key}
        prov.setdefault("models", {})["muse-glimmer"] = {
            "modelID": "Muse-Glimmer-1.5-30B",
            "name": "Muse Glimmer 1.5 30B (TPU v5e-8, bf16, 256K)",
            "capabilities": {"tools": True, "input": ["text", "image"], "output": ["text"],
                             "reasoning": {"supported": True, "effort": ["low", "medium", "high"]}},
            "limit": {"context": 262144, "input": 262144, "output": 8192},
        }
        backup = pg._backup(OPENCODE_CONFIG)
        tmp = OPENCODE_CONFIG.with_name(OPENCODE_CONFIG.name + ".tmp")
        tmp.write_text(json.dumps(oc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, OPENCODE_CONFIG)
        self.log(f"OpenCode kaggle-tpu 등록 (백업: {backup})")

    # ---- 3중 동시 큐: 첫 성공만 유지 ------------------------------------- #
    def rent_all(self):
        self.thread(self._rent_all_worker)

    def _rent_all_worker(self):
        """Queue Kaggle GPU + Colab + TPU at once; keep the first that connects."""
        self.ui(self.rent_status.config, text="3중 동시 큐 신청 중 — Kaggle GPU / Colab / TPU …", foreground=WAIT)
        self.log("3중 동시 큐: 세 임대를 동시에 신청합니다.")
        run_cli(KAGGLE_EXE, ["kernels", "push", "-p", str(kernel_src_dir()),
                             "--accelerator", "NvidiaTeslaT4"], timeout=180)
        try:
            run_cli(KAGGLE_EXE, ["kernels", "push", "-p", str(self._prepare_tpu_dst()),
                                 "--accelerator", "TpuV5E8"], timeout=300)
        except Exception as exc:
            self.log(f"3중 큐: TPU 푸시 생략 ({exc})")
        run_cli(COLAB_EXE, ["new", "-s", "strata-t4", "--gpu", "T4"], timeout=180)
        winner = None
        for _ in range(72):  # ~36 min
            states = {
                "kaggle-qwen4": run_cli(KAGGLE_EXE, ["kernels", "status", self._kaggle_kernel()], timeout=60),
                "colab-inkling": run_cli(COLAB_EXE, ["sessions"], timeout=60),
                "kaggle-tpu": run_cli(KAGGLE_EXE, ["kernels", "status", self._tpu_kernel()], timeout=60),
            }
            for alias, out in states.items():
                if (alias == "colab-inkling" and "strata-t4" in out) or \
                        (alias != "colab-inkling" and "RUNNING" in out):
                    winner = alias
                    break
            if winner:
                break
            time.sleep(30)
        if not winner:
            self.ui(self.rent_status.config, text="3중 큐: 아직 접속 없음 — 각 카드 새로고침으로 확인", foreground=WAIT)
            self.log("3중 동시 큐: 36분 내 접속 없음")
            return
        self.log(f"3중 동시 큐: 첫 성공 — {winner}. 나머지 종료")
        self.ui(self.rent_status.config, text=f"3중 큐: {winner} 유지 중, 나머지 종료", foreground=OK)
        self._finish_rent_winner(winner)
        for alias in ("kaggle-qwen4", "colab-inkling", "kaggle-tpu"):
            if alias != winner:
                self._terminate_rent(alias)
        self.refresh_all(True)

    def _finish_rent_winner(self, winner: str):
        """Read the winner's PUBLIC_URL/API_KEY and register it in OpenCode."""
        if winner == "kaggle-qwen4":
            for _ in range(18):
                api = self._kaggle_read_api()
                if api:
                    subprocess.run([str(PY), "update_opencode_provider.py", api[0], api[1],
                                    "qwen4-35b-a3b-gsq-rco-iq2_s"], cwd=str(BASE),
                                   capture_output=True, timeout=120,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
                    self._known_ok["kaggle-qwen4"] = True
                    self.ui(self.k_status.config, text=f"상태: 활성화중 — {api[0]} (3중 큐 승자)", foreground=OK)
                    return
                time.sleep(20)
            self.ui(self.k_status.config, text="상태: RUNNING — URL/키 미확인", foreground=WAIT)
        elif winner == "colab-inkling":
            run_cli(COLAB_EXE, ["upload", "-s", "strata-t4",
                                str(colab_dir() / "serve_strata_colab.py"), "/content/serve_strata_colab.py"], timeout=120)
            run_cli(COLAB_EXE, ["exec", "-s", "strata-t4", "-f",
                                str(colab_dir() / "colab_launch_server.py")], timeout=120)
            for _ in range(60):
                out = run_cli(COLAB_EXE, ["exec", "-s", "strata-t4", "-f",
                                          str(colab_dir() / "colab_poll.py")], timeout=120)
                m_url = re.search(r"PUBLIC_URL=(https://\S+)", out)
                m_key = re.search(r"API_KEY=(sk-strata-\S+)", out)
                if m_url and m_key:
                    subprocess.run([str(PY), str(colab_dir() / "update_opencode_colab.py"),
                                    m_url.group(1), m_key.group(1), "inkling-2-mini-sq-10"],
                                   cwd=str(BASE), capture_output=True, timeout=120,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
                    self._known_ok["colab-inkling"] = True
                    self.ui(self.c_status.config, text=f"상태: 활성화중 — {m_url.group(1)} (3중 큐 승자)", foreground=OK)
                    return
                time.sleep(15)
            self.ui(self.c_status.config, text="상태: RUNNING — URL/키 미확인", foreground=WAIT)
        elif winner == "kaggle-tpu":
            for _ in range(30):
                logs = run_cli(KAGGLE_EXE, ["kernels", "logs", self._tpu_kernel()], timeout=90)
                m_url = re.search(r"PUBLIC_URL=(https://\S+)", logs)
                m_key = re.search(r"API_KEY=(sk-tpu-\S+)", logs)
                if m_url and m_key:
                    self._register_tpu_provider(m_url.group(1), m_key.group(1))
                    self._known_ok["kaggle-tpu"] = True
                    self.ui(self.t_status.config, text=f"상태: 활성화중 — {m_url.group(1)} (3중 큐 승자)", foreground=OK)
                    return
                time.sleep(20)
            self.ui(self.t_status.config, text="상태: RUNNING — 터널 URL 미확인", foreground=WAIT)

    def _terminate_rent(self, alias: str):
        """End a losing rental so only the first-connected one stays up."""
        if alias == "kaggle-qwen4":
            out = run_cli(KAGGLE_EXE, ["kernels", "delete", self._kaggle_kernel(), "-y"], timeout=60)
            self.ui(self.k_status.config, text="상태: 종료 (3중 큐에서 제외)", foreground=OFF)
        elif alias == "kaggle-tpu":
            out = run_cli(KAGGLE_EXE, ["kernels", "delete", self._tpu_kernel(), "-y"], timeout=60)
            self.ui(self.t_status.config, text="상태: 종료 (3중 큐에서 제외)", foreground=OFF)
        elif alias == "colab-inkling":
            out = run_cli(COLAB_EXE, ["delete", "-s", "strata-t4"], timeout=60)
            self.ui(self.c_status.config, text="상태: 종료 (3중 큐에서 제외)", foreground=OFF)
        else:
            return
        self._known_ok[alias] = False
        self.log(f"3중 큐 제외 종료: {alias} — {out.strip().splitlines()[-1] if out.strip() else ''}")

    def _on_close(self):
        self.gateway_stop()
        self.ds_stop()
        self.destroy()


def make_desktop_shortcut():
    """Create/refresh the Desktop .lnk pointing at pythonw.exe pool_dashboard.py."""
    desktop = Path.home() / "Desktop"
    lnk = desktop / "AI 풀 컨트롤.lnk"
    launcher = PYW if PYW.exists() else PY
    ps1 = BASE / "pool-dashboard-shortcut.ps1"
    q, s = chr(34), chr(39)  # double / single quote for PowerShell
    lines = [
        "$WshShell = New-Object -ComObject WScript.Shell",
        f"$Shortcut = $WshShell.CreateShortcut({q}{lnk}{q})",
        f"$Shortcut.TargetPath = {q}{launcher}{q}",
        f"$Shortcut.Arguments = {s}{q}{BASE / 'pool_dashboard.py'}{q}{s}",
        f"$Shortcut.WorkingDirectory = {q}{BASE}{q}",
        f"$Shortcut.Description = {q}AI Pool Control - pool_gateway dashboard{q}",
        "$Shortcut.Save()",
    ]
    ps1.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")  # BOM so PowerShell reads Korean paths correctly
    subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1)],
                   capture_output=True, timeout=30)
    return lnk


if __name__ == "__main__":
    Dashboard().mainloop()
