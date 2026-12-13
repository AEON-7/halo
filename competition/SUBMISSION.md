# Submission

## Track

- Track: ft-inkling
- Model: thinkingmachines/Inkling-2-Mini (same value as extra.model in submission.yaml)
- Category (optimization tracks): n/a (post-training track)
- Reference row (optimization tracks): n/a
- Best-use tracks: modal, openrouter
- Team lead: @AEON-7
- Writeup (public HF Space, no sign-in): https://huggingface.co/spaces/AEON-7/inkling-mythic-create-halo (Space commit b6f061f3d5370adfd9c44765fe43cc77a23b2ead)
- X post: X_POST_URL_TBD   <!-- TODO(go-live): same value as finetune.post in submission.yaml -->
- Checkpoint / data / eval data: https://huggingface.co/AEON-7/Inkling-Mythic-Create (pinned commit b20e3b99748691cf8db76b8a0709efb440945e4d, model-card-only over 6af0d616; weights unchanged), https://huggingface.co/datasets/AEON-7/Inkling-Mythic-Create-Data-v4, https://huggingface.co/datasets/AEON-7/Inkling-Mythic-Create-Eval-v7 (pinned commit 0b9bdb4b2ff345d8fe00b2648cd494560d7214ce)
- Branch of the public fork that holds the final code: submission-v5_2 (https://github.com/AEON-7/halo/tree/submission-v5_2)

## What changed and why

Inkling-2-Mini was post-trained from stock with Halo (pinned competition commit `4a6c0a6`, image `halo:hopper-1.3.0`, one H200, seed 42) in one linear pipeline: staged SFT (8k, then 16k, then long-form at 16k windows) -> SMPO on 2,556 preference pairs (v4) -> offline GRPO anchored on v4 (279 verifier-scored groups, `kl_beta` 0.08, reference = v4) = **v5.2**. Every stage is an attention-only LoRA over the frozen MoE experts, merged into the weights. The training data comes only from license-clean generators (DeepSeek, MiMo, Qwen3-Coder, stock Inkling), machine-verified and decontaminated against every eval. The goal is a model that finishes what it builds (interactive labs, games, diagrams) inside its token budget, returns tool calls as bare JSON, and answers without a thinking block when asked to (`reasoning_effort=0`). All code is under `recipes/inkling_mythic_create/`; Halo itself is unchanged.

## Result

Base model and ours were generated in the **same Modal job** (vLLM v0.35.0 on H200, `--max-model-len 20480`, identical request file, temperature 0.6, top_p 0.95, seeds 2001-2003) and scored locally by frozen deterministic verifiers on the **Eval v7 B1-B5 benchmark**: 190 unseen prompts x 3 seeds = 570 runs per model, frozen before generation, 0 shared 13-grams with the training data or any earlier eval, no CAD dependencies. Headline: **all five blocks pooled 0.2193 -> 0.7526** (21.9% -> 75.3%, +53.4 pts, paired-bootstrap 95% CI [+47.0, +59.6], W/L/T 136/7/47 prompts). On the effort-0 blocks a run counts only when the model obeys `reasoning_effort=0` (no thinking block) and is correct.

| Block | Base | Ours |
|---|---|---|
| Interactive Science Dashboards (40 prompts, effort 0.9, 16k cap) | 66.7% | 78.3% (+11.6, CI [+2.5, +20.8]) |
| Direct SVG Diagrams (40 prompts, effort 0, 2k cap) | 0.0% | 65.0% (+65.0, CI [+55.0, +75.0]) |
| Direct Data: SQL, Regex & Extraction (40 prompts, effort 0, 2k cap) | 0.0% | 88.3% (+88.3, CI [+78.3, +96.7]) |
| Unseen Tool Calling (40 prompts, effort 0, 2k cap) | 0.0% | 70.8% (+70.8, CI [+56.7, +83.3]) |
| Playable HTML5 Games + Control Checks (30 prompts, effort 0.9, 16k cap) | 50.0% | 73.3% (+23.3, CI [+11.1, +35.6]) |

The base model does not honor `reasoning_effort=0`, so its strict score on B2-B4 is 0. With thinking allowed, Direct SVG is still a clear win (25.0% -> 65.0%), while Direct Data (86.7% vs 88.3%) and Tool Calling (97.5% vs 98.3%) are ties: those gains are obedience and latency (Direct Data mean tokens 611 -> 115). Token-cap hits fall from 167 to 42 of 570 runs. Every measured block and sub-metric is in `submission.yaml` (`result.points`); per-run verdicts, raw generations and `summary.json` are in `recipes/inkling_mythic_create/eval_v7/`. A showcase (video, boards, live games and labs, SVG gallery) accompanies the writeup.

### Same B2-B4 prompts with reasoning ON for both models (companion run)

To answer the fair objection that effort 0 is a cheap shot against a model that always thinks, the same 120 frozen B2-B4 prompts x seeds 2001-2003 were rerun with reasoning ON for **both** models (`reasoning_effort` 0.9, `max_tokens` 8192, same verifiers and decode settings, both models in one Modal app, imc-v5_2-eval-v7-b2b4-ron, ap-iyycY05BzU7lbpZ1InO6be). Here thinking is expected, so a run passes when the verifier passes on the final answer.

| Reasoning ON (effort 0.9) | Stock | v5.2 | Delta pts [95% CI] | W/L/T | Cap hits | Mean tokens |
|---|---:|---:|---|---|---|---|
| Direct SVG Diagrams (40 prompts, 8k cap) | 61.7% | 69.2% | +7.5 [-3.3, +18.3] | 15/7/18 | 31 -> 13 | 5,726 -> 4,832 |
| Direct Data: SQL, Regex & Extraction (40 prompts, 8k cap) | 87.5% | 96.7% | +9.2 [+2.5, +17.5] | 6/0/34 | 9 -> 4 | 1,662 -> 1,086 |
| Unseen Tool Calling (40 prompts, 8k cap) | 97.5% | 97.5% | +0.0 [+0.0, +0.0] | 0/0/40 | 0 -> 0 | 216 -> 193 |
| **Pooled B2-B4 (120 prompts, 360 runs/model)** | **82.2%** | **87.8%** | **+5.6 [+1.4, +10.0]** | 21/7/92 | 40 -> 17 | 2,534 -> 2,037 |
| **All 5 blocks B1-B5, reasoning ON everywhere (B1/B5 as published at 16k; 570 runs/model)** | **73.9%** | **83.5%** | **+9.6 [+5.6, +13.7]** | 54/14/122 | 116 -> 44 | 6,530 -> 4,962 |

This disarms the effort-0 objection: with reasoning on everywhere, v5.2 still wins overall (**73.9% -> 83.5%, +9.6 pts, 95% CI [+5.6, +13.7]**), wins Direct Data outright (+9.2, CI [+2.5, +17.5], 0 prompt losses), ties Tool Calling at the ceiling (97.5% each), and leads Direct SVG (+7.5; that CI, [-3.3, +18.3], crosses zero on its own), with fewer token-cap hits (116 -> 44 of 570) and about 24% fewer output tokens (6,530 -> 4,962). The companion run is not part of `eval_command`; its jobs, verifier wrapper, per-run scores and raw outputs are in `recipes/inkling_mythic_create/eval_v7/b2b4_reasoning_on/` and in the Eval-v7 dataset.

## How to reproduce

```bash
bash recipes/inkling_mythic_create/reproduce.sh
```

One H200, about 565 minutes. Reads the base model and `AEON-7/Inkling-Mythic-Create-Data-v4` from the Hub. Eval (570 requests per model, about 9 min generation on H200): `bash recipes/inkling_mythic_create/eval_v7/eval.sh <MODEL_URL> <TAG> [OUT]` against a vLLM serve of each model (`--max-model-len 20480`; TAG `stock` or `v5_2`), then `python3 recipes/inkling_mythic_create/eval_v7/aggregate_dir.py <OUT>`. Details: `recipes/inkling_mythic_create/eval_v7/README.md`.

## What it builds on

thinkingmachines/Inkling-2-Mini; whitecircle/halo at 4a6c0a6; bigcode/self-oss-instruct-sc2-exec-filter-50k; Mol-Instructions, BindingDB, Materials Project, UniProt, Reactome, Mathlib4, CPython stdlib, Caselaw Access Project (full list in `builds_on`).

## What the work does not cover

- **3D CAD.** In an offline Eval v6 study with a CadQuery block, v5.2 was lower (57.8% -> 47.8%, -10.0 pts, CI -25.6 to +4.4): it mixed CadQuery's `Workplane` and `Shape`/`Solid` APIs, which the GRPO data used side by side (for example `.fuse()` and `.moved()` called on a `Workplane`). CAD scoring needs the native CadQuery/OCCT stack and the judges' rerun installs nothing, so CAD is not in the eval command.
- The five blocks were chosen after a discovery sweep and Eval v6 showed where v5.2 is strong; the prompts themselves are new and frozen. This measures the targeted capabilities, not general ability.
- Experts are unchanged from stock (attention-only LoRA); trained context is 16k. Science dashboards: Stock is already at 66.7%, the gain is +11.6 pts with 5 prompt losses. Internal sanity checks outside the eval command: GSM8K+MATH-500 tie (88.0% vs 88.8%), IFEval strict -5.4 pts (88.1% -> 82.7%). No knowledge benchmark yet.

## Acknowledgment

- Rules read and accepted by: @AEON-7, 2026-12-13
