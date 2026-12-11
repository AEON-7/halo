#!/bin/bash
# run_all.sh TAG URL  -> full suite against one OpenAI-compatible vLLM serve of ONE model (base or ours).
# Seeds: math 3 samples (request seeds 1000-1002), v4 holdouts seed 0, IFEval seed 0, tool-JSON seed 0.
# Needs python3 with: requests-free stdlib client; for run_v4.py the executor python (EVAL_PY) needs numpy scipy rdkit cadquery openmm vina meeko + ngspice on PATH
# (those packages are NOT in the Halo image: see ../docs/EVAL_ENV.md).  For run_ifeval.py: lm_eval's ifeval checker (pip install lm_eval[ifeval]).
set -euo pipefail
TAG=$1; URL=$2; cd "$(dirname "$0")"; mkdir -p results
PY=${PY:-python3}
[ -f results/$TAG.tooljson.s0.summary.json ] && [ -z "${RERUN:-}" ] && echo "tooljson cached" || $PY run_tooljson.py "$URL" "$TAG" 0
CONC=${CONC:-48} $PY score.py "$URL" "${TAG}_math" 8192 "${CONC:-48}" 3
CONC=${CONC:-48} $PY run_v4.py "$URL" "$TAG" 0
CONC=${CONC:-48} $PY run_ifeval.py "$URL" "$TAG" 0
echo "ALLDONE $TAG"
