#!/usr/bin/env python3
"""Button-style launcher for the free API sources (priority 1-6).

Each source is a name row with action buttons; clicking the name expands a
detail panel (connection info, key, model selection, tests, save) below it,
like the Gemini panel in the reference screenshots. Clicking a model / connect
button activates that way; only one stays active.

Run:  .\\.venv\\Scripts\\python.exe api_buttons.py   (or api-buttons.lnk on the Desktop)
"""

import json
import re
import shutil
import subprocess
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk

import free_api_hub as hub
import setup_gemini_provider as gem

BASE = Path(__file__).resolve().parent

GEMINI_KEY_URL = "https://aistudio.google.com/app/api-keys"
EXAONE_DOC_URL = "https://docs.exaone.ai/ko/docs/overview"

COLAB_MODELS = [
    ("inkling-2-mini", "SQ-10"),
    ("inkling-2-mini", "SQ-15"),
    ("qwen4-35b-a3b", "GSQ-RCO-IQ2_S"),
]


def free_ram_gb():
    try:
        import ctypes
        class MEMEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        m = MEMEX()
        m.dwLength = ctypes.sizeof(MEMEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return m.ullAvailPhys / 1024 ** 3
    except Exception:
        return None


def kernel_src_dir():
    """serve_strata.py source: local work tree first, then the GitHub layout."""
    for cand in (BASE / "serve-strata", BASE.parent / "kernels" / "kaggle-strata-qwen4",
                 BASE / "kernels" / "kaggle-strata-qwen4"):
        if (cand / "serve_strata.py").exists():
            return cand
    return BASE / "serve-strata"


def colab_dir():
    """Colab runner dir: local work tree first, then the GitHub layout (colab/)."""
    for cand in (BASE / "serve-strata-colab", BASE.parent / "colab", BASE / "colab"):
        if (cand / "serve_strata_colab.py").exists():
            return cand
    return BASE / "serve-strata-colab"


def build_kernel_dir(family, model, base_dir):
    """Copy serve-strata into a temp kernel dir with family/model defaults set."""
    src = kernel_src_dir()
    slug = f"kaggle-strata-{family}"
    dst = Path(base_dir) / slug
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
        "id": f"your-kaggle-username/{slug}", "title": slug, "code_file": "serve_strata.py",
        "language": "python", "kernel_type": "script", "is_private": True,
        "enable_gpu": True, "enable_internet": True,
        "machine_shape": "NvidiaTeslaT4",
        "dataset_sources": [], "kernel_sources": [], "competition_sources": [],
        "model_sources": [],
    }, indent=2), encoding="utf-8")
    return dst


def colab_launch_script(family, model, port="8081"):
    """Variant of colab_launch_server.py with family/model baked in."""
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


class Buttons(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Free API 런처 — 버튼을 누르면 바로 연결합니다")
        self.geometry("1280x940")
        self.minsize(1120, 800)
        self.active_key = None
        self.busy = False
        self.local_port = None
        self.colab_first_seen = None
        self.buttons = {}
        self.panels = {}
        self._build()
        self.refresh_ram()

    # -- layout ---------------------------------------------------------
    def _build(self):
        head = ttk.Frame(self, padding=(10, 10, 10, 4))
        head.pack(fill=tk.X)
        ttk.Label(head, text="Free API 런처", font=("", 16, "bold")).pack(anchor="w")
        ttk.Label(head, text="버튼을 누르면 바로 로드합니다. 한 번에 하나만 — 다른 버튼은 자동으로 풀립니다.",
                  foreground="#555").pack(anchor="w")
        self._build_scroll()
        self._gemini()
        self._exaone()
        self._kaggle()
        self._colab()
        self._deepseek()
        self._local()
        foot = ttk.Frame(self, padding=(10, 6, 10, 10))
        foot.pack(fill=tk.X)
        self.sel_label = ttk.Label(foot, text="선택: 없음", font=("", 10, "bold"))
        self.sel_label.pack(anchor="w")
        self.srv_label = ttk.Label(foot, text="서버: 중지됨 — 버튼을 누르면 해당 방식으로 연결됩니다")
        self.srv_label.pack(anchor="w")
        self.ram_label = ttk.Label(foot, text="여유 RAM: —")
        self.ram_label.pack(anchor="w")
        bar = ttk.Frame(foot)
        bar.pack(fill=tk.X, pady=(8, 0))
        ttk.Button(bar, text="중지", command=self.stop_all).pack(side=tk.RIGHT, padx=(6, 0))
        ttk.Button(bar, text="닫기", command=self.destroy).pack(side=tk.RIGHT)
        ttk.Label(foot, wraplength=1240, foreground="#777",
                  text="버튼 값은 측정 시점의 컨텍스트(ctx)와 프리필 / 디코드(t/s)이며 실제 환경·플랫폼·메모리 상태에 따라 달라질 수 있습니다. "
                       "무료 등급은 연결이 끊기면 다음 모델로 전환하세요. 최대 컨텍스트는 컨텍스트를 크게 쓰는 대신 가속을 끕니다. "
                       "설정이 같은 모델은 버튼 하나로 통합됩니다. 모델·설정 변경은 자동으로 서버를 재시작해 적용됩니다.").pack(anchor="w", pady=(8, 0))

    def _build_scroll(self):
        outer = ttk.Frame(self, padding=8)
        outer.pack(fill=tk.BOTH, expand=True)
        self.canvas = tk.Canvas(outer, highlightthickness=0)
        sb = ttk.Scrollbar(outer, orient="vertical", command=self.canvas.yview)
        self.body = ttk.Frame(self.canvas, padding=4)
        self._body_win = self.canvas.create_window((0, 0), window=self.body, anchor="nw")
        self.body.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._body_win, width=e.width))
        self.canvas.configure(yscrollcommand=sb.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        sb.pack(side=tk.RIGHT, fill=tk.Y)

    def header_row(self, key, title, quick):
        """Name button (expand toggle) + quick action buttons, panel below.

        Both live inside the scrollable body so sections stack at the top,
        under the fixed title header, instead of being pushed to the bottom.
        """
        head = ttk.Frame(self.body, padding=(8, 6, 8, 4))
        head.pack(fill=tk.X)
        btn = ttk.Button(head, text=f"{title}  ▸", width=24, command=lambda: self.toggle(key))
        btn.pack(side=tk.LEFT)
        for label, cmd in quick:
            ttk.Button(head, text=label, command=cmd).pack(side=tk.LEFT, padx=(6, 0))
        panel = ttk.Frame(self.body, padding=(14, 2, 14, 10))
        panel.pack(fill=tk.X)
        panel.pack_forget()
        self.panels[key] = panel
        self.buttons[key] = btn
        return panel

    def toggle(self, key):
        panel = self.panels[key]
        if panel.winfo_manager():
            panel.pack_forget()
            self.buttons[key].config(text=self.buttons[key].cget("text").replace("▾", "▸"))
        else:
            panel.pack(fill=tk.X, after=self.buttons[key].master)
            self.buttons[key].config(text=self.buttons[key].cget("text").replace("▸", "▾"))
            self.after(10, lambda: self._scroll_to(panel))

    def _scroll_to(self, widget):
        """Scroll the canvas so the expanded panel is near the top."""
        try:
            widget.update_idletasks()
            body_h = max(self.body.winfo_height(), 1)
            frac = widget.winfo_y() / body_h
            self.canvas.yview_moveto(min(1.0, max(0.0, frac - 0.03)))
        except Exception:
            pass

    def thread(self, fn, *args):
        threading.Thread(target=fn, args=args, daemon=True).start()

    def copy(self, text, what="복사됨"):
        self.clipboard_clear()
        self.clipboard_append(text)
        self.srv_label.config(text=f"서버: {what} — {text[:60]}...")

    def set_active(self, key, text):
        self.active_key = key
        self.sel_label.config(text=f"선택: {text}")

    def refresh_ram(self):
        v = free_ram_gb()
        self.ram_label.config(text=f"여유 RAM: {v:.1f} GB" if v is not None else "여유 RAM: 미확인")
        self.after(30000, self.refresh_ram)

    # -- 1. Gemini ------------------------------------------------------
    def _gemini(self):
        p = self.header_row("gemini", "1 · 제미나이 (무료)", [
            ("연결 테스트", lambda: self.thread(self.gemini_test)),
            ("모델 연결 체크", lambda: self.thread(self.gemini_check)),
        ])
        # Row 0: key URL button + note
        ttk.Button(p, text=GEMINI_KEY_URL, command=lambda: webbrowser.open(GEMINI_KEY_URL)).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        ttk.Label(p, text="아래 주소를 눌러 키 발급 창으로 이동한 뒤, 발급받은 키를 API Key 칸에 넣고 [연결 테스트] → [저장] 하세요.",
                  wraplength=560, foreground="#555").grid(row=0, column=2, columnspan=4, sticky="w", padx=(8, 0), pady=(0, 4))
        # Row 1: API 주소 | 모델 | 모델 목록
        ttk.Label(p, text="API 주소:").grid(row=1, column=0, sticky="w", pady=3)
        self.g_base = ttk.Entry(p)
        self.g_base.insert(0, hub.GEMINI_BASE)
        self.g_base.grid(row=1, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Label(p, text="모델:").grid(row=1, column=2, sticky="w", pady=3)
        self.g_model = ttk.Entry(p)
        self.g_model.insert(0, "gemini-flash-lite-latest")
        self.g_model.grid(row=1, column=3, sticky="ew", padx=(4, 8), pady=3)
        ttk.Button(p, text="모델 목록", command=lambda: self.thread(self.gemini_list)).grid(row=1, column=4, sticky="w", pady=3)
        # Row 2: API Key | 저장 | 키 불러오기
        ttk.Label(p, text="API Key:").grid(row=2, column=0, sticky="w", pady=3)
        self.g_key = ttk.Entry(p, show="*")
        self.g_key.grid(row=2, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="저장", command=self.gemini_save).grid(row=2, column=2, sticky="w", pady=3)
        ttk.Button(p, text="키 불러오기", command=lambda: self._load_into("gemini", self.g_key)).grid(row=2, column=3, sticky="w", pady=3)
        p.columnconfigure(1, weight=1)
        p.columnconfigure(3, weight=1)
        ttk.Label(p, text="제미나이 무료 버전은 서버 용량이 남은 곳에 자동으로 배정하는 방식이라 연결이 안 될 때가 있습니다. "
                           "그럴 때는 [모델 연결 체크]로 지금 실제로 응답하는 모델을 확인하고 그 모델로 바꾸세요. "
                           "모델 연결 체크는 확인된 모델들을 하나씩 호출하므로 수 분 걸리고 무료 티어 호출량을 많이 씁니다. 잘 연결될 때는 누르지 마세요.",
                  wraplength=1240, foreground="#555").grid(row=3, column=0, columnspan=5, sticky="w", pady=(6, 2))
        self.g_model_btns = {}
        grid = ttk.Frame(p)
        grid.grid(row=4, column=0, columnspan=5, sticky="ew", pady=2)
        for i, (alias, mid) in enumerate(hub.GEMINI_MODELS):
            b = tk.Button(grid, text=f"models/{mid}", height=1, relief="flat",
                          bg="#f3f4f6", fg="#111", font=("", 10),
                          command=lambda m=mid: self._pick_model(self.g_model, m, "제미나이 모델 선택"))
            b.grid(row=i // 2, column=i % 2, sticky="ew", padx=3, pady=2)
            self.g_model_btns[mid] = b
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)
        self.g_status = ttk.Label(p, text="연결 미확인", foreground="#b45309")
        self.g_status.grid(row=5, column=0, columnspan=5, sticky="w", pady=(4, 0))

    def _pick_model(self, entry, model_id, what):
        entry.delete(0, "end")
        entry.insert(0, model_id)
        self.srv_label.config(text=f"서버: {what} — {model_id}")

    def _load_into(self, name, entry):
        v = hub.read_key(name)
        if not v:
            self.srv_label.config(text=f"서버: {name} 저장된 키가 없습니다.")
            return
        entry.delete(0, "end")
        entry.insert(0, v)
        self.srv_label.config(text=f"서버: {name} 키 불러옴 ({len(v)} chars)")

    def gemini_save(self):
        key = self.g_key.get().strip() or hub.read_key("gemini")
        if not key:
            self.g_status.config(text="저장 실패 — API Key를 입력하세요", foreground="#c0392b")
            return
        hub.write_key("gemini", key)
        cfg = gem.load_config()
        prov = gem.ensure_provider(cfg)
        base = self.g_base.get().strip()
        if base:
            prov["settings"]["baseURL"] = base.rstrip("/")
        mid = self.g_model.get().strip()
        if mid:
            prov.setdefault("models", {}).setdefault("gemini-flash-lite-latest", {})["modelID"] = mid
        gem.save_config(cfg)
        self.g_status.config(text=f"저장 완료 — 키 파일 + OpenCode 제공자 (model={mid or '?'})", foreground="#1a7f37")
        self.srv_label.config(text=f"서버: 제미나이 키 저장됨 ({len(key)} chars)")

    def gemini_test(self):
        key = self.g_key.get().strip() or hub.read_key("gemini")
        mid = self.g_model.get().strip() or "gemini-flash-lite-latest"
        if not key:
            self.g_status.config(text="연결 실패 — API Key가 없습니다", foreground="#c0392b")
            return
        ok, info = hub.probe_chat(self.g_base.get().strip() or hub.GEMINI_BASE, key, mid)
        self.g_status.config(text=f"연결 {'성공' if ok else '실패'} — {mid} ({info})",
                             foreground="#1a7f37" if ok else "#c0392b")
        if ok:
            self.set_active("gemini", f"Gemini {mid}")
            self.srv_label.config(text=f"서버: 제미나이 연결됨 — {mid} ({info})")

    def gemini_check(self):
        key = self.g_key.get().strip() or hub.read_key("gemini")
        if not key:
            self.g_status.config(text="모델 연결 체크 실패 — API Key가 없습니다", foreground="#c0392b")
            return
        self.g_status.config(text="모델 연결 체크 중… (모델별 RPM 한도에 맞춰 간격을 두고 호출)", foreground="#b45309")
        prev = None
        for alias, mid in hub.GEMINI_MODELS:
            if prev:
                rpm = (hub.GEMINI_LIMITS.get(prev) or (15, 0, 0))[0]
                time.sleep(60.0 / rpm * 1.1)  # stay under the previous model's RPM
            prev = mid
            ok, info = hub.probe_chat(hub.GEMINI_BASE, key, mid)
            b = self.g_model_btns.get(mid)
            if b:
                b.configure(bg="#d9ecd9" if ok else "#f6d9d9")
            if ok:
                self._pick_model(self.g_model, mid, "제미나이 모델 연결 체크")
                self.g_status.config(text=f"연결 성공 — {mid} ({info})", foreground="#1a7f37")
                self.set_active("gemini", f"Gemini {mid}")
                return
        self.g_status.config(text="연결 실패 — 확인된 모델 전부가 응답하지 않습니다", foreground="#c0392b")

    def gemini_list(self):
        key = self.g_key.get().strip() or hub.read_key("gemini")
        if not key:
            self.g_status.config(text="모델 목록 실패 — API Key가 없습니다", foreground="#c0392b")
            return
        status, data = hub.http_json("GET", (self.g_base.get().strip() or hub.GEMINI_BASE).rstrip("/") + "/models", key)
        ids = [d.get("id") for d in data.get("data") or []]
        if status == 200:
            self.g_status.config(text=f"모델 목록: HTTP {status} — 전체 {len(ids)}개 (응답 확인된 {len(hub.GEMINI_MODELS)}개만 체크 대상)",
                                 foreground="#1a7f37")
        else:
            self.g_status.config(text=f"모델 목록 실패: HTTP {status} {json.dumps(data)[:120]}", foreground="#c0392b")

    # -- 2. EXAONE ------------------------------------------------------
    def _exaone(self):
        p = self.header_row("exaone", "2 · 엑사원 (무료)", [
            ("연결 테스트", lambda: self.thread(self.exaone_test)),
            ("저장", self.exaone_save),
        ])
        ttk.Button(p, text=EXAONE_DOC_URL, command=lambda: webbrowser.open(EXAONE_DOC_URL)).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        ttk.Label(p, text="제공 모델은 딱 하나(k-exaone_v2.5)입니다. 키는 ~/.config/opencode/exaone.key에만 저장됩니다.",
                  wraplength=560, foreground="#555").grid(row=0, column=2, columnspan=3, sticky="w", padx=(8, 0), pady=(0, 4))
        ttk.Label(p, text="API 주소:").grid(row=1, column=0, sticky="w", pady=3)
        self.e_base = ttk.Entry(p)
        self.e_base.insert(0, hub.EXAONE_BASE)
        self.e_base.grid(row=1, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Label(p, text="모델:").grid(row=1, column=2, sticky="w", pady=3)
        self.e_model = ttk.Entry(p)
        self.e_model.insert(0, hub.EXAONE_MODEL[1])
        self.e_model.grid(row=1, column=3, sticky="ew", padx=(4, 8), pady=3)
        ttk.Label(p, text="API Key:").grid(row=2, column=0, sticky="w", pady=3)
        self.e_key = ttk.Entry(p, show="*")
        self.e_key.grid(row=2, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="키 불러오기", command=lambda: self._load_into("exaone", self.e_key)).grid(row=2, column=2, sticky="w", pady=3)
        p.columnconfigure(1, weight=1)
        p.columnconfigure(3, weight=1)
        self.e_status = ttk.Label(p, text="연결 미확인", foreground="#b45309")
        self.e_status.grid(row=3, column=0, columnspan=5, sticky="w", pady=(4, 0))

    def exaone_save(self):
        key = self.e_key.get().strip() or hub.read_key("exaone")
        if not key:
            self.e_status.config(text="저장 실패 — API Key를 입력하세요", foreground="#c0392b")
            return
        hub.write_key("exaone", key)
        self.e_status.config(text=f"저장 완료 — ~/.config/opencode/exaone.key ({len(key)} chars)", foreground="#1a7f37")

    def exaone_test(self):
        key = self.e_key.get().strip() or hub.read_key("exaone")
        mid = self.e_model.get().strip() or hub.EXAONE_MODEL[1]
        if not key:
            self.e_status.config(text="연결 실패 — API Key가 없습니다", foreground="#c0392b")
            return
        ok, info = hub.probe_chat(self.e_base.get().strip() or hub.EXAONE_BASE, key, mid)
        self.e_status.config(text=f"연결 {'성공' if ok else '실패'} — {mid} ({info})",
                             foreground="#1a7f37" if ok else "#c0392b")
        if ok:
            self.set_active("exaone", f"EXAONE {mid}")
            self.srv_label.config(text=f"서버: EXAONE 연결됨 — {mid} ({info})")

    # -- 3. Kaggle ------------------------------------------------------
    def _kaggle(self):
        p = self.header_row("kaggle", "3 · Kaggle (무료 GPU)", [
            ("연결 신청", lambda: self.thread(self.kaggle_apply)),
            ("상태 새로고침", lambda: self.thread(self.kaggle_refresh)),
        ])
        self.k_quota = ttk.Label(p, text="쿼터: —", foreground="#555")
        self.k_quota.grid(row=0, column=0, columnspan=5, sticky="w", pady=(0, 4))
        ttk.Label(p, text="커널:").grid(row=1, column=0, sticky="w", pady=3)
        self.k_kernel = ttk.Combobox(p, values=[k[0] for k in hub.KAGGLE_KERNELS], width=32, state="readonly")
        self.k_kernel.set(hub.KAGGLE_KERNELS[0][0])
        self.k_kernel.grid(row=1, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="쿼터 새로고침", command=lambda: self.thread(self.kaggle_quota)).grid(row=1, column=2, sticky="w", pady=3)
        ttk.Label(p, text="커널 URL:").grid(row=2, column=0, sticky="w", pady=3)
        self.k_url = ttk.Entry(p)
        self.k_url.grid(row=2, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="URL에서 커널 추출", command=self.kaggle_from_url).grid(row=2, column=2, sticky="w", pady=3)
        ttk.Label(p, text="엔진(family):").grid(row=3, column=0, sticky="w", pady=3)
        self.k_family = ttk.Combobox(p, values=list(hub.STRATA_FAMILIES), width=20, state="readonly")
        self.k_family.set("qwen4-35b-a3b")
        self.k_family.grid(row=3, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Label(p, text="모델:").grid(row=3, column=2, sticky="w", pady=3)
        self.k_model = ttk.Combobox(p, values=hub.STRATA_FAMILIES["qwen4-35b-a3b"], width=20, state="readonly")
        self.k_model.set("GSQ-RCO-IQ2_S")
        self.k_model.grid(row=3, column=3, sticky="ew", padx=(4, 8), pady=3)
        ttk.Button(p, text="엔진·모델 업로드", command=lambda: self.thread(self.kaggle_upload)).grid(row=3, column=4, sticky="w", pady=3)
        self.k_family.bind("<<ComboboxSelected>>", lambda e: self._sync_kaggle_model())
        ttk.Label(p, text="API 주소:").grid(row=4, column=0, sticky="w", pady=3)
        self.k_api_url = ttk.Entry(p)
        self.k_api_url.grid(row=4, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="복사", command=lambda: self.copy(self.k_api_url.get(), "Kaggle API 주소")).grid(row=4, column=2, sticky="w", pady=3)
        ttk.Label(p, text="API 키:").grid(row=5, column=0, sticky="w", pady=3)
        self.k_api_key = ttk.Entry(p, show="*")
        self.k_api_key.grid(row=5, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="보기/숨기기", command=lambda: self.k_api_key.config(show="" if self.k_api_key.cget("show") else "*")).grid(row=5, column=2, sticky="w", pady=3)
        ttk.Button(p, text="복사", command=lambda: self.copy(self.k_api_key.get(), "Kaggle API 키")).grid(row=5, column=3, sticky="w", pady=3)
        p.columnconfigure(1, weight=1)
        p.columnconfigure(3, weight=1)
        self.k_status = ttk.Label(p, text="연결 미확인", foreground="#b45309")
        self.k_status.grid(row=6, column=0, columnspan=5, sticky="w", pady=(4, 0))

    def _sync_kaggle_model(self):
        self.k_model["values"] = hub.STRATA_FAMILIES.get(self.k_family.get(), [])
        if self.k_model["values"]:
            self.k_model.set(self.k_model["values"][0])

    def kaggle_from_url(self):
        slug = hub.parse_kernel_url(self.k_url.get().strip())
        if slug:
            self.k_kernel.set(slug)
            self.srv_label.config(text=f"서버: Kaggle 커널 선택 — {slug}")
            self.thread(self.kaggle_refresh)
        else:
            self.srv_label.config(text="서버: Kaggle URL에서 커널을 찾지 못했습니다.")

    def kaggle_quota(self):
        out = hub.run_cli(hub.KAGGLE_EXE, ["quota"], timeout=60)
        m = re.search(r"GPU\s+([\d.]+h)\s+([\d.]+h)\s+([\d.]+h)\s+(\S+)", out)
        self.k_quota.config(text=(f"쿼터: GPU 사용 {m.group(1)} / 잔여 {m.group(2)} / 전체 {m.group(3)} (초기화: {m.group(4)})"
                                  if m else f"쿼터: {out.strip().splitlines()[-1] if out.strip() else '확인 실패'}"))

    def kaggle_refresh(self):
        kernel = self.k_kernel.get().strip()
        out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "status", kernel], timeout=60)
        first = next((ln for ln in out.splitlines() if "KernelWorkerStatus" in ln),
                     out.strip().splitlines()[0] if out.strip() else "")
        if "QUEUED" in first:
            self.k_status.config(text=f"⏳ 대기 중 — {first} (쿼터 소모 없음)", foreground="#b45309")
        elif "RUNNING" in first:
            self.k_status.config(text=f"✅ 접속됨 — {first}", foreground="#1a7f37")
            self.thread(self._kaggle_read_api)
        elif "COMPLETE" in first or "ERROR" in first:
            self.k_status.config(text=f"종료됨 — {first}", foreground="#c0392b")
        else:
            self.k_status.config(text=first or "상태 확인 실패", foreground="#b45309")

    def _kaggle_read_api(self):
        kernel = self.k_kernel.get().strip()
        out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "logs", kernel], timeout=90)
        m_url = re.search(r"PUBLIC_URL=(https://\S+)", out)
        m_key = re.search(r"API_KEY=(sk-strata-\S+)", out)
        if m_url and m_key:
            self.k_api_url.delete(0, "end"); self.k_api_url.insert(0, m_url.group(1) + "/v1")
            self.k_api_key.delete(0, "end"); self.k_api_key.insert(0, m_key.group(1))

    def kaggle_apply(self):
        kernel = self.k_kernel.get().strip()
        out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "status", kernel], timeout=60)
        if "RUNNING" not in out and "QUEUED" not in out:
            self.k_status.config(text="연결 신청 중 — 커널 푸시…", foreground="#b45309")
            hub.run_cli(hub.KAGGLE_EXE, ["kernels", "push", "-p", str(kernel_src_dir()),
                                         "--accelerator", "NvidiaTeslaT4"], timeout=180)
        end = time.time() + 60 * 60
        while time.time() < end:
            out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "status", kernel], timeout=60)
            if "QUEUED" in out:
                self.k_status.config(text="⏳ 대기 중 (QUEUED) — 쿼터 소모 없음", foreground="#b45309")
            elif "RUNNING" in out:
                break
            time.sleep(15)
        else:
            self.k_status.config(text="아직 QUEUED — 나중에 상태 새로고침으로 확인하세요", foreground="#b45309")
            return
        end = time.time() + 30 * 60
        while time.time() < end:
            self._kaggle_read_api()
            if self.k_api_key.get():
                subprocess.run([str(BASE / ".venv" / "Scripts" / "python.exe"),
                                "update_opencode_provider.py", self.k_api_url.get(),
                                self.k_api_key.get(), "qwen4-35b-a3b-gsq-rco-iq2_s"],
                               cwd=str(BASE), capture_output=True, timeout=120)
                self.set_active("kaggle", f"Kaggle {kernel}")
                self.k_status.config(text=f"✅ 접속됨 — {self.k_api_url.get()}", foreground="#1a7f37")
                return
            time.sleep(20)
        self.k_status.config(text="RUNNING — 로그에서 URL/키 미확인", foreground="#b45309")

    def kaggle_upload(self):
        fam, mdl = self.k_family.get(), self.k_model.get()
        dst = build_kernel_dir(fam, mdl, BASE / "kernel-push")
        self.k_status.config(text=f"업로드 중 — {dst.name} (family={fam}, model={mdl})…", foreground="#b45309")
        rc, out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "push", "-p", str(dst),
                                               "--accelerator", "NvidiaTeslaT4"], timeout=180)
        self.k_status.config(text=f"업로드 {'완료' if rc == 0 else '실패'} — {dst.name} ({out.strip().splitlines()[-1] if out.strip() else ''})",
                             foreground="#1a7f37" if rc == 0 else "#c0392b")
        self.k_kernel.set(f"your-kaggle-username/{dst.name}")
        self.thread(self.kaggle_refresh)

    # -- 4. Colab -------------------------------------------------------
    def _colab(self):
        p = self.header_row("colab", "4 · Colab (무료 GPU)", [
            ("연결 신청", lambda: self.thread(self.colab_apply)),
            ("상태 새로고침", lambda: self.thread(self.colab_refresh)),
        ])
        self.c_status = ttk.Label(p, text="연결 미확인", foreground="#b45309")
        self.c_status.grid(row=0, column=0, columnspan=5, sticky="w", pady=(0, 4))
        self.c_time = ttk.Label(p, text="세션 시간: —", foreground="#555")
        self.c_time.grid(row=1, column=0, columnspan=5, sticky="w", pady=(0, 4))
        ttk.Label(p, text="엔진(family):").grid(row=2, column=0, sticky="w", pady=3)
        self.c_family = ttk.Combobox(p, values=list(hub.STRATA_FAMILIES), width=20, state="readonly")
        self.c_family.set("inkling-2-mini")
        self.c_family.grid(row=2, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Label(p, text="모델:").grid(row=2, column=2, sticky="w", pady=3)
        self.c_model = ttk.Combobox(p, values=hub.STRATA_FAMILIES["inkling-2-mini"], width=20, state="readonly")
        self.c_model.set("SQ-10")
        self.c_model.grid(row=2, column=3, sticky="ew", padx=(4, 8), pady=3)
        ttk.Button(p, text="엔진·모델 업로드", command=lambda: self.thread(self.colab_upload)).grid(row=2, column=4, sticky="w", pady=3)
        self.c_family.bind("<<ComboboxSelected>>", lambda e: self._sync_colab_model())
        ttk.Label(p, text="API 주소:").grid(row=3, column=0, sticky="w", pady=3)
        self.c_api_url = ttk.Entry(p)
        self.c_api_url.grid(row=3, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="복사", command=lambda: self.copy(self.c_api_url.get(), "Colab API 주소")).grid(row=3, column=2, sticky="w", pady=3)
        ttk.Label(p, text="API 키:").grid(row=4, column=0, sticky="w", pady=3)
        self.c_api_key = ttk.Entry(p, show="*")
        self.c_api_key.grid(row=4, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Button(p, text="보기/숨기기", command=lambda: self.c_api_key.config(show="" if self.c_api_key.cget("show") else "*")).grid(row=4, column=2, sticky="w", pady=3)
        ttk.Button(p, text="복사", command=lambda: self.copy(self.c_api_key.get(), "Colab API 키")).grid(row=4, column=3, sticky="w", pady=3)
        p.columnconfigure(1, weight=1)
        p.columnconfigure(3, weight=1)

    def _sync_colab_model(self):
        self.c_model["values"] = hub.STRATA_FAMILIES.get(self.c_family.get(), [])
        if self.c_model["values"]:
            self.c_model.set(self.c_model["values"][0])

    def colab_refresh(self):
        out = hub.run_cli(hub.COLAB_EXE, ["sessions"], timeout=60)
        if "strata-t4" in out:
            now = time.time()
            if self.colab_first_seen is None:
                self.colab_first_seen = now
            elapsed = now - self.colab_first_seen
            remaining = max(0, 12 * 3600 - elapsed)
            self.c_status.config(text="✅ 접속됨 — Colab 세션 strata-t4", foreground="#1a7f37")
            self.c_time.config(text=f"세션 시간: 경과 {elapsed/3600:.2f}h / 남은 시간(로컬 추정, 최대 12h): {remaining/3600:.2f}h")
        else:
            self.colab_first_seen = None
            self.c_status.config(text="⏳ 대기 중 — 활성 세션 없음", foreground="#b45309")
            self.c_time.config(text="세션 시간: — (연결 신청으로 시작)")

    def colab_apply(self):
        self.c_status.config(text="연결 신청 중 — 세션 확인…", foreground="#b45309")
        out = hub.run_cli(hub.COLAB_EXE, ["sessions"], timeout=60)
        if "strata-t4" not in out:
            self.c_status.config(text="T4 세션 생성 중…", foreground="#b45309")
            hub.run_cli(hub.COLAB_EXE, ["new", "-s", "strata-t4", "--gpu", "T4"], timeout=180)
        hub.run_cli(hub.COLAB_EXE, ["upload", "-s", "strata-t4",
                                    str(colab_dir() / "serve_strata_colab.py"),
                                    "/content/serve_strata_colab.py"], timeout=120)
        hub.run_cli(hub.COLAB_EXE, ["exec", "-s", "strata-t4", "-f",
                                    str(colab_dir() / "colab_launch_server.py")], timeout=120)
        self.c_status.config(text="서버 시작 중… (최대 15분)", foreground="#b45309")
        end = time.time() + 15 * 60
        while time.time() < end:
            out = hub.run_cli(hub.COLAB_EXE, ["exec", "-s", "strata-t4", "-f",
                                              str(colab_dir() / "colab_poll.py")], timeout=120)
            m_url = re.search(r"PUBLIC_URL=(https://\S+)", out)
            m_key = re.search(r"API_KEY=(sk-strata-\S+)", out)
            if m_url and m_key:
                self.c_api_url.delete(0, "end"); self.c_api_url.insert(0, m_url.group(1) + "/v1")
                self.c_api_key.delete(0, "end"); self.c_api_key.insert(0, m_key.group(1))
                subprocess.run([str(BASE / ".venv" / "Scripts" / "python.exe"),
                                str(colab_dir() / "update_opencode_colab.py"), m_url.group(1),
                                m_key.group(1), "inkling-2-mini-sq-10"],
                               cwd=str(BASE), capture_output=True, timeout=120)
                self.set_active("colab", f"Colab {self.c_family.get()} {self.c_model.get()}")
                self.c_status.config(text=f"✅ 접속됨 — {m_url.group(1)}", foreground="#1a7f37")
                return
            time.sleep(15)
        self.c_status.config(text="서버 시작 타임아웃 — 상태 새로고침으로 확인하세요", foreground="#c0392b")

    def colab_upload(self):
        fam, mdl = self.c_family.get(), self.c_model.get()
        local = colab_dir() / f"colab_launch_{fam}.py"
        local.write_text(colab_launch_script(fam, mdl), encoding="utf-8", newline="")
        self.c_status.config(text=f"업로드 중 — {fam} / {mdl} (colab_launch_{fam}.py)…", foreground="#b45309")
        hub.run_cli(hub.COLAB_EXE, ["upload", "-s", "strata-t4",
                                    str(local),
                                    f"/content/colab_launch_{fam}.py"], timeout=120)
        out = hub.run_cli(hub.COLAB_EXE, ["exec", "-s", "strata-t4", "-f",
                                          str(local)], timeout=120)
        self.c_status.config(text=f"업로드 {'완료' if 'launched pid' in out else '확인 필요'} — {fam} / {mdl} ({out.strip().splitlines()[-1] if out.strip() else ''})",
                             foreground="#1a7f37" if "launched pid" in out else "#b45309")

    # -- 5. DeepSeek ----------------------------------------------------
    def _deepseek(self):
        p = self.header_row("deepseek", "5 · DeepSeek", [
            ("채팅 연결", lambda: webbrowser.open(hub.DEEPSEEK_WEB)),
            ("연결 테스트", lambda: self.thread(self.deepseek_test)),
        ])
        ttk.Label(p, text="모델 선택:").grid(row=0, column=0, sticky="w", pady=3)
        self.d_model = ttk.Combobox(p, values=[a for a, _ in hub.DEEPSEEK_MODELS], width=22, state="readonly")
        self.d_model.set("deepseek-chat")
        self.d_model.grid(row=0, column=1, sticky="ew", padx=(4, 10), pady=3)
        ttk.Label(p, text="API 키:").grid(row=0, column=2, sticky="w", pady=3)
        self.d_key = ttk.Entry(p, show="*")
        self.d_key.grid(row=0, column=3, sticky="ew", padx=(4, 8), pady=3)
        ttk.Button(p, text="저장", command=lambda: self._save_simple("deepseek", self.d_key, self.d_status)).grid(row=0, column=4, sticky="w", pady=3)
        ttk.Label(p, text="API 주소:").grid(row=1, column=0, sticky="w", pady=3)
        ttk.Label(p, text=f"{hub.DEEPSEEK_BASE}  (유료 키 필요 — 무료는 웹 채팅)", foreground="#555").grid(row=1, column=1, columnspan=2, sticky="w", padx=(4, 10), pady=3)
        ttk.Button(p, text="API 키 출력 (복사)", command=lambda: self.copy(self.d_key.get().strip() or hub.read_key("deepseek"), "DeepSeek API 키")).grid(row=1, column=3, sticky="w", pady=3)
        ttk.Button(p, text="웹 접속 확인", command=lambda: self.thread(self.deepseek_web_check)).grid(row=1, column=4, sticky="w", pady=3)
        p.columnconfigure(1, weight=1)
        p.columnconfigure(3, weight=1)
        note = tk.Text(p, height=5, wrap="word", font=("", 9))
        note.insert("1.0", hub.DEEPSEEK_NOTICE)
        note.configure(state="disabled")
        note.grid(row=2, column=0, columnspan=5, sticky="ew", pady=4)
        self.d_status = ttk.Label(p, text="연결 미확인", foreground="#b45309")
        self.d_status.grid(row=3, column=0, columnspan=5, sticky="w", pady=(4, 0))

    def _save_simple(self, name, entry, status):
        v = entry.get().strip()
        if not v:
            status.config(text="저장 실패 — API Key를 입력하세요", foreground="#c0392b")
            return
        hub.write_key(name, v)
        status.config(text=f"저장 완료 — ~/.config/opencode/{name}.key ({len(v)} chars)", foreground="#1a7f37")

    def deepseek_test(self):
        mid = dict(hub.DEEPSEEK_MODELS).get(self.d_model.get(), self.d_model.get())
        key = self.d_key.get().strip() or hub.read_key("deepseek")
        if not key:
            self.d_status.config(text="연결 실패 — API 키가 없습니다", foreground="#c0392b")
            return
        ok, info = hub.probe_chat(hub.DEEPSEEK_BASE, key, mid)
        self.d_status.config(text=f"연결 {'성공' if ok else '실패'} — {mid} ({info})",
                             foreground="#1a7f37" if ok else "#c0392b")
        if ok:
            self.set_active("deepseek", f"DeepSeek API {mid}")

    def deepseek_web_check(self):
        try:
            req = urllib.request.Request(hub.DEEPSEEK_WEB, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=15) as r:
                ok, info = r.status in (200, 301, 302, 303, 307), f"HTTP {r.status}"
        except Exception as e:  # noqa: BLE001
            ok, info = False, f"{type(e).__name__}: {e} (차단/네트워크 의심 — 안내문 참고)"
        self.d_status.config(text=f"웹 채팅 {hub.DEEPSEEK_WEB} — {'접속 가능' if ok else '접속 실패'} ({info})",
                             foreground="#1a7f37" if ok else "#c0392b")

    # -- 6. Local AI ----------------------------------------------------
    def _local(self):
        p = self.header_row("local", "6 · 로컬 AI (엔진 선택 · 모델 선택)", [
            ("중지", self.stop_local),
            ("상태 확인", lambda: self.thread(self.local_status)),
        ])
        providers, _ = hub.load_providers()
        self.l_engine = ttk.Combobox(p, values=[n for n, pp in providers.items()
                                                if (pp.get("baseURL") or "").startswith(("http://127.0.0.1", "http://localhost"))],
                                     width=28, state="readonly")
        if self.l_engine["values"]:
            self.l_engine.set(self.l_engine["values"][0])
        self.l_engine.grid(row=0, column=0, sticky="ew", padx=(0, 8), pady=3)
        ttk.Label(p, text="엔진 선택 → 모델 버튼을 누르면 로드합니다. 한 번에 하나만 — 다른 버튼은 자동으로 풀립니다.",
                  wraplength=760, foreground="#555").grid(row=0, column=1, columnspan=2, sticky="w", pady=3)
        p.columnconfigure(0, weight=1)
        self.l_grid_frame = ttk.Frame(p)
        self.l_grid_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=2)
        self.l_status = ttk.Label(p, text="모델 버튼을 누르면 로드합니다.", foreground="#555")
        self.l_status.grid(row=2, column=0, columnspan=3, sticky="w", pady=(4, 0))
        self.l_engine.bind("<<ComboboxSelected>>", lambda e: self._local_rebuild())
        self._local_rebuild()

    def _local_rebuild(self):
        for w in self.l_grid_frame.winfo_children():
            w.destroy()
        name = self.l_engine.get()
        providers, _ = hub.load_providers()
        p = providers.get(name)
        specs = []
        if p:
            for alias, mid in (p.get("models") or {}).items():
                specs.append((alias, mid))
        if not specs:
            specs = [(f, m) for f in hub.STRATA_FAMILIES for m in hub.STRATA_FAMILIES[f]]
        for i, (alias, mid) in enumerate(specs[:12]):
            btn = tk.Button(self.l_grid_frame, text=f"{alias}\n{mid} · ctx 262,144",
                            height=3, anchor="w", justify="left",
                            relief="flat", bg="#f3f4f6", fg="#111", font=("", 10),
                            command=lambda a=alias, m=mid: self.thread(self.local_load, a, m))
            btn.grid(row=i // 2, column=i % 2, sticky="ew", padx=4, pady=3)
            self.buttons[f"local-{name}-{alias}"] = btn
        self.l_grid_frame.columnconfigure(0, weight=1)
        self.l_grid_frame.columnconfigure(1, weight=1)

    def local_load(self, alias, mid):
        name = self.l_engine.get()
        providers, _ = hub.load_providers()
        p = providers.get(name)
        if not p:
            self.l_status.config(text=f"로컬 엔진 없음: {name}", foreground="#c0392b")
            return
        try:
            port = urllib.parse.urlparse(p["baseURL"]).port or 8080
        except Exception:
            port = 8080
        if self.local_port and self.local_port != port:
            hub.run_cli("powershell.exe", ["-NoProfile", "-Command",
                                           f"Get-NetTCPConnection -LocalPort {self.local_port} -State Listen -ErrorAction SilentlyContinue | ForEach-Object {{ Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }}"],
                        timeout=30)
        family = alias if alias in hub.STRATA_FAMILIES else "qwen4-35b-a3b"
        model = mid if mid in hub.STRATA_FAMILIES.get(family, []) else hub.STRATA_FAMILIES[family][0]
        engine = name.replace(" ", "-").replace("(", "").replace(")", "")
        d = BASE / "launchers"
        d.mkdir(parents=True, exist_ok=True)
        ps1 = d / f"launch-{engine}.ps1"
        ps1.write_text(hub.launcher_ps1(engine, port, hub.local_launch_command(family, model, port),
                                        f"http://127.0.0.1:{port}/v1/models"), encoding="utf-8")
        subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1)],
                         cwd=str(d), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.local_port = port
        self.l_status.config(text=f"서버 시작 중 — {name} / {alias} ({port})…", foreground="#b45309")
        base, key = p["baseURL"], hub.resolve_key(p.get("apiKey", ""))
        for _ in range(30):
            time.sleep(4)
            ok, info = hub.probe_models(base, key)
            if ok:
                self.set_active(f"local-{name}-{alias}", f"Local {name} / {alias}")
                self.l_status.config(text=f"서버: 로컬 엔진 연결됨 — {name} / {alias} ({base})", foreground="#1a7f37")
                return
        self.l_status.config(text=f"서버 시작 타임아웃 — {base} (launchers\\logs 확인)", foreground="#c0392b")

    def local_status(self):
        name = self.l_engine.get()
        providers, _ = hub.load_providers()
        p = providers.get(name)
        if not p:
            self.l_status.config(text=f"로컬 엔진 없음: {name}", foreground="#c0392b")
            return
        ok, info = hub.probe_models(p["baseURL"], hub.resolve_key(p.get("apiKey", "")))
        self.l_status.config(text=f"{name} {p['baseURL']} — {'✅ 응답' if ok else '❌ 응답 없음'} ({info})",
                             foreground="#1a7f37" if ok else "#c0392b")

    def stop_local(self):
        if self.local_port:
            hub.run_cli("powershell.exe", ["-NoProfile", "-Command",
                                           f"Get-NetTCPConnection -LocalPort {self.local_port} -State Listen -ErrorAction SilentlyContinue | ForEach-Object {{ Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }}"],
                        timeout=30)
        self.local_port = None
        self.l_status.config(text="서버: 중지됨 — 버튼을 누르면 해당 모델이 로드됩니다", foreground="#b45309")

    # -- stop all -------------------------------------------------------
    def stop_all(self):
        self.stop_local()
        self.active_key = None
        self.sel_label.config(text="선택: 없음")
        self.srv_label.config(text="서버: 중지됨 — 버튼을 누르면 해당 방식으로 연결됩니다")


if __name__ == "__main__":
    Buttons().mainloop()
