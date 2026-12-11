#!/bin/bash
# Inkling-Mythic-Create: FULL retrain from stock Inkling-2-Mini, then SMPO.  ONE command (run.command):
#     bash recipes/inkling_mythic_create/reproduce.sh
# Run it from the root of this checkout, INSIDE the public Halo Hopper image (public.ecr.aws/whitecircle/halo:hopper-1.3.0) on ONE H200 (141 GB),
# checkout mounted at /workspace (e.g. `whitehalo shell` from the checkout root, then run the line above).
# Reads the base model and all training data from the HuggingFace Hub (public): thinkingmachines/Inkling-2-Mini and
# AEON-7/Inkling-Mythic-Create-Data-v4 (configs phase1, phase2, phase3, smpo_pairs). Seed 42 / data_seed 42 in every config.
# Wall clock on 1x H200 (measured): P1 ~5.8 h (440 steps), P2 ~1.3 h (92), P3 ~1.0 h (72), SMPO ~0.8 h (313) => ~9 h total. No Modal, no tokens except HF_TOKEN if the repos are still private.
# Output: merged/if_final_v4_smpo  (== AEON-7/Inkling-Mythic-Create @ main).  SFT-only: merged/if_final_v4 (== branch/tag sft-v4).
set -euo pipefail
cd "$(dirname "$0")/../.."          # repo root
CFG=recipes/inkling_mythic_create/configs
export PYTORCH_CUDA_ALLOC_CONF=${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}
python -c "import halo,sys; print('halo from', halo.__file__); sys.exit(0 if halo.__file__.startswith('/workspace/') else 1)"
last_ckpt() { local d=$1; [ -f "$d/adapter_model.safetensors" ] && { echo "$d"; return; }; ls -d "$d"/checkpoint-* | sort -t- -k2 -n | tail -1; }
stage() {  # script cfg ckpt_dir merged_out
  echo "STAGE_START $2 $(date -u +%H:%M:%S)"; nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader || true
  python "$1" "$CFG/$2"
  local C; C=$(last_ckpt "checkpoints/$3")
  python scripts/after_training/merge_peft_adapters.py --adapter_dir "$C" --output_dir "merged/$4"
  echo "STAGE_DONE $2 -> $C -> merged/$4 $(date -u +%H:%M:%S)"
}
stage scripts/training/sft.py p1_8k.yaml  if_final_v4_p1   if_final_v4_p1      # stock      -> P1 (<=8k rows, 8192 window)
stage scripts/training/sft.py p2_16k.yaml if_final_v4_p2   if_final_v4_p2      # P1 merge   -> P2 (8k-16k + replay, 16384 window)
stage scripts/training/sft.py p3_16k.yaml if_final_v4_p3   if_final_v4         # P2 merge   -> P3 (long-form, 16384 window, no offload)  => SFT-only model
stage scripts/training/preference/smpo.py smpo.yaml if_final_v4_smpo if_final_v4_smpo   # SFT merge -> SMPO (2,556 pairs)  => FINAL model
echo "REPRODUCE_DONE merged/if_final_v4_smpo"
