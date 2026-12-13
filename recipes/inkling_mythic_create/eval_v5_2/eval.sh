#!/bin/bash
# THE ONE EVAL COMMAND (finetune.eval_command):  bash recipes/inkling_mythic_create/eval_v5_2/eval.sh <MODEL_URL> <TAG>
# Mythic-Create eval v5.2: a frozen, held-out, 4-pillar benchmark of the capabilities v5.2 adds (160 prompts x 3 seeds = 480 requests per model):
#   P1 interactive HTML5 fractals, generative visuals & playable games  36 prompts x seeds 801-803 @16384, reasoning_effort 0.9  (headless Chrome checks)
#   P2 executable physics & math simulations                           24 prompts x seeds 801-803 @16384, reasoning_effort 0.9  (analytic / invariant checks)
#   P3 agentic tool calls on 60 new schemas, no formatting hints        60 prompts x seeds 1001-1003 @2048, reasoning_effort 0.0 (json.loads + JSON Schema + argument checks)
#   P4 low-latency direct mode: Python / SVG / SQL-regex-CSV tasks      40 prompts x seeds 1101-1103 @2048, reasoning_effort 0.0 (unit tests / XML geometry / SQLite)
# Scores whatever model is served at MODEL_URL (OpenAI-compatible /v1 endpoint, served model name "Inkling-2-Mini"). Run it once on the base model and
# once on ours with the same serve settings, then compare:
#   python3 recipes/inkling_mythic_create/eval_v5_2/mythic/src/aggregate_trackB.py <BASE_TAG> <OUR_TAG>   -> mythic/results/MYTHIC_SCORECARD.md + mythic_scorecard.json
#   base: thinkingmachines/Inkling-2-Mini        ours: AEON-7/Inkling-Mythic-Create (main = v5.2, commit db35e6f0)
# Serve (as measured: vLLM v0.35.0, 1x H200):
#   vllm serve <MODEL> --served-model-name Inkling-2-Mini --tensor-parallel-size 1 --language-model-only --max-model-len 20480 \
#        --max-num-seqs 256 --gpu-memory-utilization 0.90 --enable-prefix-caching --limit-mm-per-prompt '{"image":0}'
# --max-model-len 20480 is required (P1/P2 use max_tokens 16384). Request bodies are identical for both models: mythic/jobs/trackB_jobs.jsonl
# (temperature 0.6, top_p 0.95, skip_special_tokens false). Generation takes ~6 min per model on one H200; scoring is local and deterministic.
# Needs: requirements_eval.txt (pip) and Chromium for Playwright (python -m playwright install --with-deps chromium; or set CHROME_PATH=/path/to/chrome).
# Re-score the saved generations of the measured run without a GPU: gunzip -k mythic/results/raw/*.gz, then  bash mythic/score.sh stock ; bash mythic/score.sh v5_2
# (the earlier 8-suite general-capability harness is kept as eval_general_sanity.sh; it is not part of this command)
set -euo pipefail
URL=${1:?usage: eval.sh MODEL_URL TAG}; TAG=${2:-model}; H="$(cd "$(dirname "$0")" && pwd)"; M="$H/mythic"
PY=${PY:-python3}
$PY "$M/src/gen_client.py" "$URL" "$TAG" "${CONC:-128}"
bash "$M/score.sh" "$TAG"
echo "EVAL_DONE $TAG -> $M/results/$TAG/records.jsonl"
