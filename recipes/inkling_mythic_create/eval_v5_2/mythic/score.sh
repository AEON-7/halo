#!/bin/bash
# score.sh TAG : deterministic local scoring of results/raw/TAG_raw.jsonl (no model calls). Every one of the 480 jobs is scored; a missing or
# errored generation counts as a fail. Then:  python3 src/aggregate_trackB.py BASE_TAG OUR_TAG  -> MYTHIC_SCORECARD.md / mythic_scorecard.json
set -euo pipefail
TAG=${1:?usage: score.sh TAG}; H="$(cd "$(dirname "$0")" && pwd)"; PY=${PY:-python3}
export MYTHIC_PY=${MYTHIC_PY:-$(command -v $PY)}
RAW="$H/results/raw/${TAG}_raw.jsonl"
[ -f "$RAW" ] || { [ -f "$RAW.gz" ] && gunzip -k "$RAW.gz"; }
$PY "$H/src/score_trackB.py" --raw "$RAW" --tag "$TAG" --workers ${WORKERS:-3}
