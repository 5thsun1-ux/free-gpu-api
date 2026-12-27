#!/usr/bin/env python3
"""Generate installer_standalone.py from installer.py (no repo dependencies)."""
import pathlib

t = pathlib.Path("installer.py").read_text(encoding="utf-8")

t = t.replace(
    'BASE = Path(__file__).resolve().parent\n'
    'REPO = BASE.parent / "kaggle-strata-opencode"  # when run from free-gpu-tool\n'
    'if not (REPO / "tools").exists():\n'
    '    REPO = BASE  # when run from the cloned repo (tools\\\\installer.py)',
    'BASE = Path(__file__).resolve().parent  # standalone: everything lives next to this file',
)

old = '''        if key.exists() and key.read_text(encoding="utf-8").strip():
            script = BASE / "setup_gemini_provider.py"
            if script.exists():
                ok, _ = run([str(BASE / ".venv" / "Scripts" / "python.exe"), str(script)], self.log, timeout=300)
                self.log("Gemini: 제공자 연결 완료" if ok else "Gemini: 연결 실패")
            else:
                self.log("Gemini: setup_gemini_provider.py 없음 — 작업 파일 생성")
                self._gemini_task()'''
assert old in t, "gemini block not found"
t = t.replace(old, '''        if key.exists() and key.read_text(encoding="utf-8").strip():
            self._gemini_connect(key)''')

helper = '''    def _gemini_connect(self, key_file):
        """Standalone: wire the gemini provider into opencode.json (backup first)."""
        cfg_path = Path.home() / ".config" / "opencode" / "opencode.json"
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8")) if cfg_path.exists() else {}
            bak = cfg_path.with_suffix(cfg_path.suffix + ".bak-installer-" + time.strftime("%Y%m%d-%H%M%S"))
            if cfg_path.exists():
                bak.write_bytes(cfg_path.read_bytes())
            prov = cfg.setdefault("providers", {}).setdefault("gemini", {})
            prov.setdefault("name", "Google Gemini (free, OpenAI-compatible)")
            prov.setdefault("package", "@opencode/ai/providers/openai-compatible")
            prov.setdefault("settings", {})["baseURL"] = "https://generativelanguage.googleapis.com/v1beta/openai"
            prov["settings"]["apiKey"] = "{file:" + str(key_file).replace(chr(92), "/") + "}"
            models = prov.setdefault("models", {})
            models.setdefault("flash-lite", {})["modelID"] = "gemini-flash-lite-latest"
            cfg["model"] = "gemini/flash-lite"
            cfg_path.parent.mkdir(parents=True, exist_ok=True)
            cfg_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
            self.log(f"Gemini: OpenCode provider connected ({cfg_path})")
        except Exception as e:  # noqa: BLE001
            self.log(f"Gemini: connect failed ({type(e).__name__}: {e}) - task file created")
            self._gemini_task()

    def _gemini(self):'''
t = t.replace("    def _gemini(self):", helper, 1)

pathlib.Path("installer_standalone.py").write_text(t, encoding="utf-8", newline="\n")
print("written", len(t))
