import os, subprocess

def tail(path, n=6):
    if not os.path.exists(path):
        return "(missing)"
    ls = open(path, errors="ignore").read().splitlines()
    return "\n".join(l[-260:] for l in ls[-n:])

print("=== launch.log ===")
print(tail("/content/strata-work/strata-launch.log", 8))
print("=== server log key lines ===")
p = "/content/strata-colab.log"
if os.path.exists(p):
    for l in open(p, errors="ignore").read().splitlines():
        if any(k in l for k in ("PUBLIC_URL", "API_KEY", "MODELS:", "BENCH", "heartbeat", "Traceback", "RuntimeError", "failed", "exited")):
            print(l[-300:])
    print("--- tail ---")
    print(tail(p, 5))
else:
    print("(missing)")
print("=== procs ===")
print(subprocess.run("ps -eo pid,etime,pcpu,args | grep -E 'strata|serve_strata' | grep -v grep | cut -c1-150 | head -5", shell=True, capture_output=True, text=True).stdout.strip())
print("gpu:", subprocess.run("nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu --format=csv,noheader", shell=True, capture_output=True, text=True).stdout.strip())
