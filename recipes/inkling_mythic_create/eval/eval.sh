#!/bin/bash
# THE ONE EVAL COMMAND (finetune.eval_command):   bash recipes/inkling_mythic_create/eval/eval.sh <MODEL_URL> <TAG>
# Scores whatever model is served at MODEL_URL (an OpenAI-compatible vLLM /v1 endpoint, served model name "Inkling-2-Mini").
# Run it once against the base model and once against ours:
#   base: thinkingmachines/Inkling-2-Mini         ours: AEON-7/Inkling-Mythic-Create
# Serving recipe (vLLM Inkling-2-Mini build, the Halo Inkling-2 vLLM image from `whitehalo setup --with-vllm-inkling2`, or vllm/vllm-openai:inkling-2-mini):
#   vllm serve <MODEL> --served-model-name Inkling-2-Mini --tensor-parallel-size 1 --language-model-only --max-model-len 16384 \
#        --no-enable-prefix-caching --limit-mm-per-prompt '{"image":0}'
# Prints a JSON summary per benchmark under results/<TAG>.*.summary.json.
exec bash "$(dirname "$0")/run_all.sh" "${2:-model}" "${1:?usage: eval.sh MODEL_URL TAG}"
