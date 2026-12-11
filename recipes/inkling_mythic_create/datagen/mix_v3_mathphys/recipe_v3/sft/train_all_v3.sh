#!/bin/bash
# mix_v3 SFT driver (runs INSIDE the Halo hopper-1.3.0 image, checkout at /workspace). STAGED, NOT RUN.
#   MODE=full   : stock -> P1 (8192) -> merge -> P2 (16384) -> merge -> P3 (32768, or 24576 if P3_FALLBACK=1) -> merge -> merged/if31_final_v3
#   MODE=topup  : merged/if31_final_v2 -> TOPUP16 (16384) -> merge -> TOPUP32 (32768) -> merge -> merged/if31_final_v3   (our cheaper run)
#   MODE=smoke32: 6 steps at 32768 on the longest packed rows from merged/if31_final_v2 (memory + s/step), nothing merged
# Seeds fixed in the configs (seed 42, data_seed 42).
set -euo pipefail
CFG_DIR=${CFG_DIR:-/workspace/imc_pipeline_v3}; MODE=${MODE:-full}
cd /workspace
python -c "import halo,sys; print('halo from', halo.__file__); sys.exit(0 if halo.__file__.startswith('/workspace/') else 1)"
last_ckpt() { local d=$1; [ -f "$d/adapter_model.safetensors" ] && { echo "$d"; return; }; ls -d "$d"/checkpoint-* | sort -t- -k2 -n | tail -1; }
stage() {  # cfg ckpt_dir merged_out
  python scripts/training/sft.py "$CFG_DIR/$1"
  local C; C=$(last_ckpt "/mnt/halo/checkpoints/$2")
  python scripts/after_training/merge_peft_adapters.py --adapter_dir "$C" --output_dir "/mnt/halo/merged/$3"
  echo "STAGE_DONE $1 -> $C -> merged/$3"
}
nvsmi() { nvidia-smi --query-gpu=memory.used,memory.total --format=csv,noheader || true; }
case "$MODE" in
  smoke32)
    python scripts/training/sft.py "$CFG_DIR/cfg_smoke_p3_32k.yaml"; nvsmi; echo "SMOKE32_DONE"; exit 0 ;;
  full)
    stage cfg_phase1_v3.yaml if31_final_v3_p1 if31_final_v3_p1
    stage cfg_phase2_v3.yaml if31_final_v3_p2 if31_final_v3_p2
    if [ "${P3_FALLBACK:-0}" = "1" ]; then stage cfg_phase3_v3_24k_fallback.yaml if31_final_v3_p3 if31_final_v3
    else stage cfg_phase3_v3_32k.yaml if31_final_v3_p3 if31_final_v3; fi ;;
  topup)
    stage cfg_topup16_v3.yaml if31_topup16_v3 if31_topup16_v3
    stage cfg_topup32_v3.yaml if31_topup32_v3 if31_final_v3 ;;
  *) echo "MODE must be full|topup|smoke32"; exit 2 ;;
esac
echo "TRAIN_ALL_V3_DONE mode=$MODE merged=/mnt/halo/merged/if31_final_v3"
