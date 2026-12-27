#!/usr/bin/env python3
"""Generate installer_standalone.py from installer.py.

installer.py is already dependency-free (embedded Gemini provider wiring,
real-interpreter discovery, venvs under the install root), so the
standalone copy is a plain copy kept for the PyInstaller build.
"""
import pathlib

t = pathlib.Path("installer.py").read_text(encoding="utf-8")
pathlib.Path("installer_standalone.py").write_text(t, encoding="utf-8", newline="\n")
print("written", len(t))
