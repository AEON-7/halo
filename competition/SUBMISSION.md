# Submission

## Track

- Track: ft-inkling
- Model: thinkingmachines/Inkling-2-Mini (same value as extra.model in submission.yaml)
- Category (optimization tracks): n/a (post-training track)
- Reference row (optimization tracks): n/a
- Best-use tracks: modal, openrouter
- Team lead: @AEON-7
- Writeup (public HF Space, no sign-in): https://huggingface.co/spaces/AEON-7/inkling-mythic-create-halo
- X post: X_POST_URL_TBD   <!-- TODO(go-live): same value as finetune.post in submission.yaml -->
- Checkpoint / data / eval data: https://huggingface.co/AEON-7/Inkling-Mythic-Create (pinned commit in finetune.checkpoint), https://huggingface.co/datasets/AEON-7/Inkling-Mythic-Create-Data-v4, https://huggingface.co/datasets/AEON-7/Inkling-Mythic-Create-Eval-v5_2
- Branch of the public fork that holds the final code: submission-v5_2 (https://github.com/AEON-7/halo/tree/submission-v5_2)

## What changed and why

Inkling-2-Mini was post-trained from stock with Halo (pinned competition commit `4a6c0a6`, image `halo:hopper-1.3.0`, one H200, seed 42) in one linear pipeline: staged SFT (8k, then 16k, then long-form at 16k windows) -> SMPO on 2,556 preference pairs (v4) -> offline GRPO anchored on v4 (279 verifier-scored groups, `kl_beta` 0.08, reference = v4) = **v5.2**. Every stage is an attention-only LoRA over the frozen MoE experts, merged into the weights. The training data comes only from license-clean generators (DeepSeek, MiMo, Qwen3-Coder, stock Inkling); math, physics, simulation and CAD answers are machine-verified and the set is decontaminated against every eval. The goal is a model that finishes what it builds (interactive simulations, apps, CAD) inside its token budget, returns tool calls as bare JSON, and answers without a thinking block when asked to (`reasoning_effort=0`). All code is under `recipes/inkling_mythic_create/`; Halo itself is unchanged.

## Result

Base model and ours were generated in the **same Modal job** (vLLM v0.35.0 on H200, `--max-model-len 20480`, identical request file, temperature 0.6, top_p 0.95, 3 consecutive seeds per pillar) and scored locally by deterministic verifiers on the **Mythic-Create 4-pillar benchmark**: 160 held-out prompts x 3 seeds = 480 runs per model, frozen before generation, no formatting hints in any prompt, 0 shared 13-grams with the training data. Headline: **all four pillars pooled 0.1938 -> 0.6854** (+49.2 pts, paired-bootstrap 95% CI [+41.7, +56.9], n=480 per model). A Direct Mode run counts only when the model obeys `reasoning_effort=0` (no thinking block) and is correct, the same rule as strict tool calls.

| Pillar | Base | Ours |
|---|---|---|
| Interactive HTML5 Apps & Games (36 prompts, headless Chrome) | 44.4% | 56.5% (+12.0, CI [+0.9, +25.0]); held-out Pathfinder games 50.0% -> 72.2% (+22.2) |
| Executable Physics Simulations: held-out Pathfinder physics (6 prompts) | 33.3% | 61.1% (+27.8, CI [+5.6, +50.0]) |
| Executable Physics Simulations: full suite (24 prompts) | 62.5% | 59.7% (-2.8, CI crosses 0) |
| Unseen Tool-Call JSON, 60 schemas, no hints, effort 0: strict bare JSON | 0.0% | 71.7% (+71.7; 100% valid JSON as-is; lenient 95.6% -> 99.4%) |
| Direct Mode (No-Think): verified pass, obeyed AND correct | 0.0% | 80.0% (+80.0, CI [+70.0, +89.2]) |
| Direct Mode (No-Think): mode obedience | 0.0% | 100.0% (mean tokens 794 -> 362) |

The base model does not honor `reasoning_effort=0`: it opens a thinking block anyway, so strict and obedience rows are 0 for it. Cap-hit rates (16384 cap) fall from 37.0% to 17.6% on Interactive HTML5 and from 27.8% to 19.4% on Physics Simulations. Every measured pillar and sub-metric, including the regressions above, is in `submission.yaml` (`result.points`); per-seed std and CIs are in `recipes/inkling_mythic_create/eval_v5_2/results/MYTHIC_SCORECARD.md`, raw generations in `eval_v5_2/mythic/results/raw/`. A same-seed visual showcase (video, comparison boards, live HTML5 apps, STL files) accompanies the writeup.

## How to reproduce

```bash
bash recipes/inkling_mythic_create/reproduce.sh
```

One H200, about 565 minutes (P1 5.8 h, P2 1.3 h, P3 1 h, SMPO 0.8 h, offline GRPO 0.7 h). Reads the base model and `AEON-7/Inkling-Mythic-Create-Data-v4` from the Hub. Eval (the 4-pillar benchmark, 480 requests per model, about 6 min generation on one H200): `bash recipes/inkling_mythic_create/eval_v5_2/eval.sh <MODEL_URL> <TAG>` against a vLLM serve of each model (`--max-model-len 20480`), then `python3 recipes/inkling_mythic_create/eval_v5_2/mythic/src/aggregate_trackB.py <BASE_TAG> <OUR_TAG>`. Details: `recipes/inkling_mythic_create/REPRODUCE.md`.

## What it builds on

thinkingmachines/Inkling-2-Mini; whitecircle/halo at 4a6c0a6; bigcode/self-oss-instruct-sc2-exec-filter-50k; Mol-Instructions, BindingDB, Materials Project, UniProt, Reactome, Mathlib4, CPython stdlib, Caselaw Access Project (full list in `builds_on`).

## Limits

Experts are unchanged from stock (attention-only LoRA); trained context is 16k, not 32k (activation offload fails at the pinned commit). On the judged benchmark, the 18 new held-out physics simulations are lower (72.2% -> 59.3%), and the Direct Mode functional pass ignoring obedience is lower (80.0% vs 90.0%) because the base model, which ignores effort 0, spends its budget thinking. The tool-call strict gain is mode obedience; on the lenient criterion the base is already at 95.6%. Internal general-capability sanity checks, run separately and not part of the eval command: GSM8K+MATH-500 tie (88.0% vs 88.8%), CadQuery-32 at 12k tie (37.5% vs 36.5%, ours uses about 24% fewer tokens), IFEval strict -5.4 pts (88.1% -> 82.7%). No knowledge benchmark yet.

## Acknowledgment

- Rules read and accepted by: @AEON-7, 2026-12-13
