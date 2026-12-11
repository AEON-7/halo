"""Two-model regression gen-check: serve a merged Inkling dir in vLLM, generate greedily on the check set, report
JSON fence/parse rate, loop rate, length by kind. CPU/GPU on Modal H200. Run once per model and compare.
  modal run modal_check_v4.py --merged /mnt/halo/merged/if_final_v4        # SFT baseline
  modal run modal_check_v4.py --merged /mnt/halo/merged/if_final_v4_smpo    # SMPO candidate
"""
import os, subprocess, time, json, modal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = "/workspace/halo/post_sft"
gen_image = (modal.Image.from_registry("vllm/vllm-openai:v0.35.0-x86_64", add_python="3.12").entrypoint([])
             .env({"HF_HUB_OFFLINE": "1", "PYTHONUNBUFFERED": "1", "MATHGRADE_DIR": "/post"})
             .add_local_file(os.path.join(HERE, "gen_check_v4.py"), "/post/gen_check_v4.py", copy=True)
             .add_local_file(os.path.join(HERE, "check_prompts.jsonl"), "/post/check_prompts.jsonl", copy=True)
             .add_local_file("/workspace/halo/reasoning_eval/mathgrade.py", "/post/mathgrade.py", copy=True)
             .add_local_file(os.path.join(ROOT, "common", "build_model_dir.py"), "/post/build_model_dir.py", copy=True))
app = modal.App("imc-if-check")
vol = modal.Volume.from_name("halo-runs", version=2)


@app.function(image=gen_image, gpu="H200", volumes={"/mnt/halo": vol}, cpu=8, memory=98304, timeout=int(1.2 * 3600))
def gen_check(merged: str):
    vpy = next((c for c in ["/usr/bin/python3", "/opt/venv/bin/python3", "/usr/local/bin/python3"]
                if os.path.exists(c) and subprocess.run([c, "-c", "import vllm"], capture_output=True).returncode == 0), None)
    if vpy is None:
        raise RuntimeError("no python with vllm")
    env = dict(os.environ, MERGED=merged, STOCK="/mnt/halo/models/Inkling-2-Mini", OUT="/tmp/model")
    subprocess.run([vpy, "/post/build_model_dir.py"], check=True, env=env)
    log = open("/tmp/vllm.log", "w")
    p = subprocess.Popen([vpy, "-m", "vllm.entrypoints.openai.api_server", "--model", "/tmp/model",
                          "--served-model-name", "Inkling-2-Mini", "--host", "127.0.0.1", "--port", "18141",
                          "--tensor-parallel-size", "1", "--language-model-only", "--max-model-len", "10240",
                          "--max-num-seqs", "128", "--gpu-memory-utilization", "0.88",
                          "--limit-mm-per-prompt", '{"image":0}'], stdout=log, stderr=subprocess.STDOUT)
    import urllib.request
    up = False
    for _ in range(180):
        try:
            urllib.request.urlopen("http://127.0.0.1:18141/v1/models", timeout=3); up = True; break
        except Exception:
            time.sleep(10)
    if not up:
        p.terminate()
        raise RuntimeError("vllm did not come up; tail:\n" + open("/tmp/vllm.log").read()[-2000:])
    try:
        subprocess.run([vpy, "/post/gen_check_v4.py", "http://127.0.0.1:18141", "/post/check_prompts.jsonl", "/tmp/out.json"],
                       check=True, env=dict(os.environ, MATHGRADE_DIR="/post"))
    finally:
        p.terminate()
    return json.load(open("/tmp/out.json"))


@app.local_entrypoint()
def main(merged: str = "/mnt/halo/merged/if_final_v4"):
    print(json.dumps(gen_check.remote(merged), indent=1))
