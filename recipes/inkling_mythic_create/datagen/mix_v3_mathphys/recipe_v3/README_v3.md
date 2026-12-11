# recipe_v3 — mix_v3 (math/phys/sim + long-form) training recipe. STAGED, NOTHING LAUNCHED.
Every launcher refuses without `IMC_AEON_YES` + `--confirm <run id>` + a 4a6c0a6 `HALO_CHECKOUT`. v2 files are untouched.

## Files (all new)
| file | what |
|---|---|
| `build_mix_v3.py` | deterministic (seed 42) bucket build -> `../final_v3/` (+ BUILD_V3.json, SHA256SUMS) |
| `estimate_v3.py` / `estimate_v3.json` | H200 time/cost from measured rates (pure arithmetic) |
| `sft/cfg_phase1_v3.yaml` | P1 <=8k @8192: v2 phase1_le8k + mix_v3 SFT (PHYS_V capped 1000) |
| `sft/cfg_phase2_v3.yaml` | P2 8k-16k @16384: v2 long + long-form 8k-16k + 1500 regular + 200 v3 replay |
| `sft/cfg_phase3_v3_32k.yaml` | **P3 16k-32k @32768**, `activation_offloading: true`, ga4, lr 1.5e-5, from merged v3_p2 |
| `sft/cfg_phase3_v3_24k_fallback.yaml` | same at 24576 (rows <=24k only) if the 32k smoke OOMs |
| `sft/cfg_smoke_p3_32k.yaml` | 6-step 32k memory/throughput smoke on the 16 longest rows, from existing merged/if31_final_v2 |
| `sft/cfg_topup16_v3.yaml`, `sft/cfg_topup32_v3.yaml` | cheaper top-up path from merged/if31_final_v2 (16k then 32k) |
| `sft/train_all_v3.sh`, `sft/modal_train_v3.py`, `sft/launch_h200_v3.sh` | MODE=full / topup / smoke32; H200, 192 GiB host RAM |
| `post/smpo_h200_v3.yaml` | SMPO on v2 pairs + mix_v3 pairs (max 2.2k tok, max_length 4096 kept) |
| `post/ogrpo_h200_v3.yaml` | offline GRPO, **max_completion_length 8192** (sim groups); other families are generated <=4096 |
| `post/gen_offline_v3.py` | v2 sampler + caps math_v 4096 / phys_v 2048 / **physsim 8192** (v2 had no v3 families -> KeyError) |
| `post/score_offline_v3.py`, `post/rewards_v3_portable.py` | v3 families scored by checkers; physsim length penalty from 6144; orphan-safe timeouts |
| `post/modal_post_sft_v3.py`, `post/launch_post_sft_v3.sh` | vLLM max-model-len 10240; score image + scipy/sympy/pint/antlr4 + checker modules; CPU32 |
| `../../post_sft/recipe/reproduce_all_v3.sh` | judges' one-command retrain: stock -> P1 -> P2 -> P3 -> SMPO -> GRPO |

## 32k memory (H200 141 GB)
Measured: 84.2 GB @8k, 119.2 GB peak (126 reserved) @16k (batch 1, packing, reentrant GC, attention-only LoRA r16).
Linear fit 49.3 GB + 4.27 GB/1k tok -> ~189 GB @32k without offload: **does not fit**. Unavailable levers at Halo 4a6c0a6:
Ulysses CP (Inkling refused in `halo/distributed/context_parallel/model_rules.py`), Liger fused-linear-CE (Inkling's rescaled
head excluded, `tests/cpu/model_loading/test_liger_family_coverage.py`), chunked SFT loss (only distillation/GRPO have one).
Remaining lever: TRL 1.14.2 `activation_offloading` (not validated on Inkling). Full [32k x 200,058] logits stay on GPU
(bf16 13 GB + fp32 loss path ~26 GB + grad) -> expected ~120-135 GB @32k (borderline), ~100-110 GB @24k.
**Order:** `reproduce_all_v3.sh smoke32` first (~$3-5). OOM -> `P3_FALLBACK=1` (24k) or drop P3.

## Estimate (see estimate_v3.json; 32k/24k throughput ASSUMED until the smoke measures it)
Run A (our run): SMOKE32 -> TOPUP16 -> TOPUP32 -> SMPO -> GRPO. Run B (judges): P1 -> P2 -> P3 -> SMPO -> GRPO from stock.
