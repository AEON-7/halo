"""mix_v3 post-SFT stages on Modal (H200): SMPO v3 -> offline GRPO v3 (sim completions to 8192). STAGED ONLY - NOT LAUNCHED. Launching spends money and needs AEON's explicit yes.
Pipeline (one orchestrator, deploy + spawn, same pattern as the final run):
  A  smpo        : SMPO LoRA on merged/if31_final_v3 with pairs_train_v3.jsonl -> merge -> merged/if31_post_smpo_v3
  B1 grpo_gen    : vLLM v0.35.0 serves merged/if31_post_smpo_v3 (stock-format overlay dir), K=8 samples/prompt -> raw groups
  B2 grpo_score  : CPU (rdkit + cadquery) verifiable rewards -> groups_train.jsonl
  B3 ogrpo       : offline GRPO LoRA on merged/if31_post_smpo_v3 -> merge -> merged/if31_post_ogrpo_v3
Guards: IMC_AEON_YES must be set, --confirm must equal RUN_ID, HALO_CHECKOUT must be 4a6c0a6. Hard timeouts bound spend.
  IMC_AEON_YES=<ref> HALO_CHECKOUT=<4a6c0a6 checkout> modal deploy modal_post_sft_v3.py
  IMC_AEON_YES=<ref> HALO_CHECKOUT=<...> python3 modal_post_sft_v3.py spawn --confirm if31_post_sft_v3 [--stages A,B]
  teardown: modal app stop imc-if31_post_sft_v3"""
import os, subprocess, json, time
import modal

RUN_ID = "if31_post_sft_v3"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = "/workspace/halo/post_sft"; V3G = "/workspace/halo/mix_v3_mathphys/gen"
CHECKOUT = os.environ.get("HALO_CHECKOUT", "")
PIN = "4a6c0a60420262c1da8de11b32277a0d1bc1581b"

train_image = (modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0").entrypoint([])
               .env({"PYTHONPATH": "/workspace", "HALO_DATA_ROOT": "/mnt/halo", "HF_HOME": "/mnt/halo/hf", "TMPDIR": "/mnt/halo/tmp",
                     "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "HF_HUB_OFFLINE": "1"}))
if CHECKOUT:
    _head = subprocess.run(["git", "-C", CHECKOUT, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    if _head and _head != PIN:
        raise SystemExit("REFUSED: HALO_CHECKOUT is %s, not 4a6c0a6" % _head)
    train_image = train_image.add_local_dir(CHECKOUT, "/workspace", copy=True)
train_image = (train_image
               .add_local_file(os.path.join(HERE, "smpo_h200_v3.yaml"), "/post/smpo_h200_v3.yaml", copy=True)
               .add_local_file(os.path.join(HERE, "ogrpo_h200_v3.yaml"), "/post/ogrpo_h200_v3.yaml", copy=True))
gen_image = (modal.Image.from_registry("vllm/vllm-openai:v0.35.0-x86_64", add_python="3.12").entrypoint([])
             .env({"HF_HUB_OFFLINE": "1", "PYTHONUNBUFFERED": "1"})
             .add_local_file(os.path.join(HERE, "gen_offline_v3.py"), "/post/gen_offline_v3.py", copy=True)
             .add_local_file("/workspace/halo/reasoning_eval/mathgrade.py", "/post/mathgrade.py", copy=True)
             .add_local_file(os.path.join(ROOT, "common", "build_model_dir.py"), "/post/build_model_dir.py", copy=True))
score_image = (modal.Image.debian_slim(python_version="3.12").pip_install("rdkit==2025.3.6", "cadquery==2.5.2", "numpy<2.3", "scipy<1.16", "sympy==1.14.0", "pint==0.24.4", "antlr4-python3-runtime==4.11.1")
               .add_local_file(os.path.join(ROOT, "stageB", "rewards.py"), "/post/rewards.py", copy=True)
               .add_local_file(os.path.join(HERE, "score_offline_v3.py"), "/post/score_offline_v3.py", copy=True)
               .add_local_file(os.path.join(HERE, "rewards_v3_portable.py"), "/post/rewards_v3_portable.py", copy=True)
               .add_local_file(os.path.join(V3G, "simspecs.py"), "/post/v3gen/simspecs.py", copy=True)
               .add_local_file(os.path.join(V3G, "answer_check.py"), "/post/v3gen/answer_check.py", copy=True)
               .add_local_file(os.path.join(V3G, "physgen.py"), "/post/v3gen/physgen.py", copy=True)
               .add_local_file(os.path.join(V3G, "run_phys_helpers.py"), "/post/v3gen/run_phys_helpers.py", copy=True)
               .add_local_file("/workspace/halo/reasoning_eval/mathgrade.py", "/post/mathgrade.py", copy=True)
               .env({"PY_EXEC": "/usr/local/bin/python", "MATHGRADE_DIR": "/post", "V3_GEN": "/post/v3gen", "PY_SIM": "/usr/local/bin/python"}))

app = modal.App("imc-" + RUN_ID)
vol = modal.Volume.from_name("halo-runs", version=2)
D = "/mnt/halo/data/post_sft_v3"

def _committer(stop):
    while not stop.wait(900):
        try: vol.commit()
        except Exception as e: print("commit failed", e)

def _run(cmd, **kw):
    print("+", " ".join(cmd), flush=True); subprocess.run(cmd, check=True, **kw)

@app.function(image=train_image, gpu="H200", volumes={"/mnt/halo": vol}, cpu=8, memory=131072, timeout=int(2.5 * 3600))
def smpo():
    import threading
    stop = threading.Event(); threading.Thread(target=_committer, args=(stop,), daemon=True).start()
    try:
        _run(["python", "scripts/training/preference/smpo.py", "/post/smpo_h200_v3.yaml"], cwd="/workspace")
        last = sorted([d for d in os.listdir("/mnt/halo/checkpoints/if31_post_smpo_v3") if d.startswith("checkpoint-")], key=lambda x: int(x.split("-")[1]))[-1]
        _run(["python", "scripts/after_training/merge_peft_adapters.py", "--adapter_dir", f"/mnt/halo/checkpoints/if31_post_smpo_v3/{last}",
              "--output_dir", "/mnt/halo/merged/if31_post_smpo_v3"], cwd="/workspace")
    finally:
        stop.set(); vol.commit()
    return "smpo done " + last

@app.function(image=gen_image, gpu="H200", volumes={"/mnt/halo": vol}, cpu=8, memory=98304, timeout=int(3.5 * 3600))
def grpo_gen(k: int = 8):
    vpy = next((c for c in ["/usr/bin/python3", "/opt/venv/bin/python3", "/usr/local/bin/python3"]
                if os.path.exists(c) and subprocess.run([c, "-c", "import vllm, torch, safetensors"], capture_output=True).returncode == 0), None)
    if vpy is None: raise RuntimeError("no python with vllm in the image")
    env = dict(os.environ, MERGED="/mnt/halo/merged/if31_post_smpo_v3", STOCK="/mnt/halo/models/Inkling-2-Mini", OUT="/tmp/model")
    _run([vpy, "/post/build_model_dir.py"], env=env)
    log = open("/tmp/vllm.log", "w")
    p = subprocess.Popen([vpy, "-m", "vllm.entrypoints.openai.api_server", "--model", "/tmp/model", "--served-model-name", "Inkling-2-Mini",
                          "--host", "127.0.0.1", "--port", "18141", "--tensor-parallel-size", "1", "--language-model-only", "--max-model-len", "10240",
                          "--max-num-seqs", "128", "--gpu-memory-utilization", "0.88", "--limit-mm-per-prompt", '{"image":0}'], stdout=log, stderr=subprocess.STDOUT)
    import urllib.request
    for _ in range(180):
        try: urllib.request.urlopen("http://127.0.0.1:18141/v1/models", timeout=3); break
        except Exception: time.sleep(10)
    try:
        _run([vpy, "/post/gen_offline_v3.py", "http://127.0.0.1:18141", f"{D}/stageB/prompts_train_v3.jsonl", f"{D}/stageB/groups_raw.jsonl", str(k), "1.0", "96"],
             env=dict(os.environ, MATHGRADE_DIR="/post"))
    finally:
        p.terminate(); vol.commit()
    return "gen done"

@app.function(image=score_image, volumes={"/mnt/halo": vol}, cpu=32, memory=65536, timeout=4 * 3600)   # physsim rewards execute sims
def grpo_score():
    _run(["python", "/post/score_offline_v3.py", f"{D}/stageB/groups_raw.jsonl", f"{D}/stageB/groups_train.jsonl", f"{D}/stageB/score_report.json"],
         env=dict(os.environ, NPROC="32"))
    vol.commit()
    return open(f"{D}/stageB/score_report.json").read()

@app.function(image=train_image, gpu="H200", volumes={"/mnt/halo": vol}, cpu=8, memory=131072, timeout=6 * 3600)
def ogrpo():
    import threading
    stop = threading.Event(); threading.Thread(target=_committer, args=(stop,), daemon=True).start()
    try:
        _run(["python", "scripts/training/grpo/offline.py", "/post/ogrpo_h200_v3.yaml"], cwd="/workspace")
        last = sorted([d for d in os.listdir("/mnt/halo/checkpoints/if31_post_ogrpo_v3") if d.startswith("checkpoint-")], key=lambda x: int(x.split("-")[1]))[-1]
        _run(["python", "scripts/after_training/merge_peft_adapters.py", "--adapter_dir", f"/mnt/halo/checkpoints/if31_post_ogrpo_v3/{last}",
              "--output_dir", "/mnt/halo/merged/if31_post_ogrpo_v3"], cwd="/workspace")
    finally:
        stop.set(); vol.commit()
    return "ogrpo done " + last

@app.function(image=modal.Image.debian_slim(python_version="3.12"), cpu=1, memory=1024, timeout=16 * 3600)
def orchestrate(stages: str = "A,B"):
    out = {}
    if "A" in stages: out["A"] = smpo.remote()
    if "B" in stages:
        out["B1"] = grpo_gen.remote(); out["B2"] = grpo_score.remote(); out["B3"] = ogrpo.remote()
    return json.dumps(out)

def _guards(confirm):
    if not os.environ.get("IMC_AEON_YES"): raise SystemExit("REFUSED: IMC_AEON_YES (AEON's explicit approval reference) is not set. Nothing launched.")
    if confirm != RUN_ID: raise SystemExit("REFUSED: --confirm must equal %s. Nothing launched." % RUN_ID)
    if not CHECKOUT or not os.path.isdir(os.path.join(CHECKOUT, "halo")): raise SystemExit("REFUSED: HALO_CHECKOUT must be the 4a6c0a6 checkout.")

@app.local_entrypoint()
def main():
    raise SystemExit("REFUSED: use `modal deploy` + `python3 modal_post_sft_v3.py spawn --confirm if31_post_sft_v3 [--stages A|B|A,B]`.")

if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 4 and sys.argv[1] == "spawn" and sys.argv[2] == "--confirm":
        _guards(sys.argv[3])
        st = sys.argv[5] if len(sys.argv) >= 6 and sys.argv[4] == "--stages" else "A,B"
        print("FUNCTION_CALL_ID", modal.Function.from_name("imc-" + RUN_ID, "orchestrate").spawn(st).object_id)
    else:
        raise SystemExit("usage: python3 modal_post_sft_v3.py spawn --confirm if31_post_sft_v3 [--stages A,B]")
