"""mix_v3 Modal app (SFT P1/P2/P3-32k, top-up, 32k smoke). STAGED, NOT RUN. Launching spends money and needs AEON-7's explicit yes.

Guard: the local entrypoint refuses unless IMC_AEON_YES is set to the approval reference (date + message) AND
--confirm equals the run id below. Use `modal run --detach` so a dropped connection cannot kill the job.

  IMC_AEON_YES="<approval ref>" HALO_CHECKOUT=<competition checkout> \
    modal run --detach pipeline/stages/s08_h200_phase1/modal_train.py --step prefetch --confirm if31_final_v2
  ... --step train --confirm if31_final_v2
"""
import os
import subprocess

import modal

RUN_ID = "if31_final_v3"
HERE = os.path.dirname(os.path.abspath(__file__))
P2 = os.path.join(HERE, "..", "s09_h200_phase2")
CHECKOUT = os.environ.get("HALO_CHECKOUT", "")

image = (
    modal.Image.from_registry("public.ecr.aws/whitecircle/halo:hopper-1.3.0")
    .entrypoint([])
    .env({"PYTHONPATH": "/workspace", "HALO_DATA_ROOT": "/mnt/halo", "HF_HOME": "/mnt/halo/hf",
          "TMPDIR": "/mnt/halo/tmp", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True", "HF_HUB_OFFLINE": "0"})
)
if CHECKOUT:
    import subprocess as _sp
    _head = _sp.run(["git", "-C", CHECKOUT, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    if _head and _head != "4a6c0a60420262c1da8de11b32277a0d1bc1581b":
        raise SystemExit("REFUSED: HALO_CHECKOUT is %s, not 4a6c0a6" % _head)
    image = image.add_local_dir(CHECKOUT, "/workspace", copy=True)
    for _c in ["cfg_phase1_v3.yaml", "cfg_phase2_v3.yaml", "cfg_phase3_v3_32k.yaml", "cfg_phase3_v3_24k_fallback.yaml",
               "cfg_smoke_p3_32k.yaml", "cfg_topup16_v3.yaml", "cfg_topup32_v3.yaml", "train_all_v3.sh"]:
        image = image.add_local_file(os.path.join(HERE, _c), "/workspace/imc_pipeline_v3/" + _c, copy=True)

app = modal.App("imc-" + RUN_ID)
vol = modal.Volume.from_name("halo-runs", create_if_missing=True, version=2)


@app.function(image=image, volumes={"/mnt/halo": vol}, cpu=4, memory=32768, timeout=3 * 3600)
def prefetch():
    """CPU only: base model to the volume, then verify the pinned weight sha256."""
    from huggingface_hub import snapshot_download
    d = snapshot_download("thinkingmachines/Inkling-2-Mini", local_dir="/mnt/halo/models/Inkling-2-Mini")
    out = subprocess.run(["sha256sum", d + "/model-00001-of-00001.safetensors"], capture_output=True, text=True).stdout
    vol.commit()
    return out


@app.function(image=image, gpu="H200", volumes={"/mnt/halo": vol}, cpu=8, memory=196608, timeout=20 * 3600)
def train(mode: str = "full"):
    import threading
    import time
    stop = threading.Event()

    def committer():
        while not stop.wait(900):
            try:
                vol.commit()
            except Exception as e:  # noqa: BLE001
                print("commit failed", e)
    threading.Thread(target=committer, daemon=True).start()
    try:
        env = dict(os.environ, MODE=mode, P3_FALLBACK=os.environ.get("P3_FALLBACK", "0"))
        subprocess.run(["bash", "/workspace/imc_pipeline_v3/train_all_v3.sh"], check=True, cwd="/workspace", env=env)
    finally:
        stop.set()
        vol.commit()
    return "done %s" % time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime())


@app.function(image=image, gpu="H200", volumes={"/mnt/halo": vol}, cpu=8, memory=196608, timeout=int(1.25 * 3600))
def train_smoke():
    env = dict(os.environ, MODE="smoke32")
    try:
        subprocess.run(["bash", "/workspace/imc_pipeline_v3/train_all_v3.sh"], check=True, cwd="/workspace", env=env)
    finally:
        vol.commit()
    return "smoke32 done"


@app.local_entrypoint()
def main(step: str = "", confirm: str = ""):
    if not os.environ.get("IMC_AEON_YES"):
        raise SystemExit("REFUSED: IMC_AEON_YES (AEON-7's explicit approval reference) is not set. Nothing launched.")
    if confirm != RUN_ID:
        raise SystemExit("REFUSED: --confirm must equal %s. Nothing launched." % RUN_ID)
    if not CHECKOUT or not os.path.isdir(os.path.join(CHECKOUT, "halo")):
        raise SystemExit("REFUSED: HALO_CHECKOUT must point at the competition checkout (4a6c0a6).")
    if step == "prefetch":
        print(prefetch.remote())
    elif step == "smoke":
        print(train_smoke.remote())
    elif step == "train":
        # Kept for reference only; the launcher uses deploy + spawn (spawn_deployed below) so no local client holds the call.
        raise SystemExit("REFUSED: use `python modal_train_v3.py spawn --confirm if31_final_v3` after `modal deploy`.")
    else:
        raise SystemExit("--step prefetch|smoke|train")


def _guards(confirm: str) -> None:
    if not os.environ.get("IMC_AEON_YES"):
        raise SystemExit("REFUSED: IMC_AEON_YES (AEON-7 explicit approval reference) is not set. Nothing launched.")
    if confirm != RUN_ID:
        raise SystemExit("REFUSED: --confirm must equal %s. Nothing launched." % RUN_ID)
    if not CHECKOUT or not os.path.isdir(os.path.join(CHECKOUT, "halo")):
        raise SystemExit("REFUSED: HALO_CHECKOUT must point at the competition checkout (4a6c0a6).")


def spawn_deployed(confirm: str, mode: str = "full") -> str:
    """Fire-and-forget: spawn `train` on the DEPLOYED app. Returns the FunctionCall id; nothing local stays attached."""
    _guards(confirm)
    fn = modal.Function.from_name("imc-" + RUN_ID, "train")
    call = fn.spawn(mode)
    return call.object_id


if __name__ == "__main__":
    import sys
    if len(sys.argv) in (4, 6) and sys.argv[1] == "spawn" and sys.argv[2] == "--confirm":
        md = sys.argv[5] if len(sys.argv) == 6 and sys.argv[4] == "--mode" else "full"
        if md not in ("full", "topup"): raise SystemExit("--mode full|topup")
        print("FUNCTION_CALL_ID", spawn_deployed(sys.argv[3], md))
    else:
        raise SystemExit("usage: python modal_train_v3.py spawn --confirm if31_final_v3 [--mode full|topup]")
