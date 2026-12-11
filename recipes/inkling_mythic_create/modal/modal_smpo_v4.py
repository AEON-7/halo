"""Stage A SMPO (reference-free) on merged/if_final_v4 using pairs_train_v4. CPU/GPU on Modal H200. Guarded; spends money.
  modal run modal_smpo_v4.py --step smoke              # ~6 steps, measure s/step
  python modal_smpo_v4.py spawn --confirm if_final_v4_smpo   # full SMPO + merge, detached
"""
import os, subprocess, modal

RUN_ID = "if_final_v4_smpo"
HERE = os.path.dirname(os.path.abspath(__file__))
CHECKOUT = os.environ.get("HALO_CHECKOUT", "")
PIN = "4a6c0a60420262c1da8de11b32277a0d1bc1581b"
image = (
    modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0").entrypoint([])
    .env({"PYTHONPATH": "/workspace", "HALO_DATA_ROOT": "/mnt/halo", "HF_HOME": "/mnt/halo/hf",
          "TMPDIR": "/mnt/halo/tmp", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"})
)
if CHECKOUT:
    _h = subprocess.run(["git", "-C", CHECKOUT, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    if _h and _h != PIN:
        raise SystemExit("REFUSED: HALO_CHECKOUT is %s, not 4a6c0a6" % _h)
    image = image.add_local_dir(CHECKOUT, "/workspace", copy=True)
    for c in ["smpo_h200_v4.yaml", "smpo_smoke_v4.yaml"]:
        image = image.add_local_file(os.path.join(HERE, c), "/workspace/imc_smpo_v4/" + c, copy=True)

app = modal.App("imc-" + RUN_ID)
vol = modal.Volume.from_name("halo-runs", create_if_missing=False, version=2)


def _last_ckpt(d):
    import glob
    cs = sorted(glob.glob(d + "/checkpoint-*"), key=lambda p: int(p.split("-")[-1]))
    return cs[-1] if cs else d


@app.function(image=image, gpu="H200", volumes={"/mnt/halo": vol}, cpu=8, memory=131072, timeout=int(1.0 * 3600))
def smoke():
    subprocess.run(["python", "scripts/training/preference/smpo.py", "/workspace/imc_smpo_v4/smpo_smoke_v4.yaml"],
                   check=True, cwd="/workspace", env=dict(os.environ))
    vol.commit(); return "smpo smoke done"


@app.function(image=image, gpu="H200", volumes={"/mnt/halo": vol}, cpu=8, memory=131072, timeout=int(4.0 * 3600))
def train():
    import threading
    stop = threading.Event()
    def commit():
        while not stop.wait(600):
            try: vol.commit()
            except Exception as e: print("commit failed", e)
    threading.Thread(target=commit, daemon=True).start()
    try:
        subprocess.run(["python", "scripts/training/preference/smpo.py", "/workspace/imc_smpo_v4/smpo_h200_v4.yaml"],
                       check=True, cwd="/workspace", env=dict(os.environ))
        ck = _last_ckpt("/mnt/halo/checkpoints/if_final_v4_smpo")
        subprocess.run(["python", "scripts/after_training/merge_peft_adapters.py", "--adapter_dir", ck,
                        "--output_dir", "/mnt/halo/merged/if_final_v4_smpo"], check=True, cwd="/workspace")
    finally:
        stop.set(); vol.commit()
    return "smpo train+merge done"


def _guard(confirm):
    if not os.environ.get("IMC_AEON_YES"): raise SystemExit("REFUSED: IMC_AEON_YES not set.")
    if confirm != RUN_ID: raise SystemExit("REFUSED: --confirm must equal %s." % RUN_ID)
    if not CHECKOUT or not os.path.isdir(os.path.join(CHECKOUT, "halo")): raise SystemExit("REFUSED: HALO_CHECKOUT bad.")


@app.local_entrypoint()
def main(step: str = "smoke", confirm: str = ""):
    _guard(confirm)
    if step == "smoke": print(smoke.remote())
    else: raise SystemExit("--step smoke  (full via spawn)")


def spawn_deployed(confirm):
    _guard(confirm)
    return modal.Function.from_name("imc-" + RUN_ID, "train").spawn().object_id


if __name__ == "__main__":
    import sys
    if len(sys.argv) == 4 and sys.argv[1] == "spawn" and sys.argv[2] == "--confirm":
        print("FUNCTION_CALL_ID", spawn_deployed(sys.argv[3]))
    else:
        raise SystemExit("usage: python modal_smpo_v4.py spawn --confirm if_final_v4_smpo")
