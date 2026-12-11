#!/bin/bash
# launch_post_sft_v3.sh - STAGED, NOT RUN. Spends Modal money: requires AEON's explicit yes (IMC_AEON_YES=<approval ref>).
# Uploads v3 Stage A pairs (v2 + mix_v3) + v3 Stage B prompts (v2 + mix_v3, sim prompts generated to 8192) to volume
# halo-runs, deploys imc-if31_post_sft_v3, spawns the orchestrator. STAGES=A | A,B. Teardown: modal app stop imc-if31_post_sft_v3
set -euo pipefail
: "${IMC_AEON_YES:?REFUSED: IMC_AEON_YES (AEON explicit approval ref) not set. Nothing launched.}"
: "${HALO_CHECKOUT:?REFUSED: HALO_CHECKOUT (4a6c0a6 checkout) not set}"
: "${MIX_V3:?set MIX_V3 to the built final_v3 dir (build_mix_v3.py output)}"
STAGES=${STAGES:-A,B}
HERE=$(cd "$(dirname "$0")" && pwd)
MODAL=${MODAL:-/var/tmp/modalvenv/bin/modal}
[ "$(git -C "$HALO_CHECKOUT" rev-parse HEAD)" = 4a6c0a60420262c1da8de11b32277a0d1bc1581b ] || { echo "REFUSED: checkout not 4a6c0a6"; exit 2; }
PA=${PAIRS:-$MIX_V3/pairs_train_v3.jsonl}; PB=${PROMPTS:-$MIX_V3/prompts_train_v3.jsonl}
(cd "$MIX_V3" && sha256sum -c --quiet SHA256SUMS) || { echo "REFUSED: final_v3 SHA256SUMS mismatch"; exit 2; }
python3 "$HERE/../estimate_v3.py" || true
$MODAL volume ls halo-runs merged/if31_final_v3 >/dev/null || { echo "REFUSED: merged/if31_final_v3 missing on volume (run the v3 SFT first)"; exit 3; }
$MODAL volume put -f halo-runs "$PA" data/post_sft_v3/stageA/pairs_train_v3.jsonl
$MODAL volume put -f halo-runs "$PB" data/post_sft_v3/stageB/prompts_train_v3.jsonl
cd "$HERE"
$MODAL deploy modal_post_sft_v3.py
python3 modal_post_sft_v3.py spawn --confirm if31_post_sft_v3 --stages "$STAGES"
echo "SPAWNED. Monitor: $MODAL app logs imc-if31_post_sft_v3 ; stop: $MODAL app stop imc-if31_post_sft_v3"
