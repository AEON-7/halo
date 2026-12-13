#!/bin/bash
# THE ONE EVAL COMMAND (finetune.eval_command):  bash recipes/inkling_mythic_create/eval_v7/eval.sh <MODEL_URL> <TAG> [OUT]
# Eval v7 FINAL: a fresh, frozen B1-B5 benchmark (190 unseen prompts x seeds 2001-2003 = 570 requests per model). No CAD / OCCT dependencies.
#   B1 interactive science dashboards   40 prompts @16384, reasoning_effort 0.9  (headless Chrome: sliders re-draw, lab.compute matches the physics)
#   B2 direct SVG diagrams              40 prompts @2048,  reasoning_effort 0.0  (SVG parses + renders + required elements; strict = no thinking block AND pass)
#   B3 direct data: SQL/regex/extract   40 prompts @2048,  reasoning_effort 0.0  (sqlite3 / sandboxed Python vs reference)
#   B4 unseen tool calling              40 prompts @2048,  reasoning_effort 0.0  (JSON parse + JSON Schema + argument checks)
#   B5 playable HTML5 games             30 prompts @16384, reasoning_effort 0.9  (headless Chrome: real key/mouse input read back from live game state)
# Scores the model served at MODEL_URL (OpenAI-compatible /v1, served model name "Inkling-2-Mini"). TAG must be stock or v5_2 (the aggregator compares the two).
# Run once per model with identical serve settings (as measured: vLLM v0.35.0, 1x H200 per container):
#   vllm serve <MODEL> --served-model-name Inkling-2-Mini --tensor-parallel-size 1 --language-model-only --max-model-len 20480 \
#        --max-num-seqs 256 --gpu-memory-utilization 0.90 --enable-prefix-caching --limit-mm-per-prompt '{"image":0}'
#   base: thinkingmachines/Inkling-2-Mini     ours: AEON-7/Inkling-Mythic-Create @ 6af0d616 (same weights as db35e6f0)
# Then: python3 recipes/inkling_mythic_create/eval_v7/aggregate_dir.py <OUT>   -> <OUT>/summary.json (per-block pass, CIs, W/L/T, obedience, thinking-allowed)
# Outputs go to OUT (default /tmp/inkling_eval_v7), outside the repository tree. Request generation is stdlib-only.
# Scoring needs Python with numpy, Pillow and playwright, and a Chrome/Chromium binary (CHROME_PATH, /usr/bin/google-chrome, or Playwright's own Chromium).
# Re-score the measured run without a GPU: python3 run_score.py --raw results/raw/eval_v7_stock_raw.jsonl.gz --tag stock --rdir <OUT>/results (same for v5_2).
set -euo pipefail
URL=${1:?usage: eval.sh MODEL_URL TAG [OUT]}; TAG=${2:?TAG = stock or v5_2}; OUT=${3:-/tmp/inkling_eval_v7}
H="$(cd "$(dirname "$0")" && pwd)"; PY=${PY:-python3}; mkdir -p "$OUT/results"
$PY "$H/gen_client.py" "$URL" "$TAG" "$OUT" "${CONC:-128}"
$PY "$H/run_score.py" --raw "$OUT/raw/${TAG}_raw.jsonl" --tag "$TAG" --rdir "$OUT/results"
echo "EVAL_DONE $TAG -> $OUT/results/scores_${TAG}.jsonl"
