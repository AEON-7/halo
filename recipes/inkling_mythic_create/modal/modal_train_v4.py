"""HALO final_v4 SFT Modal app (from stock Inkling-2-Mini, attention-only LoRA, seed 42). Launching spends money.

Steps (local entrypoint, guarded by IMC_AEON_YES + --confirm == RUN_ID + HALO_CHECKOUT==4a6c0a6):
  verify  : CPU, sha256 the base weight already on the volume (no re-download) -> reproducibility pin.
  smoke   : 1xH200, 6 steps @32768 from stock on the longest packed rows -> memory + s/step for the 32k bucket.
  train   : launched detached via deploy + spawn (spawn_deployed), survives a dropped client.
Full SFT = stock -> P1(8192) -> merge -> P2(16384) -> merge -> P3(32768 or 24576 fallback) -> merge -> merged/if_final_v4.
"""
import os
import subprocess
import modal

RUN_ID = "if_final_v4"
HERE = os.path.dirname(os.path.abspath(__file__))
SFT = os.path.join(HERE, "..", "sft")
CHECKOUT = os.environ.get("HALO_CHECKOUT", "")
PIN = "4a6c0a60420262c1da8de11b32277a0d1bc1581b"

image = (
    modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0")
    .entrypoint([])
    .env({"PYTHONPATH": "/workspace", "HALO_DATA_ROOT": "/mnt/halo", "HF_HOME": "/mnt/halo/hf",
          "TMPDIR": "/mnt/halo/tmp", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "HF_HUB_OFFLINE": "0"})
)
if CHECKOUT:
    _head = subprocess.run(["git", "-C", CHECKOUT, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    if _head and _head != PIN:
        raise SystemExit("REFUSED: HALO_CHECKOUT is %s, not 4a6c0a6" % _head)
    image = image.add_local_dir(CHECKOUT, "/workspace", copy=True)
    for _c in ["cfg_phase1_v4.yaml", "cfg_phase2_v4.yaml", "cfg_phase3_v4_32k.yaml",
               "cfg_phase3_v4_24k_fallback.yaml", "cfg_phase3_v4_16k.yaml", "cfg_smoke_p3_32k.yaml",
               "cfg_smoke_p1_8k.yaml", "train_all_v4.sh"]:
        image = image.add_local_file(os.path.join(SFT, _c), "/workspace/imc_pipeline_v4/" + _c, copy=True)

app = modal.App("imc-" + RUN_ID)
vol = modal.Volume.from_name("halo-runs", create_if_missing=True, version=2)

# Budget backstop: worst-case ~12.5h hard wall on the training function so a hang cannot drain credit past the stop.
TRAIN_TIMEOUT = int(12.5 * 3600)


@app.function(image=image, volumes={"/mnt/halo": vol}, cpu=4, memory=16384, timeout=1800)
def verify():
    """CPU only: sha256 the base weights already on the volume (no re-download) and read the pinned HF revision."""
    base = "/mnt/halo/models/Inkling-2-Mini"
    out = subprocess.run(["sha256sum", base + "/model-00001-of-00001.safetensors", base + "/mtp.safetensors",
                          base + "/config.json", base + "/tokenizer.json"], capture_output=True, text=True).stdout
    rev = ""
    for root, _d, files in os.walk(base + "/.cache/huggingface"):
        for f in files:
            if f == "main" or f.endswith(".ref"):
                try:
                    rev += open(os.path.join(root, f)).read().strip() + "\n"
                except Exception:  # noqa: BLE001
                    pass
    return out + "REV:" + rev


@app.function(image=image, gpu="H200", volumes={"/mnt/halo": vol}, cpu=8, memory=196608, timeout=int(1.25 * 3600))
def train_smoke(mode: str = "smoke32"):
    try:
        subprocess.run(["bash", "/workspace/imc_pipeline_v4/train_all_v4.sh"], check=True, cwd="/workspace",
                       env=dict(os.environ, MODE=mode))
    finally:
        vol.commit()
    return mode + " done"


@app.function(image=image, gpu="H200", volumes={"/mnt/halo": vol}, cpu=8, memory=196608, timeout=TRAIN_TIMEOUT)
def train(mode: str = "full", p3_fallback: str = "0"):
    import threading, time
    stop = threading.Event()

    def committer():
        while not stop.wait(900):
            try:
                vol.commit()
            except Exception as e:  # noqa: BLE001
                print("commit failed", e)
    threading.Thread(target=committer, daemon=True).start()
    try:
        subprocess.run(["bash", "/workspace/imc_pipeline_v4/train_all_v4.sh"], check=True, cwd="/workspace",
                       env=dict(os.environ, MODE=mode, P3_FALLBACK=p3_fallback))
    finally:
        stop.set()
        vol.commit()
    return "train %s done %s" % (mode, time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()))


def _guards(confirm: str) -> None:
    if not os.environ.get("IMC_AEON_YES"):
        raise SystemExit("REFUSED: IMC_AEON_YES (AEON-7 explicit approval reference) not set. Nothing launched.")
    if confirm != RUN_ID:
        raise SystemExit("REFUSED: --confirm must equal %s. Nothing launched." % RUN_ID)
    if not CHECKOUT or not os.path.isdir(os.path.join(CHECKOUT, "halo")):
        raise SystemExit("REFUSED: HALO_CHECKOUT must point at the competition checkout (4a6c0a6).")


@app.local_entrypoint()
def main(step: str = "", confirm: str = ""):
    _guards(confirm)
    if step == "verify":
        print(verify.remote())
    elif step == "smoke8":
        print(train_smoke.remote("smoke8"))
    elif step == "smoke" or step == "smoke32":
        print(train_smoke.remote("smoke32"))
    else:
        raise SystemExit("--step verify|smoke8|smoke32  (train is launched via: python modal_train_v4.py spawn --confirm if_final_v4)")


def spawn_deployed(confirm: str, mode: str = "full", p3_fallback: str = "0") -> str:
    _guards(confirm)
    fn = modal.Function.from_name("imc-" + RUN_ID, "train")
    return fn.spawn(mode, p3_fallback).object_id


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 4 and sys.argv[1] == "spawn" and sys.argv[2] == "--confirm":
        fb = sys.argv[sys.argv.index("--p3_fallback") + 1] if "--p3_fallback" in sys.argv else "0"
        print("FUNCTION_CALL_ID", spawn_deployed(sys.argv[3], "full", fb))
    else:
        raise SystemExit("usage: python modal_train_v4.py spawn --confirm if_final_v4 [--p3_fallback 0|1]")
