# Submission

## Track

- Track: ft-inkling
- Model: thinkingmachines/Inkling-2-Mini (same value as extra.model in submission.yaml)
- Category (optimization tracks): n/a (post-training track)
- Reference row (optimization tracks): n/a
- Best-use tracks: modal, openrouter   <!-- TODO(ÆON): confirm -->
- Team lead: @AEON-7
- Writeup (public HF Space, no sign-in): WRITEUP_URL_TBD   <!-- TODO(go-live): same value as writeup in submission.yaml -->
- X post: X_POST_URL_TBD   <!-- TODO(go-live): same value as finetune.post in submission.yaml -->
- Checkpoint / data / eval data: https://huggingface.co/AEON-7/Inkling-Mythic-Create (pinned commit in finetune.checkpoint), https://huggingface.co/datasets/AEON-7/Inkling-Mythic-Create-Data-v4, https://huggingface.co/datasets/AEON-7/Inkling-Mythic-Create-Eval-v5_2
- Branch of the public fork that holds the final code: submission-v5_2   <!-- TODO(go-live): the exact branch pushed to AEON-7/halo -->

## What changed and why

Inkling-2-Mini was post-trained from stock with Halo (pinned competition commit `4a6c0a6`, image `halo:hopper-1.3.0`, one H200, seed 42) in one linear pipeline: staged SFT (8k, then 16k, then long-form at 16k windows) -> SMPO on 2,556 preference pairs (v4) -> offline GRPO anchored on v4 (279 verifier-scored groups, `kl_beta` 0.08, reference = v4) = **v5.2**. Every stage is an attention-only LoRA over the frozen MoE experts, merged into the weights. The training data comes only from license-clean generators (DeepSeek, MiMo, Qwen3-Coder, stock Inkling); math, physics, simulation and CAD answers are machine-verified and the set is decontaminated against every eval. The goal is a model that finishes what it builds (interactive simulations, apps, CAD) inside its token budget, returns tool calls as bare JSON, and answers without a thinking block when asked to (`reasoning_effort=0`). All code is under `recipes/inkling_mythic_create/`; Halo itself is unchanged.

## Result

Base model and ours were generated in the **same Modal job** (vLLM v0.35.0 on H200, `--max-model-len 20480`, identical request file, temperature 0.6, top_p 0.95, 3 consecutive seeds per pillar) and scored locally by deterministic verifiers on the **Mythic-Create 4-pillar benchmark**: 160 held-out prompts x 3 seeds = 480 runs per model, frozen before generation, no formatting hints in any prompt, 0 shared 13-grams with the training data. Headline: **all four pillars pooled 0.4188 -> 0.6854** (+26.7 pts, paired-bootstrap 95% CI [+19.2, +34.4], n=480 per model).

| Pillar | Base | Ours |
|---|---|---|
| P1 interactive HTML5 fractals, visuals & games (36 prompts, headless Chrome) | 44.4% | 56.5% (+12.0, CI [+0.9, +25.0]) |
| P2 executable physics & math simulations (24 prompts) | 62.5% | 59.7% (-2.8, CI crosses 0; 18 new held-out sims 72.2% -> 59.3%, -13.0, CI excludes 0; held-out Pathfinder physics 33.3% -> 61.1%) |
| P3 tool calls on 60 unseen schemas, no hints, effort 0: strict bare JSON | 0.0% | 71.7% (lenient, any correct schema-valid call: 95.6% -> 99.4%) |
| P4 direct mode (effort 0): obeyed (no thinking block) | 0.0% | 100.0% |
| P4 obeyed AND functionally correct | 0.0% | 80.0% |
| P4 functional pass regardless of obedience | 90.0% | 80.0% (-10.0, CI excludes 0; Python unit-test tasks 98.3% -> 78.3%) |

The base model does not honor `reasoning_effort=0`: it opens a thinking block anyway, so strict and obedience rows are 0 for it. Cap-hit rates (16384 cap) fall from 37.0% to 17.6% on P1 and from 27.8% to 19.4% on P2. Every measured pillar and sub-metric, including the regressions above, is in `submission.yaml` (`result.points`); per-seed std and CIs are in `recipes/inkling_mythic_create/eval_v5_2/results/MYTHIC_SCORECARD.md`, raw generations in `eval_v5_2/mythic/results/raw/`. A same-seed visual showcase (video, comparison boards, live HTML5 apps, STL files) accompanies the writeup.

## How to reproduce

```bash
bash recipes/inkling_mythic_create/reproduce.sh
```

One H200, about 565 minutes (P1 5.8 h, P2 1.3 h, P3 1 h, SMPO 0.8 h, offline GRPO 0.7 h). Reads the base model and `AEON-7/Inkling-Mythic-Create-Data-v4` from the Hub. Eval (the 4-pillar benchmark, 480 requests per model, about 6 min generation on one H200): `bash recipes/inkling_mythic_create/eval_v5_2/eval.sh <MODEL_URL> <TAG>` against a vLLM serve of each model (`--max-model-len 20480`), then `python3 recipes/inkling_mythic_create/eval_v5_2/mythic/src/aggregate_trackB.py <BASE_TAG> <OUR_TAG>`. Details: `recipes/inkling_mythic_create/REPRODUCE.md`.

## What it builds on

thinkingmachines/Inkling-2-Mini; whitecircle/halo at 4a6c0a6; bigcode/self-oss-instruct-sc2-exec-filter-50k; Mol-Instructions, BindingDB, Materials Project, UniProt, Reactome, Mathlib4, CPython stdlib, Caselaw Access Project (full list in `builds_on`).

## Limits

Experts are unchanged from stock (attention-only LoRA); trained context is 16k, not 32k (activation offload fails at the pinned commit). On the judged benchmark, P2 held-out new simulations are lower (72.2% -> 59.3%) and P4 direct-mode functional pass is lower (80.0% vs 90.0%) because the base model, which ignores effort 0, spends its budget thinking. The P3 strict gain is mode obedience; on the lenient criterion the base is already at 95.6%. Internal general-capability sanity checks, run separately and not part of the eval command: GSM8K+MATH-500 tie (88.0% vs 88.8%), CadQuery-32 at 12k tie (37.5% vs 36.5%, ours uses about 24% fewer tokens), IFEval strict -5.4 pts (88.1% -> 82.7%). No knowledge benchmark yet.

## Acknowledgment

- Rules read and accepted by: <!-- TODO(ÆON, personally): @AEON-7, YYYY-MM-DD -->
