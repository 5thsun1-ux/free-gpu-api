import os, platform, shutil, subprocess, sys

def run(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30).stdout.strip()
    except Exception as e:
        return f"ERR {e}"

print("python:", sys.version.split()[0], "| platform:", platform.platform())
print("nvidia-smi:")
print(run("nvidia-smi", "--query-gpu=name,memory.total,memory.used,driver_version", "--format=csv,noheader"))
print("free -h:")
print(run("free", "-h"))
print("disk:")
print(run("df", "-h", "/content", "/tmp", "/"))
print("cpu:", os.cpu_count())
print("which curl:", shutil.which("curl"), "| cloudflared:", shutil.which("cloudflared"), "| strata:", shutil.which("strata"))
print("HOME:", os.path.expanduser("~"), "cwd:", os.getcwd())
print("ls /content:", os.listdir("/content")[:20])
