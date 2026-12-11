# HALO final clean-from-stock run: PROGRESS
HALO deadline: Sun Dec 13, 11:59 PM PT. Judges retrain top-5 from recipe+seed. Offline GRPO only.

## HARD BUDGET (never exceed)
- Modal metered so far (billing summary, Dec 10 ~11:10 ET): $55.66 (billed $0, covered by credits).
- STOP at $140 total metered; CAP $150. Watchdog stops the app before $140.
- => headroom ≈ $84 to stop. Full Option B (SFT+SMPO+GRPO ≈ $95 expected) does NOT fit. Must trim.
- Cut order (owner): 1) self-answer rejection round, 2) offline GRPO, 3) 32k bucket.

## Data (fixed, this project)
- Mix: /workspace/halo/mix_v4/final_v4 (SHA256SUMS present). phase1 59,011 / phase2 2,464 / phase3_32k 670 (24k fallback 645) / pairs 2,556 / prompts 4,023.
- Training dataset: AEON-7/Inkling-Mythic-Create-Data-v4 (the exact v4 mix: phase1 / phase2 / phase3 / smpo_pairs; sha256 in the dataset SHA256SUMS).
- Base model: thinkingmachines/Inkling-2-Mini (prefetch + pin sha).

## Framework
- HALO checkout /workspace/halo/halo_src_4a6c0a6 @ 4a6c0a60420262c1da8de11b32277a0d1bc1581b (competition pin).
- Image public.ecr.aws/whitecircle/halo:hopper-1.3.0. Modal profile aeon-7. Volume halo-runs.

## DECISION: attention-only LoRA over FROZEN (compressed) experts
- Inkling-2-Mini experts ship as NVFP4/MXFP8 frozen banks (family_specs INKLING2 frozen_expert_slots w13_weight/w2_weight).
- Expert LoRA IS supported (native grouped adapters, served by vLLM via export_engine_adapter) BUT frozen banks refuse
  gather/merged-save (frozen_banks.py start_gather_expert_state_dict), so expert deltas cannot fold into a single merged
  model for HF upload / judge retrain, and add per-step dequant cost. Training experts unfrozen (bf16) will not fit one H200.
- => attention-only LoRA (q/k/v/o/relative_position_bias .linear) with frozen_quantized_experts: true. This is the v2/v3
  validated, mergeable, vLLM-servable path. Matches owner's "fall back to attention-only and document it".
- A live expert-LoRA probe was deferred to protect the single affordable training run (budget). Code path exists if funded later.

## Plan (adapt v3), seed 42 everywhere
0. SMOKE (small $): P1 8k step time + mem (attn-only, frozen experts); 32k bucket with activation_offloading. Re-quote.
1. SFT from stock: P1 (8192) -> merge -> P2 (16384) -> merge -> P3 (32768; 24k fallback if OOM) -> merge -> merged/if_final_v4.
2. [budget-gated] self-answer rejection round -- LIKELY CUT (first in cut order).
3. SMPO on final_v4 pairs (lr 5e-5).
4. [budget-gated] offline GRPO w/ length penalty + completion cap -- CUT if budget tight.
5. Merge.
6. HF UPLOAD (approved) -> NEW PRIVATE repo AEON-7/Inkling-Mythic-Create, full model card, Apache-2.0. Verify round-trip + private.
7. [optional] H200 eval only if time+budget+metrics good: eval_v4 (437) + GSM8K/MATH-500 + IFEval + tool-JSON, ours vs stock.
8. Stop all Modal apps to $0.

## Log
- 11:17 scaffolded recipe_final; budget+plan+expert-LoRA decision recorded. Modal metered $55.66 (headroom ~$84 to stop).

## 2026-12-10 ~11:50 EST — smokes done, full SFT LAUNCHED detached

### Measured (H200)
- verify: base weight sha256 pinned (model-00001 65e60f51…3539d1; see REPRODUCE.md §2). Image builds, checkout pin 4a6c0a6 OK.
- P1 8k smoke (3 steps ga16 from stock, ap-gHfFIwOFgrFixg86UF4Ptb): **47.76 s/step**, peak_allocated **84.23 GB** (reserved 87.7),
  ~2.5k tok/s, loss 0.468→0.401, ep_size=1 grouped_gemm_only=1 (Mini loads on one H200, no EP). Matches v2 estimate.
- 32k smoke (ap-rIbcHGvunHbfdLScj40loY): **FAILED — framework incompatibility, not OOM.** HALO 4a6c0a6 always-compiles the
  tiled head_logprobs kernel (halo/kernels/head_logprobs.py:135); TRL activation_offloading feeds it a non-contiguous
  activation and inductor assert_size_stride fails (primals_15 stride mismatch). 32k without offload = ~189 GB > 141 GB;
  24k without offload = ~152 GB > 141 GB. => the 32k/24k-offload P3 path is NOT viable at the competition checkout.

### Decision: P3 at 16384, NO offload
Run P3 on phase3_le24k_v4 at max_length 16384, no activation-offload (proven-safe 119 GB @16k). Packing splits the few >16k
rows across 16k windows (content kept, cross-window attention lost only for the overflow of ~hundreds of long rows).
cfg_phase3_v4_16k.yaml. The 32k/24k-offload configs stay in the repo, documented as non-viable at 4a6c0a6.

### Final quote (measured rates: H200 $6.39/h)
- P1 8k: ~420–443 steps × 47.76 s ≈ 5.9 h ≈ $37.6 (peak 84 GB).
- P2 16k: ~85 steps ≈ 1.3 h ≈ $8 (v2-measured 119 GB).
- P3 16k (phase3_le24k, 4.4M tok): ~67 steps ≈ 1.0 h ≈ $6.
- SFT total ≈ 8.2 h ≈ **$52 expected** (worst ≈ $64). Start metered $56.72 → projected ≈ $109 at SFT end.
- Leaves ≈ $29 to the $138 watchdog stop for post-SFT: SMPO (~$10) + HF upload (~$1) fit; GRPO + self-answer + 3-seed
  eval are CUT by budget (documented). Each SFT stage bounded by a 12.5 h train-function timeout + box watchdog @ $138.

### LAUNCHED
- App `imc-if_final_v4`, FunctionCall **fc-01M9GDP1JB7S9VVQ716BN31C5H** (deploy+spawn, survives client disconnect).
- Driver MODE=full: stock → P1(8k) → merge if_final_v4_p1 → P2(16k) → merge if_final_v4_p2 → P3(16k) → merge **if_final_v4**.
- Cost watchdog running on box (cost_watchdog.sh, nohup) — stops the app at $138 metered.
- Status: `modal app logs imc-if_final_v4` ; `modal app list` ; billing `modal billing summary`.
- NEXT (parent resumes): verify merged/if_final_v4 → HF upload to NEW PRIVATE AEON-7/Inkling-Mythic-Create (full model card,

log: smoke8 OK(47.76s/step,84GB); smoke32 broke(offload×compiled-head); P3→16k no-offload; full SFT spawned fc-01M9GDP1…; watchdog live.

## 2026-12-10 evening — SFT done, HF upload, SMPO, shutdown
- SFT (fc-01M9GDP1…, app ap-NdpFdLAWKNuM3CFWgJucua): P1 440 steps (train 0.419→0.369, eval 0.354→0.321), P2 92 steps (eval 0.2027→0.2024),
  P3 72 steps @16k (eval 0.2102→0.2110; peak 119.2 GB). TRAIN_ALL_V4_DONE 7:17 PM ET, no traceback. merged/if_final_v4 = 13 shards, 1116 tensors,
  index total_size 52,821,447,680 (file bytes +130,840 = safetensors headers, expected). sha256 list: upload/verify_report.json. shard1 fe1add2b11e2…, tokenizer.json 7f332727… (= stock).
- HF upload #1 (SFT): AEON-7/Inkling-Mythic-Create created PRIVATE, 22 files, round-trip sha mismatches 0 (upload/modal_upload_v4.py, secret halo-hf). Tokenless GET → 401. Cost of 52 GB up+down ≈ $0.2.
- SMPO (post/smpo_h200_v4.yaml, post/modal_smpo_v4.py): from merged/if_final_v4, pairs_train_v4 (2,556), 313 steps, lr 2e-5, ga8, beta 1, target_margin 0.2→0.4,
  chosen_sft_ratio 1, seed 42; smoke 12.9 s/step; full train_runtime 2912 s (~$5). Held-out pairs (52): accuracy 0.48→0.58, margin −0.001→+0.025, chosen logp −0.151 unchanged.
  merged/if_final_v4_smpo (13 shards).
- Regression gen-check (eval/modal_check_v4.py, 130 prompts, greedy, vLLM v0.35.0): SFT vs SMPO — json fenced 0.0/0.0, json_ok 1.0/1.0, loops 0 everywhere, avg chars similar
  (concise fenced .65/.725 and phys_v .7/.5 are legit markdown in prose). Verdict: neutral-good → promoted. (eval/check_sft.json, check_smpo.json)
- HF upload #2: SFT preserved as branch+tag `sft-v4` (commit 3daee251804fad720c72eca0880c12339728a93c); `main` = SFT+SMPO commit f33800874b8f28f517f4460e6e13bd093e9555d1; 22 files round-trip OK (0 mismatches), still private, tokenless 401 on API/main/sft-v4.
  sft-v4 shard1 sha fe1add2b… (SFT) vs main 455f61f2… (SMPO). Model card updated (README.md).
- NOT RUN (budget/time): offline GRPO, self-answer round, H200 eval (437 holdouts/GSM8K/MATH-500/IFEval, ours vs stock) — would need ~2 model serves + harness build with ~$22 headroom; skipped rather than risk the stop. Gen-check above is the only behavioural comparison.
- Shutdown: all 10 imc-* apps stopped (0 tasks), watchdog exited. Final metered $115.49 (stop $138, cap $150). Nothing public.
