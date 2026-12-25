import os
import subprocess
import time

env = dict(os.environ, PATH="/root/.local/bin:" + os.environ.get("PATH", ""))


def run(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
        print("$", " ".join(cmd), "exit", r.returncode, (r.stdout + r.stderr)[-300:])
    except Exception as e:
        print("ERR", cmd, repr(e))


run(["/root/.local/bin/strata", "launch", "--stop"])
time.sleep(2)
for pat in ("serve_strata_colab.py", "strata.py launch", "strata-server", "cloudflared"):
    run(["pkill", "-f", pat])
time.sleep(2)
print("--- remaining ---")
print(subprocess.run(
    "ps -eo pid,etime,args | grep -E 'strata|cloudflared|serve_strata' | grep -v grep | cut -c1-180; ss -ltnp | grep -E ':808[0-9]' || true",
    shell=True, capture_output=True, text=True).stdout)
