# Submission

## Track

- Track: ft-inkling
- Model: thinkingmachines/Inkling-2-Mini (same value as extra.model in submission.yaml)
- Category (optimization tracks): n/a (post-training track)
- Reference row (optimization tracks): n/a
- Best-use tracks: modal, openrouter   <!-- TODO(ÆON): confirm -->
- Team lead: @AEON-7
- Branch of the public fork that holds the final code: submission-v4   <!-- TODO(go-live): the exact branch pushed to AEON-7/halo -->

## What changed and why

Inkling-2-Mini was post-trained from stock with Halo (pinned competition commit `4a6c0a6`, image `halo:hopper-1.3.0`, one H200, seed 42): attention-only LoRA over the frozen MoE experts, staged SFT (8k, then 16k, then long-form at 16k windows), then SMPO on 2,556 preference pairs. The training data is 59.8k license-clean rows (DeepSeek, MiMo, Qwen3-Coder and stock-Inkling generators only) whose math, physics, simulation and molecule answers are machine-verified, decontaminated to zero collisions. The goal is a model that finishes hard reasoning instead of looping or timing out, and that returns tool calls as bare JSON. All code is under `recipes/inkling_mythic_create/`; Halo itself is unchanged.

## Result

Headline: GSM8K+MATH-500 sample (200 items x 3 seeds, T=0.6, reasoning_effort 0.9, max 8192 tokens, vLLM on GB10): **0.845 stock -> 0.908 ours**, loop rate 5.8% -> 1.3%, client timeouts 32 -> 0, mean output 969 -> 742 tokens. Tool-call strict bare-JSON pass: 56.6% -> 100% (prompts come from the training distribution). IFEval prompt-level strict: stock 87.4% -> ours 81.1% (a 6.3-point regression we report as-is); fresh in-distribution holdouts (`eval_v4`): 20.1% -> 25.4%. Full tables with CIs and caveats: `recipes/inkling_mythic_create/EVAL_V4.md`. Same-seed head-to-head showcase with disclosed selection: `recipes/inkling_mythic_create/showcase/curated/SHOWCASE.md`. Measured points are in `submission.yaml` (`result.points`); raw outputs in `recipes/inkling_mythic_create/eval/results/`. <!-- TODO-FINAL: refresh every number from the clean rerun; state no number the manifest does not hold. -->

## How to reproduce

```bash
bash recipes/inkling_mythic_create/reproduce.sh
```

One H200 (measured on H200), about 520 minutes (P1 5.8 h, P2 1.3 h, P3 1 h, SMPO 0.8 h). Reads the base model and `AEON-7/Inkling-Mythic-Create-Data-v4` from the Hub. Eval: `bash recipes/inkling_mythic_create/eval/eval.sh <MODEL_URL> <TAG>`.

## What it builds on

thinkingmachines/Inkling-2-Mini; whitecircle/halo at 4a6c0a6; bigcode/self-oss-instruct-sc2-exec-filter-50k; Mol-Instructions, BindingDB, Materials Project, UniProt, Reactome, Mathlib4, CPython stdlib, Caselaw Access Project (full list in `builds_on`).

## Limits

Experts are unchanged from stock (attention-only LoRA); trained context is 16k, not 32k (activation offload fails at the pinned commit); offline GRPO was cut for budget; headline math sample is 200 items; no knowledge benchmark yet; IFEval drops 6.3 points; on the math sample, excluding stock's 32 timeouts the accuracy gap is about +1.5 points (the large effect is loop/timeout rate).

## Acknowledgment

- Rules read and accepted by: <!-- TODO(ÆON, personally): @AEON-7, YYYY-MM-DD -->
