#!/bin/bash
# score.sh TAG : deterministic local scoring of results/raw/TAG_raw.jsonl (no model calls; a local replay server feeds the saved outputs
# to the unmodified text scorers, keyed by sha256([messages, seed, max_tokens, reasoning_effort])).
# Compare two tags afterwards:  python3 src/aggregate.py results BASE_TAG OUR_TAG results/scorecard.json
set -uo pipefail
TAG=${1:?usage: score.sh TAG}; H="$(cd "$(dirname "$0")" && pwd)"; PY=${PY:-python3}; PORT=${PORT:-18400}
RES=$H/results; cd "$H"
$PY src/replay_server.py "$RES/raw/${TAG}_raw.jsonl" $PORT > "$RES/replay_${TAG}.log" 2>&1 & RP=$!
sleep 4; URL=http://127.0.0.1:$PORT
$PY src/seed_results.py "$TAG"
mkdir -p "$RES/ab"; cd "$RES/ab"
for S in 0 1 2; do MAXTOK=2048 $PY "$H/text/run_tooljson.py" $URL "$TAG" $S; done
$PY "$H/text/score.py" $URL "${TAG}_math" 8192 48 3
for S in 0 1 2; do CONC=1 MAXTOK=16384 $PY "$H/text/run_ifeval.py" $URL "$TAG" $S; done
cd "$H"
$PY verifiers/cad32_3dprint/run_cad32.py --tag "$TAG" --seeds 601,602,603 --workers 3 --results "$RES/cad32/results"
$PY verifiers/cad_complex/run_complex.py --tag "$TAG" --seeds 901,902,903 --workers 3 --results "$RES/cad_complex/results"
$PY verifiers/native_cad_spice/run_native.py --tag "$TAG" --seeds 501,502,503,504,505 --reprocess --workers 3 --results "$RES/native/results"
$PY verifiers/direct_eda_test/run_side_by_side.py --tag "$TAG" --seeds 401,402,403,404,405 --reprocess --workers 3 --results "$RES/direct_eda/results"
$PY verifiers/pathfinder_5cat/run_pf.py --tag "$TAG" --seeds 801,802,803 --workers 3 --results "$RES/pathfinder/results"
kill $RP 2>/dev/null; echo "replay misses: $(grep -c MISS "$RES/replay_${TAG}.log")"
