"""Kaggle TPU v5e-8 server kernel: vLLM-TPU serving a bf16 model on 8 chips.

Unlike the GPU kernels, Strata / llama.cpp / GGUF do NOT run on TPU (CUDA
only). This kernel uses the TPU-native stack instead:

    probe libtpu -> pip install tpu-inference -> vllm serve --tensor-parallel-size 8
    -> Cloudflare quick tunnel -> PUBLIC_URL / API_KEY -> heartbeat

Environment variables (defaults shown):
    TPU_MODEL     meta-models/Muse-Glimmer-1.5-30B  (29.6B Dense+Vision, bf16 ~59 GB, TP=8; see docs/KAGGLE_TPU.md)
    TPU_PORT      8080
    TPU_API_KEY   sk-tpu-...        (sent as Bearer; vLLM --api-key)
    MAX_MODEL_LEN 262144            (long context; XLA compile takes minutes)

UNTESTED on a live TPU session: first run is a probe + install check.
Expect 10-20 min for package install and XLA compile; a session that
dies during compile is usually a queue/image issue, not a model issue.
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

WORK = os.environ.get("WORK_DIR", "/kaggle/working")
MODEL = os.environ.get("TPU_MODEL", "meta-models/Muse-Glimmer-1.5-30B")
PORT = os.environ.get("TPU_PORT", "8080")
API_KEY = os.environ.get("TPU_API_KEY", "sk-tpu-kaggle-v5e8")
MAX_MODEL_LEN = os.environ.get("MAX_MODEL_LEN", "262144")


def run(cmd, **kw):
    print("+", " ".join(map(str, cmd)), flush=True)
    subprocess.run(cmd, check=True, **kw)


def probe():
    """Print the TPU shape before installing anything heavy."""
    print("PROBE nvidia-smi:", flush=True)
    subprocess.run(["bash", "-c", "nvidia-smi 2>&1 | head -5; free -h; nproc"], check=False)
    try:
        import jax
        print("PROBE JAX devices:", jax.devices(), flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"PROBE JAX not available yet: {exc}", flush=True)


def main():
    os.makedirs(WORK, exist_ok=True)
    probe()
    py = sys.executable
    # 1) TPU-native serving stack (Google's vLLM-TPU / tpu-inference).
    run([py, "-m", "pip", "install", "-q", "--upgrade", "pip"])
    run([py, "-m", "pip", "install", "-q", "tpu-inference"])
    probe()

    # 2) Cloudflare quick tunnel (background; vLLM has no built-in tunnel).
    cf = os.path.join(WORK, "cloudflared")
    if not os.path.exists(cf):
        run(["curl", "-L", "-o", cf,
             "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64"])
        os.chmod(cf, 0o755)
    tunnel = subprocess.Popen(
        [cf, "tunnel", "--url", f"http://127.0.0.1:{PORT}"],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    # 3) vLLM on all 8 chips.
    cmd = [py, "-m", "vllm.entrypoints.openai.api_server",
           "--model", MODEL, "--host", "0.0.0.0", "--port", PORT,
           "--tensor-parallel-size", "8", "--dtype", "bfloat16",
           "--max-model-len", MAX_MODEL_LEN, "--api-key", API_KEY]
    print("+", " ".join(cmd), flush=True)
    server = subprocess.Popen(cmd, stdout=open(os.path.join(WORK, "vllm-tpu.log"), "w"),
                              stderr=subprocess.STDOUT)

    # 4) Wait for /v1/models, then surface the tunnel URL.
    base = f"http://127.0.0.1:{PORT}/v1"
    auth = {"Authorization": f"Bearer {API_KEY}"}
    data = None
    for _ in range(240):  # up to 20 min: XLA compile + weight load
        if server.poll() is not None:
            raise RuntimeError(f"vLLM exited early ({server.returncode}); see vllm-tpu.log")
        try:
            req = urllib.request.Request(base + "/models", headers=auth)
            with urllib.request.urlopen(req, timeout=10) as r:
                data = json.loads(r.read())
                print("MODELS:", data, flush=True)
                break
        except Exception:
            time.sleep(5)
    else:
        raise RuntimeError("local /v1/models never answered; see vllm-tpu.log")

    print(f"API_KEY={API_KEY}", flush=True)
    print(f"OPENAI_BASE_URL=http://127.0.0.1:{PORT}/v1", flush=True)
    try:
        line = tunnel.stdout.readline()
        m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line)
        if m:
            print(f"PUBLIC_URL={m.group(0)}", flush=True)
    except Exception as exc:  # noqa: BLE001
        print(f"tunnel URL read failed: {exc} (use OPENAI_BASE_URL locally)", flush=True)

    # 5) Stay alive while the server answers (max 9 h TPU session).
    fails = 0
    while True:
        time.sleep(60)
        try:
            req = urllib.request.Request(base + "/models", headers=auth)
            with urllib.request.urlopen(req, timeout=10):
                fails = 0
                print("heartbeat: serving", flush=True)
        except Exception:
            fails += 1
            if fails >= 3:
                print("server stopped answering; exiting", flush=True)
                return


if __name__ == "__main__":
    main()
