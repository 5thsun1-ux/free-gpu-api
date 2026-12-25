"""Run a colab-cli command that may trigger the OAuth remote copy-paste flow.

Usage:
    python colab_auth_helper.py <out_dir> <colab.exe> [colab args...]

Writes the authorization URL to <out_dir>\\url.txt, streams the child output to
<out_dir>\\session.log, and forwards the contents of <out_dir>\\code.txt (created
by the user/agent after browser approval) to the CLI's stdin.
"""
import os
import pathlib
import re
import subprocess
import sys
import threading
import time

out_dir = pathlib.Path(sys.argv[1])
exe = sys.argv[2]
args = sys.argv[3:]
out_dir.mkdir(parents=True, exist_ok=True)
url_file = out_dir / "url.txt"
code_file = out_dir / "code.txt"
log_file = out_dir / "session.log"
done_file = out_dir / "done.txt"
for p in (url_file, log_file, done_file):
    if p.exists():
        p.unlink()

env = os.environ.copy()
env["PYTHONIOENCODING"] = "utf-8"
env["PYTHONUNBUFFERED"] = "1"
env["PYTHONUTF8"] = "1"

proc = subprocess.Popen(
    [exe, *args],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    env=env,
)
assert proc.stdout is not None and proc.stdin is not None

state = {"line": ""}


def reader():
    while True:
        b = proc.stdout.read(1)
        if not b:
            break
        ch = b.decode("utf-8", "replace")
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(ch)
        if ch == "\n":
            line = state["line"]
            state["line"] = ""
            m = re.search(r"https://accounts\.google\.com/\S+", line)
            if m and not url_file.exists():
                url_file.write_text(m.group(0), encoding="utf-8")
        else:
            state["line"] += ch


t = threading.Thread(target=reader, daemon=True)
t.start()

deadline = time.time() + 900
sent = False
while time.time() < deadline and proc.poll() is None:
    if not sent and code_file.exists():
        code = code_file.read_text(encoding="utf-8", errors="replace").strip()
        if code:
            proc.stdin.write((code + "\n").encode("utf-8"))
            proc.stdin.flush()
            sent = True
    time.sleep(0.5)

if proc.poll() is None:
    proc.terminate()
t.join(timeout=3)
done_file.write_text(f"exit={proc.returncode} sent={sent}\n", encoding="utf-8")
