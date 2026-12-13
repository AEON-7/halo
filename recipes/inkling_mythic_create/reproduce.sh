#!/bin/bash
# Inkling-Mythic-Create v5.2: FULL retrain from stock Inkling-2-Mini -> SFT P1-P3 -> SMPO (v4) -> Offline GRPO (v5.2).  ONE command (run.command):
#     bash recipes/inkling_mythic_create/reproduce.sh
# Run it from the root of this checkout, INSIDE the public Halo Hopper image (public.ecr.aws/whitecircle/halo:hopper-1.3.0) on ONE H200 (141 GB),
# checkout mounted at /workspace (e.g. `whitehalo shell` from the checkout root, then run the line above).
# Reads the base model and all training data from the HuggingFace Hub (public): thinkingmachines/Inkling-2-Mini and
# AEON-7/Inkling-Mythic-Create-Data-v4 (configs phase1, phase2, phase3, smpo_pairs, grpo_optB_rep8). Seed 42 / data_seed 42 in every config.
# Wall clock on 1x H200 (measured): P1 ~5.8 h (440 steps), P2 ~1.3 h (92), P3 ~1.0 h (72), SMPO ~0.8 h (313), Offline GRPO ~0.7 h (279) => ~9.6 h total. No Modal, no tokens except HF_TOKEN if the repos are still private.
# Output: merged/if_final_v5_2 (== AEON-7/Inkling-Mythic-Create @ main, v5.2).  v4: merged/if_final_v4_smpo (== branch/tag v4-locked).  SFT-only: merged/if_final_v4 (== branch/tag sft-v4).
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
stage scripts/training/preference/smpo.py smpo.yaml if_final_v4_smpo if_final_v4_smpo   # SFT merge -> SMPO (2,556 pairs)  => v4 (tag v4-locked)
stage scripts/training/grpo/offline.py ogrpo_v5_2.yaml if_v5_2_grpo if_final_v5_2   # v4 merge -> Offline GRPO (279 groups, kl_beta 0.08, ref = v4)  => FINAL model (v5.2)
echo "REPRODUCE_DONE merged/if_final_v5_2"
