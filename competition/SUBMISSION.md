# Submission

## Track

- Track: ft-inkling
- Model: thinkingmachines/Inkling-2-Mini (same value as extra.model in submission.yaml)
- Category (optimization tracks): n/a (post-training track)
- Reference row (optimization tracks): n/a
- Best-use tracks: modal, openrouter   <!-- TODO(ÆON): confirm -->
- Team lead: @AEON-7
- Branch of the public fork that holds the final code: submission-v5_2   <!-- TODO(go-live): the exact branch pushed to AEON-7/halo -->

## What changed and why

Inkling-2-Mini was post-trained from stock with Halo (pinned competition commit `4a6c0a6`, image `halo:hopper-1.3.0`, one H200, seed 42) in one linear pipeline: staged SFT (8k, then 16k, then long-form at 16k windows) -> SMPO on 2,556 preference pairs (v4) -> offline GRPO anchored on v4 (279 verifier-scored groups, `kl_beta` 0.08, reference = v4) = **v5.2**. Every stage is an attention-only LoRA over the frozen MoE experts, merged into the weights. The training data comes only from license-clean generators (DeepSeek, MiMo, Qwen3-Coder, stock Inkling); math, physics, simulation and CAD answers are machine-verified and the set is decontaminated against every eval. The goal is a model that finishes what it builds (interactive simulations, apps, CAD) inside its token budget, returns tool calls as bare JSON, and answers without a thinking block when asked to (`reasoning_effort=0`). All code is under `recipes/inkling_mythic_create/`; Halo itself is unchanged.

## Result

Base model and ours were generated in the **same Modal job** (vLLM v0.35.0 on H200, `--max-model-len 20480`, identical request file, temperature 0.6, top_p 0.95, 3 seeds per suite), and scored locally by deterministic verifiers. Headline: Pathfinder build tasks (30 held-out HTML5/Python tasks x 3 seeds) **0.3667 -> 0.5222** (fractal apps 0.1111 -> 0.4444, physics simulations 0.2778 -> 0.5, games 0.5556 -> 0.8333; crypto 0.5556 -> 0.4444). Tool-call strict bare JSON 0.5658 -> 1.0 (prompts from the training distribution). `reasoning_effort=0` obeyed (no thinking block) 0.0 -> 1.0 over 80 runs. Complex CAD 0.0556 -> 0.0833, watertight STLs 0.0833 -> 0.1944. Ties: CadQuery-32 0.375 -> 0.3646, GSM8K+MATH-500 0.88 -> 0.8883. Regressions we report as-is: IFEval prompt-level strict 0.8811 -> 0.8269 and Native CAD/SPICE at effort 0 0.1 -> 0.0333. Every measured point is in `submission.yaml` (`result.points`); per-seed values, std and paired-bootstrap CIs are in `recipes/inkling_mythic_create/eval_v5_2/results/MATCHED_SCORECARD.md`, raw generations in `eval_v5_2/results/raw/`. A same-seed visual showcase (video, comparison boards, live HTML5 apps, STL files) accompanies the writeup.

## How to reproduce

```bash
bash recipes/inkling_mythic_create/reproduce.sh
```

One H200, about 565 minutes (P1 5.8 h, P2 1.3 h, P3 1 h, SMPO 0.8 h, offline GRPO 0.7 h). Reads the base model and `AEON-7/Inkling-Mythic-Create-Data-v4` from the Hub. Eval: `bash recipes/inkling_mythic_create/eval_v5_2/eval.sh <MODEL_URL> <TAG>` against a vLLM serve of each model (`--max-model-len 20480`). Details: `recipes/inkling_mythic_create/REPRODUCE.md`.

## What it builds on

thinkingmachines/Inkling-2-Mini; whitecircle/halo at 4a6c0a6; bigcode/self-oss-instruct-sc2-exec-filter-50k; Mol-Instructions, BindingDB, Materials Project, UniProt, Reactome, Mathlib4, CPython stdlib, Caselaw Access Project (full list in `builds_on`).

## Limits

Experts are unchanged from stock (attention-only LoRA); trained context is 16k, not 32k (activation offload fails at the pinned commit); IFEval strict drops and hits the 16k cap more often; CadQuery-32 and math are ties once both models get the same larger budget; Native CAD/SPICE at effort 0 is lower; tool-JSON prompts are seen-distribution and direct-mode obedience is a trained behaviour; the headline suite was chosen after the matched run (all suites are reported); no knowledge benchmark yet.

## Acknowledgment

- Rules read and accepted by: <!-- TODO(ÆON, personally): @AEON-7, YYYY-MM-DD -->
