#!/usr/bin/env python3
"""Button-style launcher for the free API sources (priority 1-6).

One button per method. Clicking a button connects that way (probe / push /
launch), and only one stays active — the previous one is released
automatically. Local engines are stopped by port PID; Kaggle/Colab sessions
keep running but the ACTIVE indicator moves (delete/stop them from their
sections in free_api_hub.py).

Run:  .\\.venv\\Scripts\\python.exe api_buttons.py   (or api-buttons.lnk on the Desktop)
"""

import json
import subprocess
import threading
import time
import urllib.parse
import webbrowser
from pathlib import Path
import tkinter as tk
from tkinter import ttk

import free_api_hub as hub
import setup_gemini_provider as gem

BASE = Path(__file__).resolve().parent

# (section, [(key, label, sublabel, kind, payload), ...])
# kind: gemini | exaone | kaggle | colab | deepseek-web | deepseek-api | local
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


class Buttons(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Free API 런처 — 버튼을 누르면 바로 연결합니다")
        self.geometry("980x900")
        self.minsize(880, 720)
        self.active_key = None
        self.busy = False
        self.local_port = None
        self.buttons = {}  # key -> tk.Button
        self._build()
        self.refresh_ram()

    # -- layout ---------------------------------------------------------
    def _build(self):
        head = ttk.Frame(self, padding=(10, 10, 10, 4))
        head.pack(fill=tk.X)
        ttk.Label(head, text="Free API 런처", font=("", 16, "bold")).pack(anchor="w")
        ttk.Label(head, text="버튼을 누르면 바로 로드합니다. 한 번에 하나만 — 다른 버튼은 자동으로 풀립니다.",
                  foreground="#555").pack(anchor="w")
        self._section("1 · Gemini (무료)", [(f"g-{a}", f"{a} · {mid}", "ctx 1,048,576", "gemini", (a, mid))
                                           for a, mid in hub.GEMINI_MODELS])
        self._section("2 · EXAONE (무료)",
                      [("e-k-exaone", "k-exaone_v2.5 · EXAONE", "ctx 524,288", "exaone", hub.EXAONE_MODEL)])
        self._section("3 · Kaggle (무료 GPU)",
                      [(f"k-{slug.split('/')[-1]}", f"{label} · {fam}", f"{mdl} · ctx 262,144", "kaggle", (slug, fam, mdl))
                       for slug, label, fam, mdl in hub.KAGGLE_KERNELS])
        self._section("4 · Colab (무료 GPU)",
                      [(f"c-{fam}-{mdl}", f"{fam} · {mdl}", "ctx 262,144 · T4", "colab", (fam, mdl))
                       for fam, mdl in COLAB_MODELS])
        self._section("5 · DeepSeek",
                      [("d-web", "웹 채팅 열기", "chat.deepseek.com", "deepseek-web", None),
                       ("d-chat", "deepseek-chat · API", "ctx 131,072", "deepseek-api", "deepseek-chat"),
                       ("d-reasoner", "deepseek-reasoner · API", "ctx 131,072", "deepseek-api", "deepseek-reasoner")])
        self._section("6 · 로컬 AI", self._local_specs())
        # footer (screenshot style)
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
        ttk.Label(foot, wraplength=940, foreground="#777",
                  text="버튼 값은 측정 시점의 컨텍스트(ctx)와 프리필 / 디코드(t/s)이며 실제 환경·플랫폼·메모리 상태에 따라 달라질 수 있습니다. "
                       "무료 등급은 연결이 끊기면 다음 모델로 전환하세요. 최대 컨텍스트는 컨텍스트를 크게 쓰는 대신 가속을 끕니다. "
                       "설정이 같은 모델은 버튼 하나로 통합됩니다. 모델·설정 변경은 자동으로 서버를 재시작해 적용됩니다.").pack(anchor="w", pady=(8, 0))

    def _local_specs(self):
        providers, _ = hub.load_providers()
        specs = []
        for name, p in providers.items():
            base = p.get("baseURL") or ""
            if not base.startswith(("http://127.0.0.1", "http://localhost")):
                continue
            alias = next(iter(p.get("models") or {}), name)
            specs.append((f"l-{name}", f"{name} · {alias}", base, "local", (name, p)))
        return specs

    def _section(self, title, specs):
        frame = ttk.LabelFrame(self, text=title, padding=6)
        frame.pack(fill=tk.X, padx=10, pady=4)
        for i, (key, label, sub, kind, payload) in enumerate(specs):
            btn = tk.Button(
                frame, text=f"{label}\n{sub}",
                width=46, height=3, anchor="w", justify="left",
                relief="flat", bg="#f3f4f6", fg="#111",
                font=("", 10),
                command=lambda k=key, kk=kind, pp=payload: self.on_click(k, kk, pp),
            )
            btn.grid(row=i // 2, column=i % 2, sticky="ew", padx=4, pady=3)
            self.buttons[key] = btn
        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)

    def refresh_ram(self):
        v = free_ram_gb()
        self.ram_label.config(text=f"여유 RAM: {v:.1f} GB" if v is not None else "여유 RAM: 미확인")
        self.after(30000, self.refresh_ram)

    # -- activation -----------------------------------------------------
    def set_active(self, key, text):
        for k, b in self.buttons.items():
            b.configure(bg="#1f2937" if k == key else "#f3f4f6",
                        fg="#ffffff" if k == key else "#111")
        self.active_key = key
        self.sel_label.config(text=f"선택: {text}")

    def set_button_text(self, key, line1, line2):
        if key in self.buttons:
            self.buttons[key].config(text=f"{line1}\n{line2}")

    def on_click(self, key, kind, payload):
        if self.busy:
            return
        self.busy = True
        threading.Thread(target=self._run, args=(key, kind, payload), daemon=True).start()

    def _run(self, key, kind, payload):
        try:
            if kind == "gemini":
                self._do_gemini(key, payload)
            elif kind == "exaone":
                self._do_exaone(key)
            elif kind == "kaggle":
                self._do_kaggle(key, payload)
            elif kind == "colab":
                self._do_colab(key, payload)
            elif kind == "deepseek-web":
                webbrowser.open(hub.DEEPSEEK_WEB)
                self.set_active(key, "DeepSeek 웹 채팅")
                self.srv_label.config(text=f"서버: 웹 채팅 열림 — {hub.DEEPSEEK_WEB}")
            elif kind == "deepseek-api":
                self._do_deepseek_api(key, payload)
            elif kind == "local":
                self._do_local(key, payload)
        finally:
            self.busy = False

    def _do_gemini(self, key, payload):
        alias, model_id = payload
        ok, info = hub.probe_chat(hub.GEMINI_BASE, hub.read_key("gemini"), model_id)
        if ok:
            cfg = gem.load_config()
            gem.ensure_provider(cfg)
            cfg["model"] = f"gemini/{alias}"
            gem.save_config(cfg)
            self.set_active(key, f"Gemini {model_id}")
            self.srv_label.config(text=f"서버: Gemini 연결됨 — {model_id} ({info})")
            self.set_button_text(key, f"{alias} · {model_id}", f"ctx 1,048,576 · OK ({info})")
        else:
            self.set_button_text(key, f"{alias} · {model_id}", f"ctx 1,048,576 · FAIL ({info})")
            self.srv_label.config(text=f"서버: Gemini 실패 — {info} (다음 모델 버튼을 누르세요)")

    def _do_exaone(self, key):
        alias, model_id = hub.EXAONE_MODEL
        ok, info = hub.probe_chat(hub.EXAONE_BASE, hub.read_key("exaone"), model_id)
        if ok:
            self.set_active(key, f"EXAONE {model_id}")
            self.srv_label.config(text=f"서버: EXAONE 연결됨 — {model_id} ({info})")
            self.set_button_text(key, f"{model_id} · EXAONE", f"ctx 524,288 · OK ({info})")
        else:
            self.set_button_text(key, f"{model_id} · EXAONE", f"ctx 524,288 · FAIL ({info})")
            self.srv_label.config(text=f"서버: EXAONE 실패 — {info} (키를 확인하세요)")

    def _do_kaggle(self, key, payload):
        slug, label, fam, mdl = payload
        self.set_button_text(key, f"{label} · {fam}", "상태 확인 중…")
        out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "status", slug], timeout=60)
        if "RUNNING" not in out and "QUEUED" not in out:
            self.set_button_text(key, f"{label} · {fam}", "푸시 중…")
            hub.run_cli(hub.KAGGLE_EXE, ["kernels", "push", "-p", "serve-strata",
                                         "--accelerator", "NvidiaTeslaT4"], timeout=180)
        # wait RUNNING (up to 60 min)
        end = time.time() + 60 * 60
        while time.time() < end:
            out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "status", slug], timeout=60)
            if "QUEUED" in out:
                self.set_button_text(key, f"{label} · {fam}", "⏳ 대기 중 (QUEUED) — 쿼터 소모 없음")
            elif "RUNNING" in out:
                break
            time.sleep(15)
        else:
            self.set_button_text(key, f"{label} · {fam}", "⏳ 아직 QUEUED — 나중에 다시 누르세요")
            self.srv_label.config(text="서버: Kaggle 대기 중 (QUEUED)")
            return
        self.set_button_text(key, f"{label} · {fam}", "RUNNING — URL/키 확인 중…")
        end = time.time() + 30 * 60
        while time.time() < end:
            out = hub.run_cli(hub.KAGGLE_EXE, ["kernels", "logs", slug], timeout=90)
            m_url = __import__("re").search(r"PUBLIC_URL=(https://\S+)", out)
            m_key = __import__("re").search(r"API_KEY=(sk-strata-\S+)", out)
            if m_url and m_key:
                subprocess.run([str(BASE / ".venv" / "Scripts" / "python.exe"),
                                "update_opencode_provider.py", m_url.group(1), m_key.group(1),
                                "qwen4-35b-a3b-gsq-rco-iq2_s"],
                               cwd=str(BASE), capture_output=True, timeout=120)
                self.set_active(key, f"Kaggle {label}")
                self.srv_label.config(text=f"서버: Kaggle 연결됨 — {m_url.group(1)}")
                self.set_button_text(key, f"{label} · {fam}", f"{mdl} · ctx 262,144 · ✅ 접속됨")
                return
            time.sleep(20)
        self.set_button_text(key, f"{label} · {fam}", "RUNNING — 로그에서 URL/키 미확인")
        self.srv_label.config(text="서버: Kaggle RUNNING (URL/키 대기)")

    def _do_colab(self, key, payload):
        fam, mdl = payload
        self.set_button_text(key, f"{fam} · {mdl}", "세션 확인 중…")
        out = hub.run_cli(hub.COLAB_EXE, ["sessions"], timeout=60)
        if "strata-t4" not in out:
            self.set_button_text(key, f"{fam} · {mdl}", "T4 세션 생성 중…")
            hub.run_cli(hub.COLAB_EXE, ["new", "-s", "strata-t4", "--gpu", "T4"], timeout=180)
        hub.run_cli(hub.COLAB_EXE, ["upload", "-s", "strata-t4",
                                    "serve-strata-colab/serve_strata_colab.py",
                                    "/content/serve_strata_colab.py"], timeout=120)
        hub.run_cli(hub.COLAB_EXE, ["exec", "-s", "strata-t4", "-f",
                                    "serve-strata-colab/colab_launch_server.py"], timeout=120)
        self.set_button_text(key, f"{fam} · {mdl}", "서버 시작 중… (최대 15분)")
        end = time.time() + 15 * 60
        while time.time() < end:
            out = hub.run_cli(hub.COLAB_EXE, ["exec", "-s", "strata-t4", "-f",
                                              "serve-strata-colab/colab_poll.py"], timeout=120)
            m_url = __import__("re").search(r"PUBLIC_URL=(https://\S+)", out)
            m_key = __import__("re").search(r"API_KEY=(sk-strata-\S+)", out)
            if m_url and m_key:
                subprocess.run([str(BASE / ".venv" / "Scripts" / "python.exe"),
                                "serve-strata-colab/update_opencode_colab.py", m_url.group(1),
                                m_key.group(1), "inkling-2-mini-sq-10"],
                               cwd=str(BASE), capture_output=True, timeout=120)
                self.set_active(key, f"Colab {fam} {mdl}")
                self.srv_label.config(text=f"서버: Colab 연결됨 — {m_url.group(1)}")
                self.set_button_text(key, f"{fam} · {mdl}", f"ctx 262,144 · ✅ 접속됨")
                return
            time.sleep(15)
        self.set_button_text(key, f"{fam} · {mdl}", "서버 시작 중… (타임아웃)")
        self.srv_label.config(text="서버: Colab 시작 타임아웃 — 다시 누르세요")

    def _do_deepseek_api(self, key, model_id):
        ok, info = hub.probe_chat(hub.DEEPSEEK_BASE, hub.read_key("deepseek"), model_id)
        if ok:
            self.set_active(key, f"DeepSeek API {model_id}")
            self.srv_label.config(text=f"서버: DeepSeek API 연결됨 — {model_id} ({info})")
            self.set_button_text(key, f"{model_id} · API", f"ctx 131,072 · OK ({info})")
        else:
            self.set_button_text(key, f"{model_id} · API", f"ctx 131,072 · FAIL ({info})")
            self.srv_label.config(text=f"서버: DeepSeek API 실패 — {info} (키 확인)")

    def _do_local(self, key, payload):
        name, p = payload
        try:
            port = urllib.parse.urlparse(p["baseURL"]).port or 8080
        except Exception:
            port = 8080
        # release the previous local engine on its port first
        if self.local_port and self.local_port != port:
            hub.run_cli("powershell.exe", ["-NoProfile", "-Command",
                                           f"Get-NetTCPConnection -LocalPort {self.local_port} -State Listen -ErrorAction SilentlyContinue | ForEach-Object {{ Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }}"],
                        timeout=30)
        alias = next(iter(p.get("models") or {}), name)
        family = alias if alias in hub.STRATA_FAMILIES else "qwen4-35b-a3b"
        model = hub.STRATA_FAMILIES[family][0]
        engine = name.replace(" ", "-").replace("(", "").replace(")", "")
        d = BASE / "launchers"
        d.mkdir(parents=True, exist_ok=True)
        ps1 = d / f"launch-{engine}.ps1"
        ps1.write_text(hub.launcher_ps1(engine, port, hub.local_launch_command(family, model, port),
                                        f"http://127.0.0.1:{port}/v1/models"), encoding="utf-8")
        subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1)],
                         cwd=str(d), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.local_port = port
        self.set_button_text(key, f"{name} · {alias}", "서버 시작 중…")
        base, keyv = p["baseURL"], hub.resolve_key(p.get("apiKey", ""))
        for _ in range(30):
            time.sleep(4)
            ok, info = hub.probe_models(base, keyv)
            if ok:
                self.set_active(key, f"Local {name}")
                self.srv_label.config(text=f"서버: 로컬 엔진 연결됨 — {name} ({base})")
                self.set_button_text(key, f"{name} · {alias}", f"{base} · ✅ 접속됨")
                return
        self.set_button_text(key, f"{name} · {alias}", f"{base} · 시작 타임아웃")
        self.srv_label.config(text=f"서버: 로컬 엔진 시작 타임아웃 — {base}")

    def stop_all(self):
        if self.local_port:
            hub.run_cli("powershell.exe", ["-NoProfile", "-Command",
                                           f"Get-NetTCPConnection -LocalPort {self.local_port} -State Listen -ErrorAction SilentlyContinue | ForEach-Object {{ Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }}"],
                        timeout=30)
        self.local_port = None
        self.active_key = None
        for b in self.buttons.values():
            b.configure(bg="#f3f4f6", fg="#111")
        self.sel_label.config(text="선택: 없음")
        self.srv_label.config(text="서버: 중지됨 — 버튼을 누르면 해당 방식으로 연결됩니다")


if __name__ == "__main__":
    Buttons().mainloop()
