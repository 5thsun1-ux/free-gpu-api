#!/usr/bin/env python3
"""Free API + Local AI installer (button GUI).

Pick any of the six categories (or all), then pick sub-items for Free API.
What can be automated is automated (venv, CLI installs, OpenCode install
attempt, ComfyUI clone, TTS venv). Everything else becomes a ready-made
task file in install-tasks\\ with a Korean prompt for OpenCode + DeepSeek,
plus run_with_deepseek.ps1 which opens OpenCode and loads the prompt.

DeepSeek web-chat API-bypass warning is shown on every install run.

Run:  .\\.venv\\Scripts\\python.exe installer.py   (or installer.lnk)
"""

import json
import os
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

BASE = Path(__file__).resolve().parent
REPO = BASE.parent / "kaggle-strata-opencode"  # when run from free-gpu-tool
if not (REPO / "tools").exists():
    REPO = BASE  # when run from the cloned repo (tools\\installer.py)

DEEPSEEK_WARNING = """DeepSeek 웹 채팅 API 우회 — 전용 계정 사용 안내

웹 채팅을 API처럼 우회 접속하는 방식은 차단될 수 있습니다.
차단되면 평소 쓰는 계정이 아니라, API 우회 전용으로 만든 계정으로 하세요.
전용 계정으로 하더라도 차단될 가능성이 있으니, API 키가 있다면
DeepSeek 공식 API를 우선 사용하세요.
"""

FREE_API_ITEMS = [
    ("gemini", "1 · Gemini (무료) — 키 발급 후 자동 연결"),
    ("exaone", "2 · EXAONE (무료) — 키 발급 후 연결"),
    ("kaggle", "3 · Kaggle (무료 GPU) — kaggle.json 필요"),
    ("colab", "4 · Colab (무료 GPU) — OAuth 필요"),
    ("deepseek", "5 · DeepSeek — 웹 채팅 / API 키 (전용 계정 주의)"),
]

CATEGORIES = [
    ("free_api", "1 · 무료 API", "Gemini / EXAONE / Kaggle / Colab / DeepSeek"),
    ("local_llm", "2 · 로컬 언어모델", "Basalt / Strata / llama.cpp (하드웨어별)"),
    ("local_image", "3 · 로컬 그림모델", "ComfyUI — Anima 1.1 / MOSS SFT"),
    ("local_video", "4 · 로컬 영상모델", "ComfyUI — Wan2.1-T2V-1.3B"),
    ("local_tts", "5 · 로컬 음성모델", "Qwen3-TTS 1.7B CustomVoice"),
    ("local_music", "6 · 로컬 음악모델", "ACE Music V1 Flash"),
    ("launcher", "7 · 원클릭 런처", "버튼 GUI (api_buttons) + 1→6 전체 실행 아이콘"),
]


def run(cmd, log, timeout=600):
    log(f"$ {' '.join(map(str, cmd))}")
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    try:
        r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True,
                           timeout=timeout, env=env)
        out = ((r.stdout or "") + (r.stderr or "")).strip()
        log(f"exit={r.returncode} {out.splitlines()[-1] if out else ''}")
        return r.returncode == 0, out
    except Exception as e:  # noqa: BLE001
        log(f"ERR {type(e).__name__}: {e}")
        return False, ""


def have(cmd):
    return shutil.which(cmd) is not None


def find_python():
    """A real Python interpreter (NOT sys.executable when frozen as .exe)."""
    for cmd in ("python", "python3", "py"):
        p = shutil.which(cmd)
        if p:
            try:
                r = subprocess.run([p, "-c", "import sys; print(sys.executable)"],
                                   capture_output=True, text=True, timeout=20)
                if r.returncode == 0 and r.stdout.strip():
                    return r.stdout.strip()
            except Exception:
                pass
    return ""


def make_venv(root, name):
    """Create root/<name> venv with a real interpreter; return its python or ''."""
    py = find_python()
    if not py:
        return ""
    venv = root / name
    exe = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not exe.exists():
        r = subprocess.run([py, "-m", "venv", str(venv)], capture_output=True,
                           text=True, timeout=300)
        if r.returncode != 0:
            return ""
    return str(exe)


class Installer(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("설치 프로그램 — 무료 API + 로컬 AI (선택 설치)")
        self.geometry("900x860")
        self.minsize(820, 700)
        self.vars = {}
        self.api_vars = {}
        self.busy = False
        self._build()

    def _build(self):
        head = ttk.Frame(self, padding=(12, 12, 12, 4))
        head.pack(fill=tk.X)
        ttk.Label(head, text="설치 프로그램", font=("", 16, "bold")).pack(anchor="w")
        ttk.Label(head, text="원하는 것만 골라 설치하세요. 자동화 가능한 것은 자동으로, 나머지는 OpenCode + DeepSeek용 작업 파일로 만듭니다.",
                  wraplength=860, foreground="#555").pack(anchor="w")
        bar = ttk.Frame(head)
        bar.pack(fill=tk.X, pady=(6, 0))
        ttk.Button(bar, text="전체 선택", command=lambda: self._set_all(True)).pack(side=tk.LEFT)
        ttk.Button(bar, text="전체 해제", command=lambda: self._set_all(False)).pack(side=tk.LEFT, padx=(6, 0))
        self.root_var = tk.StringVar(value=str(Path.home() / "AI"))
        self.row(bar, [ttk.Label(bar, text="설치 루트:"), ttk.Entry(bar, textvariable=self.root_var, width=40)])
        ttk.Separator(self).pack(fill=tk.X)
        # Categories
        for key, title, sub in CATEGORIES:
            v = tk.BooleanVar(value=False)
            self.vars[key] = v
            f = ttk.LabelFrame(self, text=f"{title}  —  {sub}", padding=6)
            f.pack(fill=tk.X, padx=12, pady=4)
            ttk.Checkbutton(f, text="설치", variable=v,
                            command=lambda k=key: self._toggle_sub(k)).pack(anchor="w")
            if key == "free_api":
                self.sub = ttk.Frame(f, padding=(20, 2, 0, 2))
                self.sub.pack(fill=tk.X)
                for ak, label in FREE_API_ITEMS:
                    av = tk.BooleanVar(value=False)
                    self.api_vars[ak] = av
                    ttk.Checkbutton(self.sub, text=label, variable=av).pack(anchor="w")
        ttk.Separator(self).pack(fill=tk.X)
        self.install_btn = ttk.Button(self, text="설치 시작", command=self.start)
        self.install_btn.pack(fill=tk.X, padx=12, pady=8)
        self.log_text = tk.Text(self, height=18, font=("Consolas", 9))
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))

    def row(self, parent, widgets):
        for w in widgets:
            w.pack(side=tk.LEFT, padx=(0, 6))

    def _set_all(self, on):
        for v in self.vars.values():
            v.set(on)
        for v in self.api_vars.values():
            v.set(on)
        self._toggle_sub("free_api")

    def _toggle_sub(self, key):
        if key == "free_api" and self.vars[key].get():
            self.sub.pack(fill=tk.X)

    def log(self, msg):
        self.log_text.insert("end", f"[{time.strftime('%H:%M:%S')}] {msg}\n")
        self.log_text.see("end")

    def start(self):
        if self.busy:
            return
        chosen = [k for k, v in self.vars.items() if v.get()]
        if not chosen:
            messagebox.showinfo("선택", "설치할 항목을 하나 이상 선택하세요.")
            return
        if self.api_vars.get("deepseek", tk.BooleanVar(value=False)).get():
            messagebox.showwarning("DeepSeek 전용 계정 안내", DEEPSEEK_WARNING)
        self.busy = True
        self.install_btn.configure(state="disabled")
        threading.Thread(target=self._install, args=(chosen,), daemon=True).start()

    # -- task files for OpenCode / DeepSeek ------------------------------
    def tasks_dir(self):
        # Next to the .py when possible; fall back to ~/Documents (exe in Downloads/Program Files may be read-only)
        for cand in (BASE / "install-tasks",
                     Path.home() / "Documents" / "free-ai-install-tasks"):
            try:
                cand.mkdir(parents=True, exist_ok=True)
                probe = cand / ".probe"
                probe.write_text("ok", encoding="utf-8")
                probe.unlink()
                return cand
            except Exception:
                continue
        return BASE / "install-tasks"

    def task(self, slug, title, prompt):
        p = self.tasks_dir() / f"{slug}.md"
        p.write_text(f"# {title}\n\n{prompt}\n", encoding="utf-8", newline="\n")
        self.log(f"작업 파일 생성: {p}")
        return p

    def write_deepseek_runner(self):
        ps1 = self.tasks_dir() / "run_with_deepseek.ps1"
        ps1.write_text(
            "# OpenCode + DeepSeek로 남은 설치 작업을 실행합니다.\n"
            "# 1) OpenCode가 없으면 먼저: npm install -g opencode-ai  (또는 winget install opencode)\n"
            "# 2) DeepSeek API 키가 있으면 ~/.config/opencode/deepseek.key 에 넣으세요.\n"
            "#    웹 채팅 우회는 전용 계정을 쓰세요 (차단 가능).\n"
            "$ErrorActionPreference = 'Continue'\n"
            "Set-Location -Path $PSScriptRoot\n"
            "$prompts = Get-ChildItem -Filter '*.md' | Where-Object { $_.Name -ne 'README.md' }\n"
            "foreach ($f in $prompts) {\n"
            "    Write-Host \"=== $($f.Name) ===\"\n"
            "    Get-Content $f.FullName -Encoding UTF8 | Set-Clipboard\n"
            "    Write-Host \"프롬프트가 클립보드에 복사됨. OpenCode에서 붙여넣어 실행하세요.\"\n"
            "}\n"
            "if (Get-Command opencode -ErrorAction SilentlyContinue) {\n"
            "    Start-Process opencode\n"
            "} else {\n"
            "    Write-Host 'opencode 명령이 없습니다. npm install -g opencode-ai 후 다시 실행하세요.'\n"
            "}\n", encoding="utf-8", newline="\r\n")
        self.log(f"OpenCode 실행기 생성: {ps1}")

    # -- install ---------------------------------------------------------
    def _install(self, chosen):
        try:
            root = Path(self.root_var.get().strip() or (Path.home() / "AI"))
            root.mkdir(parents=True, exist_ok=True)
            self.log(f"설치 루트: {root}")
            if not find_python():
                self.log("Python이 없습니다 — 자동 단계 불가. 작업 파일만 생성합니다.")
                self.task("00-python", "Python 설치",
                          "Python 3.11+를 https://www.python.org/downloads/ 에서 설치하고 "
                          "'Add python.exe to PATH'를 체크하세요. 그 뒤 설치 프로그램을 다시 실행하세요.")
            self._opencode()
            if "free_api" in chosen:
                self._free_api(root)
            if "local_llm" in chosen:
                self._local_llm(root)
            if "local_image" in chosen or "local_video" in chosen:
                self._comfyui(root)
            if "local_tts" in chosen:
                self._tts(root)
            if "local_music" in chosen:
                self._music(root)
            if "launcher" in chosen:
                self._launcher(root)
            self.write_deepseek_runner()
            self.log("=== 설치 단계 완료. install-tasks\\ 작업 파일로 OpenCode + DeepSeek에게 나머지를 시키세요. ===")
        finally:
            self.busy = False
            self.install_btn.configure(state="normal")

    def _opencode(self):
        if have("opencode"):
            self.log("OpenCode: 이미 설치됨")
            return
        if have("npm"):
            ok, _ = run(["npm", "install", "-g", "opencode-ai"], self.log, timeout=600)
            self.log("OpenCode: npm 설치 완료" if ok else "OpenCode: npm 설치 실패 — 작업 파일로 수동 설치")
        else:
            self.log("OpenCode: npm 없음 — 작업 파일로 수동 설치")
        if not have("opencode"):
            self.task("00-opencode", "OpenCode 설치",
                      "OpenCode를 설치하세요. Windows면 `npm install -g opencode-ai` (Node.js 필요) 또는 "
                      "공식 설치기(https://opencode.ai/docs)를 사용하고, `opencode --version`으로 확인한 뒤 결과를 보고하세요. "
                      "설치 후 `~/.config/opencode/opencode.json`이 있으면 백업하고, DeepSeek 제공자를 "
                      "`deepseek-chat`/`deepseek-reasoner`로 추가하세요. API 키 파일은 `~/.config/opencode/deepseek.key`입니다.")

    def _free_api(self, root):
        sel = [k for k, v in self.api_vars.items() if v.get()]
        if not sel:
            self.log("무료 API: 하위 항목이 선택되지 않음 — 전부 자동 연결은 하지 않음")
            return
        self._venv_kaggle(root)
        if "gemini" in sel:
            self._gemini()
        if "exaone" in sel:
            self.task("02-exaone", "EXAONE 키 발급·연결",
                      "EXAONE 무료 API 키를 발급받아 `~/.config/opencode/exaone.key`에 저장하고, "
                      "OpenCode 제공자 exaone의 `k-exaone_v2.5`를 `https://api.exaone.ai/v1`로 연결·검증하세요. "
                      "키 발급은 https://docs.exaone.ai 에서 사용자 본인이 직접 해야 합니다.")
        if "kaggle" in sel:
            self._kaggle()
        if "colab" in sel:
            self._colab(root)
        if "deepseek" in sel:
            self.task("06-deepseek", "DeepSeek 연결 (전용 계정 주의)",
                      DEEPSEEK_WARNING + "\n\nDeepSeek 공식 API 키가 있으면 `~/.config/opencode/deepseek.key`에 저장하고 "
                      "`deepseek-chat`/`deepseek-reasoner`를 검증하세요. 웹 채팅 우회는 전용 계정으로만, "
                      "차단되면 즉시 중단하고 보고하세요.")

    def _venv_kaggle(self, root):
        py = make_venv(root, ".venv-installer")
        if not py:
            self.log("venv 생성 실패 — Python이 있는지 확인하세요")
            return ""
        ok, _ = run([py, "-m", "pip", "install", "--upgrade", "pip", "kaggle"], self.log, timeout=600)
        self.log("kaggle CLI: 설치 완료" if ok else "kaggle CLI: 설치 실패")
        return py

    def _gemini_connect(self, key_file):
        """Wire the gemini provider into opencode.json (backup first). No helper script needed."""
        cfg_path = Path.home() / ".config" / "opencode" / "opencode.json"
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else {}
            if cfg_path.exists():
                bak = cfg_path.with_suffix(cfg_path.suffix + ".bak-installer-" + time.strftime("%Y%m%d-%H%M%S"))
                bak.write_bytes(cfg_path.read_bytes())
            prov = cfg.setdefault("providers", {}).setdefault("gemini", {})
            prov.setdefault("name", "Google Gemini (free, OpenAI-compatible)")
            prov.setdefault("package", "@opencode/ai/providers/openai-compatible")
            prov.setdefault("settings", {})["baseURL"] = "https://generativelanguage.googleapis.com/v1beta/openai"
            prov["settings"]["apiKey"] = "{file:" + str(key_file).replace(chr(92), "/") + "}"
            prov.setdefault("models", {}).setdefault("flash-lite", {})["modelID"] = "gemini-flash-lite-latest"
            cfg["model"] = "gemini/flash-lite"
            cfg_path.parent.mkdir(parents=True, exist_ok=True)
            cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
            self.log(f"Gemini: OpenCode 제공자 연결 완료 ({cfg_path})")
        except Exception as e:  # noqa: BLE001
            self.log(f"Gemini: 연결 실패 ({type(e).__name__}: {e}) — 작업 파일 생성")
            self._gemini_task()

    def _gemini(self):
        key = Path.home() / ".config" / "opencode" / "gemini.key"
        if key.exists() and key.read_text(encoding="utf-8").strip():
            self._gemini_connect(key)
        else:
            self._gemini_task()

    def _gemini_task(self):
        self.task("01-gemini", "Gemini 키 발급·연결",
                  "https://aistudio.google.com/app/api-keys 에서 Gemini API 키를 발급받아 "
                  "`~/.config/opencode/gemini.key`에 저장하고, OpenCode 제공자 gemini를 "
                  "`https://generativelanguage.googleapis.com/v1beta/openai` (기본 `gemini-flash-lite-latest`)로 연결·검증하세요. "
                  "키 발급은 사용자 본인이 직접 해야 합니다.")

    def _kaggle(self):
        if not (Path.home() / ".kaggle" / "kaggle.json").exists():
            self.task("03-kaggle", "Kaggle 자격증명·커널 푸시",
                      "Kaggle Settings → API에서 `kaggle.json`을 받아 `~/.kaggle/kaggle.json`에 넣고, "
                      "`kaggle kernels push -p kernels/kaggle-strata-qwen4 --accelerator NvidiaTeslaT4`로 "
                      "Qwen4-35B-A3B 256K 커널을 푸시한 뒤 RUNNING과 PUBLIC_URL/API_KEY를 확인해 OpenCode에 연결하세요. "
                      "토큰 다운로드는 사용자 본인이 직접 해야 합니다.")
            return
        self.log("Kaggle: kaggle.json 확인됨 — 커널 상태 확인")
        kaggle = root / ".venv-installer" / "Scripts" / "kaggle.exe"
        if kaggle.exists():
            run([str(kaggle), "kernels", "status", "your-kaggle-username/kaggle-strata-qwen4"], self.log, timeout=120)
        else:
            self.log("Kaggle: kaggle.exe 없음 — venv 단계 확인")

    def _colab(self, root):
        py = make_venv(root, ".venv-colab")
        if py:
            ok, _ = run([py, "-m", "pip", "install", "--upgrade", "pip", "google-colab-cli"], self.log, timeout=900)
            self.log("Colab CLI: 설치 완료" if ok else "Colab CLI: 설치 실패")
        colab = root / ".venv-colab" / "Scripts" / "colab.exe"
        if not colab.exists():
            self.task("04-colab", "Colab CLI OAuth·세션",
                      "google-colab-cli를 설치하고 `colab login` OAuth(원격 복사 붙여넣기)를 완료한 뒤, "
                      "`colab new -s strata-t4 --gpu T4`로 세션을 만들고 `colab/` 런너(Inkling-2-Mini SQ-10, 256K, 포트 8081)를 실행하세요. "
                      "OAuth는 사용자 본인이 직접 해야 합니다. 무료 등급 ToS: 노트북 UI 우회·원격 데스크톱·웹 서비스 제공 금지.")
            return
        ok, out = run([str(colab), "sessions"], self.log, timeout=120)
        self.log("Colab: 세션 확인 완료" if ok else "Colab: 세션 확인 실패")

    def _local_llm(self, root):
        gpu = "미확인"
        if have("nvidia-smi"):
            _, out = run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], self.log, timeout=30)
            gpu = out.strip().splitlines()[0] if out.strip() else gpu
        self.log(f"하드웨어 탐지: GPU={gpu}")
        (root / "llm").mkdir(exist_ok=True)
        self.task("05-local-llm", "로컬 언어모델 설치 (하드웨어별)",
                  f"감지된 GPU: {gpu}\n\n`local-ai/LOCAL_AI_AGENT_GUIDE.ko.md`를 먼저 읽고, GPU에 맞는 엔진 중 하나만 골라 설치하세요: "
                  "RTX 30/40/50 → Basalt 계열, Strata 계열 가능 → Strata/PolyStrata/4gbVramStrata, 그 외 → llama.cpp. "
                  "README의 공식 설치법만 따르고, 모델·설정 변경 시 서버를 재시작하세요. 설치 루트는 "
                  f"`{root}\\llm`입니다. 설치 후 `/v1/models`로 검증하고 OpenCode 로컬 제공자를 추가하세요.")

    def _comfyui(self, root):
        dest = root / "ComfyUI"
        if dest.exists():
            self.log("ComfyUI: 이미 존재")
        elif have("git"):
            ok, _ = run(["git", "clone", "https://github.com/comfyanonymous/ComfyUI.git", str(dest)], self.log, timeout=900)
            self.log("ComfyUI: 클론 완료" if ok else "ComfyUI: 클론 실패")
        else:
            self.log("ComfyUI: git 없음 — 작업 파일로 설치")
        if "local_image" in [k for k, v in self.vars.items() if v.get()]:
            self.task("07-image", "그림 공방 모델 설치",
                      "`universal-guides/image-studio.md`를 따라 ComfyUI에 Anima 1.1 / MOSS SFT 모델과 LoRA를 "
                      f"다운로드하고 `{root}\\ComfyUI`에서 실행해 그림 1장 생성을 검증하세요. 모델 다운로드·GPU별 "
                      "PyTorch(ROCm/CUDA) 선택은 사용자 환경에 맞게 확인하세요.")
        if "local_video" in [k for k, v in self.vars.items() if v.get()]:
            self.task("08-video", "영상 공방 모델 설치",
                      "`universal-guides/video-studio.md`를 따라 Wan2.1-T2V-1.3B + umt5-xxl fp8 + Wan VAE를 "
                      f"다운로드하고 `{root}\\ComfyUI`에서 3초 영상 1개를 생성해 검증하세요.")

    def _tts(self, root):
        py = make_venv(root, "tts-venv")
        if not py:
            self.task("09-tts", "TTS 설치", "`universal-guides/tts.md`를 따라 Qwen3-TTS 1.7B CustomVoice를 설치하고 음성 1개를 생성해 검증하세요.")
            return
        ok, _ = run([py, "-m", "pip", "install", "--upgrade", "pip", "qwen-tts"], self.log, timeout=900)
        self.log("TTS: qwen-tts 설치 완료" if ok else "TTS: qwen-tts 설치 실패 — 작업 파일 생성")
        if not ok:
            self.task("09-tts", "TTS 설치", "`universal-guides/tts.md`를 따라 Qwen3-TTS 1.7B CustomVoice를 설치하고 음성 1개를 생성해 검증하세요.")
        else:
            self.task("09-tts", "TTS 모델 다운로드·검증",
                      "`universal-guides/tts.md`를 따라 Qwen3-TTS 1.7B CustomVoice 모델을 다운로드하고 "
                      "음성 1개를 생성해 검증하세요.")

    def _launcher(self, root):
        """One-click launcher: desktop icons for the button GUI and 1->6 run-all."""
        api = BASE / "api_buttons.py"
        launch_all = BASE / "launch_all.py"
        pyw = find_python()
        if api.exists() and pyw:
            ps1 = root / "launch-all.ps1"
            ps1.write_text(
                "# Launch all six sources in priority order (Gemini -> EXAONE -> Kaggle -> Colab -> DeepSeek -> Local)\n"
                f'& "{pyw}" "{launch_all if launch_all.exists() else api}"\n'
                "Read-Host \"Done. Press any key to close...\"\n", encoding="utf-8", newline="\r\n")
            try:
                import subprocess as _sp
                _sp.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command",
                         f"$s=New-Object -ComObject WScript.Shell; $l=$s.CreateShortcut('$env:USERPROFILE\\Desktop\\launch-all.lnk'); "
                         f"$l.TargetPath='powershell.exe'; $l.Arguments='-NoProfile -ExecutionPolicy Bypass -File \"{ps1}\"'; "
                         f"$l.WorkingDirectory='{root}'; $l.Save()"], capture_output=True, timeout=60)
                self.log(f"원클릭 런처: 바탕화면 launch-all.lnk 생성 ({ps1})")
            except Exception as e:  # noqa: BLE001
                self.log(f"원클릭 런처 아이콘 실패: {e}")
        else:
            self.task("11-launcher", "원클릭 런처 설치",
                      "저장소에서 `tools/api_buttons.py`(버튼 GUI)와 `tools/launch_all.py`(1→6 전체 실행)를 "
                      "설치 루트에 복사하고, `tools/make_api_buttons_icon.ps1`로 바탕화면 아이콘을 만드세요. "
                      "버튼을 누르면 해당 방식으로 연결되고 한 번에 하나만 활성화됩니다.")

    def _music(self, root):
        (root / "ace-music").mkdir(exist_ok=True)
        self.task("10-music", "ACE Music 설치",
                  "`universal-guides/ace-music.md`를 따라 ACE Music V1 Flash를 설치하세요. 공식 `acemusic setup`은 "
                  "NVIDIA/AMD-Linux/Apple에서, AMD+Windows는 수동 ROCm 환경(문서 3장 B)입니다. 설치 후 짧은 곡 1개를 "
                  "FLAC으로 생성해 검증하세요.")


if __name__ == "__main__":
    Installer().mainloop()
