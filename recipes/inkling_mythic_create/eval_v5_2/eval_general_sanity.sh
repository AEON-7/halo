#!/bin/bash
# LEGACY 8-suite general-capability harness (kept for reference; the judged one-command eval is eval.sh = Mythic-Create 4-area benchmark (earlier benchmark)). Usage: bash recipes/inkling_mythic_create/eval_v5_2/eval_general_sanity.sh <MODEL_URL> <TAG>
# Scores whatever model is served at MODEL_URL (OpenAI-compatible vLLM /v1 endpoint, served model name "Inkling-2-Mini").
# Run it once against the base model and once against ours, on the same serve settings:
#   base: thinkingmachines/Inkling-2-Mini        ours: AEON-7/Inkling-Mythic-Create (main = v5.2)
# Serve (as measured: vLLM v0.35.0, 1x H200):
#   vllm serve <MODEL> --served-model-name Inkling-2-Mini --tensor-parallel-size 1 --language-model-only --max-model-len 20480 \
#        --max-num-seqs 256 --gpu-memory-utilization 0.90 --enable-prefix-caching --limit-mm-per-prompt '{"image":0}'
# --max-model-len 20480 is required: IFEval, Pathfinder and Complex CAD use max_tokens 16384.
# 3 seeds inside (5 for the two direct-mode suites), identical request bodies for both models (jobs/eval_jobs_matched.jsonl):
#   IFEval 541 x seeds 1000-1002 @16384 | GSM8K+MATH-500 200 x 1000-1002 @8192 | Tool-JSON 76 x 1000-1002 @2048
#   Pathfinder 30 x 801-803 @16384 | CadQuery-32 32 x 601-603 @12288 | Complex CAD 12 x 901-903 @16384
#   direct_eda 10 x 401-405 @4096 (effort 0) | Native CAD/SPICE 6 x 501-505 @8192 (effort 0)
#   temperature 0.6, top_p 0.95, skip_special_tokens false, reasoning_effort 0.9 (0.0 for direct-mode suites and effort-0 tool prompts)
# Needs: requirements_eval.txt (pip), ngspice on PATH, and Chromium for Playwright (python -m playwright install chromium).
set -euo pipefail
URL=${1:?usage: eval.sh MODEL_URL TAG}; TAG=${2:-model}; H="$(cd "$(dirname "$0")" && pwd)"
PY=${PY:-python3}
$PY "$H/src/gen_client.py" "$URL" "$TAG" "${CONC:-128}"
bash "$H/score.sh" "$TAG"
echo "EVAL_DONE $TAG -> $H/results/"
