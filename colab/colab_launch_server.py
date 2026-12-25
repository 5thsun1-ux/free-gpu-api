import os, subprocess, sys

log = "/content/strata-colab.log"
env = dict(os.environ)
env["PYTHONUNBUFFERED"] = "1"
env["WORK_DIR"] = "/content/strata-work"
env["STRATA_FAMILY"] = os.environ.get("STRATA_FAMILY", "inkling-2-mini")
env["STRATA_MODEL"] = os.environ.get("STRATA_MODEL", "SQ-10")
env["PORT"] = os.environ.get("PORT", "8081")
env["CONTEXT"] = os.environ.get("CONTEXT", "256k")

out = open(log, "w")
proc = subprocess.Popen(
    [sys.executable, "/content/serve_strata_colab.py"],
    stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
    start_new_session=True, env=env, cwd="/content",
)
print("launched pid", proc.pid, "log", log)
