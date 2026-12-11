#!/bin/bash
# mix_v3 SFT launcher. STAGED, NOT RUN. Spends Modal credit: needs ÆON's explicit yes (IMC_AEON_YES).
#   STEP=smoke32 : 32k memory smoke only (~$3-4).   STEP=topup : top-up from merged/if31_final_v2.   STEP=full : stock -> P1 -> P2 -> P3.
set -euo pipefail
: "${IMC_AEON_YES:?REFUSED: set IMC_AEON_YES to the AEON-7 approval reference}"
: "${HALO_CHECKOUT:?set HALO_CHECKOUT to the 4a6c0a6 checkout}"; : "${MIX_V3:?set MIX_V3 to the built final_v3 dir (build_mix_v3.py output)}"
HERE=$(cd "$(dirname "$0")" && pwd); STEP=${STEP:-smoke32}
[ "$(git -C "$HALO_CHECKOUT" rev-parse HEAD)" = "4a6c0a60420262c1da8de11b32277a0d1bc1581b" ] || { echo "checkout is not 4a6c0a6"; exit 1; }
(cd "$MIX_V3" && sha256sum -c --quiet SHA256SUMS) || { echo "final_v3 SHA256SUMS mismatch"; exit 1; }
python3 "$HERE/../estimate_v3.py"
read -r -p "Type the run id (if31_final_v3) to launch STEP=$STEP on Modal: " ans; [ "$ans" = "if31_final_v3" ] || exit 1
case "$STEP" in
  smoke32) FILES="smoke_p3_longest.jsonl" ;;
  topup)   FILES="topup16_v3.jsonl phase3_le32k_v3.jsonl phase3_le24k_v3.jsonl" ;;
  full)    FILES="phase1_le8k_v3.jsonl phase2_mix_v3.jsonl phase3_le32k_v3.jsonl phase3_le24k_v3.jsonl" ;;
  *) echo "STEP must be smoke32|topup|full"; exit 2 ;;
esac
for f in $FILES; do modal volume put --force halo-runs "$MIX_V3/$f" "/data/final_v3/$f"; done
if [ "$STEP" = smoke32 ]; then modal run "$HERE/modal_train_v3.py" --step smoke --confirm if31_final_v3; exit 0; fi
modal deploy "$HERE/modal_train_v3.py"
python3 "$HERE/modal_train_v3.py" spawn --confirm if31_final_v3 --mode "$STEP"
echo "launched imc-if31_final_v3 mode=$STEP; monitor: modal app logs imc-if31_final_v3 ; stop: modal app stop imc-if31_final_v3"
