# Inkling-Mythic-Create — Halo competition entry (`ft-inkling`)

Post-training of `thinkingmachines/Inkling-2-Mini` with Halo, from stock, on one H200.
Model: https://huggingface.co/AEON-7/Inkling-Mythic-Create · Data: https://huggingface.co/datasets/AEON-7/Inkling-Mythic-Create-Data-v4 ·
Eval data: https://huggingface.co/datasets/AEON-7/Inkling-Mythic-Create-Eval-v5_2 (v4: -Eval-v4) · Writeup (public HF Space): `WRITEUP_URL_TBD` · Code: branch `submission-v5_2` of the public fork

## Pins (everything the judges need to retrain)
| item | value |
|---|---|
| Halo | competition-branch commit `4a6c0a60420262c1da8de11b32277a0d1bc1581b` (Halo 1.3.0), unchanged; this fork only adds `recipes/` and `competition/` |
| Image | `public.ecr.aws/whitecircle/halo:hopper-1.3.0` |
| Hardware | 1x H200 (141 GB), no expert parallelism (`ep_size=1`) |
| Base model | `thinkingmachines/Inkling-2-Mini`, `model-00001-of-00001.safetensors` sha256 `65e60f51aa1284d4fb022584908c315270334d991828bb774af60584523539d1` |
| Seeds | `seed: 42`, `data_seed: 42` in every config |
| Data | `AEON-7/Inkling-Mythic-Create-Data-v4` (configs `phase1`, `phase2`, `phase3`, `smpo_pairs`), sha256 in the dataset `SHA256SUMS` |
| Command | `bash recipes/inkling_mythic_create/reproduce.sh` (from the checkout root, inside the image) |

## Method
1. **P1 SFT** (59,011 rows <= 8k tokens, 55.1M tok): attention-only LoRA r16/alpha32, target `.*language_model\.layers\.\d+\.self_attn\.(q_proj|k_proj|v_proj|relative_position_bias|o_proj)\.linear`,
   experts frozen, packing, completions-only loss, lr 5e-5 cosine, 1 epoch = 440 steps (ga 16, window 8192). Merge.
2. **P2 SFT** (2,464 rows 8k-16k + replay): lr 2.5e-5, window 16384, 92 steps. Merge.
3. **P3 SFT** (645 long-form rows): lr 1.5e-5, window 16384, 72 steps. Merge => `merged/if_final_v4` (published as branch/tag `sft-v4`).
4. **SMPO** (reference-free preference stage, 2,556 pairs: bare-JSON vs fenced JSON, concise vs loop/padded/truncated, verified vs failed math/physics/sim, retain): beta 1.0, margin 0.2->0.4, `chosen_sft_ratio` 1.0, lr 2e-5, 313 steps => `merged/if_final_v4_smpo` (v4; now branch/tag `v4-locked`).
Per-stage losses (train / eval): P1 0.419->0.369 / 0.354->0.321; P2 0.185->0.164 / 0.2027->0.2024; P3 0.173->0.183 / 0.2102->0.2110. SMPO held-out pair accuracy 0.48 -> 0.58.

## Why P3 is 16k and not 32k (documented deviation)
At the pinned commit Halo always compiles the tiled `head_logprobs` kernel. With activation offloading it receives a non-contiguous activation and inductor fails `assert_size_stride`
(evidence: `smoke_evidence/smoke2.log.txt`). Without offloading, 32k needs ~189 GB and 24k ~152 GB, both above the H200's 141 GB. P3 therefore trains the long-form rows in 16,384-token windows (packing splits the few longer rows). `configs/` holds only the as-run files.

## v5.2: offline GRPO anchored on v4 (current `main`)
5. **Offline GRPO** on 279 verifier-scored groups (1,116 sequences; dataset config `grpo_optB_rep8`), policy init and reference = the v4 merge, `kl_beta` 0.08, lr 5e-6 cosine, 279 steps (~0.7 h) => `merged/if_final_v5_2` (published as `main`, commit `db35e6f0`). v4 stays available as branch/tag `v4-locked`. Config: `configs/ogrpo_v5_2.yaml`; full pipeline and hashes: [`REPRODUCE.md`](REPRODUCE.md).
A self-answer rejection-sampling round was designed but not run.

## Data
See the dataset card. Generators: DeepSeek (V4.1 Flash, chat-v3.1), Xiaomi MiMo-V2.6-Flash, Qwen3-Coder (all MIT/Apache weights), stock Inkling-2-Mini, and the published StarCoder2-written `bigcode/self-oss-instruct-sc2-exec-filter-50k`. No OpenAI, Anthropic, Google, xAI or Meta output.
Generation and mixing code: `datagen/` (`mix_v4/build_mix_v4.py` is the deterministic final mixer; `mix_v3_mathphys/` the verified math/physics/simulation generators; `ds_core/` + `gen_misc/` the DeepSeek-written core families).
Decontamination (13-gram, number-masked skeleton, exact 5-shingle Jaccard >= 0.70, canonical SMILES) vs 1,138 held-out items: 0 collisions; MMLU-Pro and IFEval: 0 collisions.

## Evaluation
**v5.2 (current):** `eval_v5_2/` is the ONE eval command: `bash recipes/inkling_mythic_create/eval_v5_2/eval.sh <MODEL_URL> <TAG>` (serve with `--max-model-len 20480`). Base and ours were generated in the same Modal job, 3 seeds per suite; results, per-seed std and CIs: [`eval_v5_2/results/MYTHIC_SCORECARD.md`](eval_v5_2/results/MYTHIC_SCORECARD.md) (Mythic-Create 4-pillar benchmark; the earlier 8-suite general run is [`MATCHED_SCORECARD.md`](eval_v5_2/results/MATCHED_SCORECARD.md)). The sections below this one document the earlier v4 work for the record; they are superseded by the v5.2 results above and are not claims about v5.2.

> Historical (v4, superseded): the v4 harness, the 8k-cap GB10 runs and the v4 showcases below used a different setup from the judged v5.2 benchmark and are kept for transparency only.

**v4 (earlier):** `eval/` holds the harness; the ONE command is `bash recipes/inkling_mythic_create/eval/eval.sh <MODEL_URL> <TAG>` against a vLLM serve of the model (see header of `eval.sh`).
Suites: GSM8K/MATH-500 sample (200 items, 3 seeds), tool-call JSON (76 prompts), IFEval (541), and 437 fresh domain holdouts (`eval_v4`, needs the executor packages in `docs/EVAL_ENV.md`).
Raw outputs of the measured runs are in `eval/results/`.

### Measured so far (GB10, vLLM, T=0.6, top_p 0.95, reasoning_effort 0.9, max 8192; both models served in the stock NVFP4/MXFP8 layout)
| metric | stock | ours |
|---|---:|---:|
| GSM8K + MATH-500 accuracy (n=600) | 84.50% | 90.83% |
| GSM8K (n=300) | 84.00% | 89.67% |
| MATH-500 (n=300) | 85.00% | 92.00% |
| loop rate | 5.83% | 1.33% |
| client timeouts (240 s) | 32 | 0 |
| mean output tokens | 968.6 | 741.5 |
| tool-call strict bare JSON (76 prompts; drawn from the training distribution) | 56.6% | 100% |
| IFEval prompt-level strict / loose (541) | 87.4% / 88.5% | 81.1% / 83.2% (**-6.3 / -5.4 pts, a regression**) |
| eval_v4 fresh in-distribution holdouts (437, executed-code checks) | 20.1% | 25.4% (+5.3 pts, CI [+2.1, +8.7]) |

Caveat on the math row: stock's 32 client timeouts are counted as wrong; excluding them stock is 507/568 = 89.3% (ours 90.8%), so the like-for-like gap is ~+1.5 points with a much lower loop rate.
Full tables with confidence intervals and honest caveats: [`EVAL_V4.md`](EVAL_V4.md).
Earlier v2 model on H200 (different mix, 3 seeds x 200): stock 87.83% -> 90.33%.

## Layout
`configs/` as-run Halo configs · `reproduce.sh` · `datagen/` · `eval/` · `showcase/` (side-by-side generations, see its README) · `RUNLOG.md` (as-run log) · `docs/`.

## Curated same-seed showcase (v4-era, historical)
[`showcase/curated/SHOWCASE.md`](showcase/curated/SHOWCASE.md): eight 1-to-1 contrast cards (same prompt, same seed, same decode; ours passes, stock fails) with the unselected multi-seed score printed on every card, plus MP4 animations. Selection is disclosed in that file, including the tasks where stock ties or wins.

## Head-to-head feature showcase (v4-era, historical)
The v5.2 reel, comparison boards, live HTML5 apps and STL files are in the public HF Space writeup (see the link at the top); this v4-era suite is kept for the record.
`showcase/` is a reproducible, machine-checked side-by-side suite of 30 fresh engineering prompts (CadQuery CAD / 3D printing, physics simulations with
4 solver families, ngspice circuits, PCB layout, RDKit, strict-JSON tool calls), 3 seeds each, stock vs Inkling-Mythic-Create `main`, generated on Modal H200.
- How to reproduce (no GPU needed when starting from the saved raw generations): [`showcase/REPRODUCE.md`](showcase/REPRODUCE.md)
- Ranked results and side-by-side PNGs: [`showcase/gallery/SHOWCASE_INDEX.md`](showcase/gallery/SHOWCASE_INDEX.md)
