# REPRODUCE: Inkling-Mythic-Create v5.2

One linear pipeline from the stock model, all on Halo at commit `4a6c0a60420262c1da8de11b32277a0d1bc1581b` (image `public.ecr.aws/whitecircle/halo:hopper-1.3.0`), 1x H200 (141 GB), seed 42 / data_seed 42 everywhere.

```
Stock Inkling-2-Mini ──SFT P1 (8k)──> P1 merge ──SFT P2 (16k)──> P2 merge ──SFT P3 (16k long-form)──> merged/if_final_v4      (tag sft-v4)
                                                                                         └──SMPO (2,556 pairs)──> merged/if_final_v4_smpo (v4, tag/branch v4-locked, 13f96359)
                                                                                                  └──Offline GRPO (279 groups, ref = v4)──> merged/if_final_v5_2 (v5.2 = main, db35e6f0)
```

## One command
```bash
bash recipes/inkling_mythic_create/reproduce.sh      # from the checkout root, inside the Halo Hopper image
```
Stages (as run, wall clock on 1x H200):

| Stage | Script | Config | Steps | Time | Output |
|---|---|---|---:|---:|---|
| SFT P1 (<=8k rows) | `scripts/training/sft.py` | `configs/p1_8k.yaml` | 440 | ~5.8 h | `merged/if_final_v4_p1` |
| SFT P2 (8k-16k + replay) | `scripts/training/sft.py` | `configs/p2_16k.yaml` | 92 | ~1.3 h | `merged/if_final_v4_p2` |
| SFT P3 (long-form, 16k windows) | `scripts/training/sft.py` | `configs/p3_16k.yaml` | 72 | ~1.0 h | `merged/if_final_v4` |
| SMPO | `scripts/training/preference/smpo.py` | `configs/smpo.yaml` | 313 | ~0.8 h | `merged/if_final_v4_smpo` (v4) |
| Offline GRPO | `scripts/training/grpo/offline.py` | `configs/ogrpo_v5_2.yaml` | 279 | ~0.7 h | `merged/if_final_v5_2` (v5.2) |

Each stage is followed by `scripts/after_training/merge_peft_adapters.py` (the merge changes exactly the 120 attention tensors).

## Offline GRPO stage (new in v5.2)
- Policy init and reference: `merged/if_final_v4_smpo` (the reference is the LoRA-disabled v4 model).
- Data: `AEON-7/Inkling-Mythic-Create-Data-v4`, config `grpo_optB_rep8` (279 groups / 1,116 sequences, sha256 `bfe3ed07acaff4e911915b1285a3bd701f340fe8e321d29b728596078fc4f5d9`). Each group is one train prompt (CadQuery parts, HTML5/creative builds, physics, math, IFEval-style instructions) with four completions sampled from the SFT-only model and rewards from the same verifier families as the eval suites (text-disjoint from every eval prompt). Groups whose winner was a repetition loop were removed.
- Hyperparameters: attention-only LoRA r 16 / alpha 32 (`q_proj|k_proj|v_proj|relative_position_bias|o_proj`), `loss_type: grpo`, `advantage_method: quantile_norm`, `kl_beta: 0.08`, `drop_degenerate_groups: true`, `use_chunked_grpo_logprobs: true`, lr 5e-6 cosine with 10 warmup steps, grad accumulation 4, 1 epoch, `max_prompt_length` 2048, `max_completion_length` 12288, `moe_balancing: none`.
- As run: train loss 0.0047, per-step KL to v4 below ~0.0025, grad norm 0.03-0.24, peak VRAM ~92 GB.

## Verify the published weights
- `AEON-7/Inkling-Mythic-Create` @ `main` = `6af0d616a88f988702e9b9e0393084e88bcb8ab7` (README-only commit on top of the v5.2 weights commit `db35e6f0654fa6c6800130f4efbe76fef67d067b`; every weight file is byte-identical between the two); `model-00001-of-00013.safetensors` sha256 `bf3af0290e9d9f7dd341d579bee5cf437c00acb0bf21b831343843cf9aacbbe9`.
- v4 is preserved unchanged as branch and tag `v4-locked` (`13f96359c4e4611c4c207e56551597b5b3200b5a`); SFT-only as `sft-v4`.
- Base: `thinkingmachines/Inkling-2-Mini`, `model-00001-of-00001.safetensors` sha256 `65e60f51aa1284d4fb022584908c315270334d991828bb774af60584523539d1`.

## Evaluate (base and ours, same settings)
```bash
vllm serve <MODEL> --served-model-name Inkling-2-Mini --tensor-parallel-size 1 --language-model-only --max-model-len 20480 \
     --max-num-seqs 256 --gpu-memory-utilization 0.90 --enable-prefix-caching --limit-mm-per-prompt '{"image":0}'
pip install -r recipes/inkling_mythic_create/eval_v5_2/requirements_eval.txt && python -m playwright install --with-deps chromium   # + ngspice
bash recipes/inkling_mythic_create/eval_v5_2/eval.sh http://127.0.0.1:8000 stock     # once on thinkingmachines/Inkling-2-Mini
bash recipes/inkling_mythic_create/eval_v5_2/eval.sh http://127.0.0.1:8000 ours      # once on AEON-7/Inkling-Mythic-Create
python3 recipes/inkling_mythic_create/eval_v5_2/mythic/src/aggregate_trackB.py stock ours   # paired scorecard (Mythic-Create 4-area benchmark (earlier benchmark))
```
To re-score the saved generations without a GPU: `gunzip -k eval_v5_2/mythic/results/raw/*.gz`, then `bash eval_v5_2/mythic/score.sh stock` and `bash eval_v5_2/mythic/score.sh v5_2`, then `python3 eval_v5_2/mythic/src/aggregate_trackB.py stock v5_2`. The earlier 8-suite general harness is `eval_v5_2/eval_general_sanity.sh` (not part of the eval command).
