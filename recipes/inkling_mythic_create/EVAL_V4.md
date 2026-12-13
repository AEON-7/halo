# EVAL_V4 — ours (Inkling-Mythic-Create main = SFT+SMPO) vs stock Inkling-2-Mini

Generated 2026-12-11 14:42  by recipe_final/eval/ab/make_report.py. Deltas are ours − stock in percentage points with paired-bootstrap 95% CI (4000 resamples over items).

## GSM8K + MATH-500 (v2 FINAL_EVAL protocol: 100+100 items x 3 seeds, T0.6 top_p0.95, effort 0.9, max 8192)

| Subset | n (resp.) | Stock acc | Ours acc | Δ pts [95% CI] | Stock loop | Ours loop | Stock trunc | Ours trunc | Stock no-final | Ours no-final | Stock mean tok | Ours mean tok |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ALL (200) | 600 | 84.5 | 90.8 | +6.3 [+3.8, +9.0] | 5.8 | 1.3 | 0.5 | 1.3 | 5.8 | 1.2 | 969 | 741 |
| GSM8K (100) | 300 | 84.0 | 89.7 | +5.7 [+2.0, +9.7] | 3.3 | 0.3 | 0.0 | 0.3 | 3.3 | 0.3 | 612 | 484 |
| MATH-500 (100) | 300 | 85.0 | 92.0 | +7.0 [+3.3, +11.0] | 8.3 | 2.3 | 1.0 | 2.3 | 8.3 | 2.0 | 1325 | 999 |

Per-seed accuracy (ALL):  seed0 stock 86.0 / ours 92.0;  seed1 stock 83.5 / ours 90.0;  seed2 stock 84.0 / ours 90.5

Thinking-gate (non-empty thinking) — stock 94.7 / ours 100.0 of responses.

Reference (different model/mix, v2 run): ours 90.33 vs stock 87.83 on the same 200-item/3-seed protocol.

## eval_v4 fresh holdouts (437 items; executed-code gold checks; seed 0; effort 0.9, max 8192; answer channel only)

| Set | n | Stock pass | Ours pass | Δ pts [95% CI] | Stock trunc | Ours trunc | Stock no-final | Ours no-final | Stock mean tok | Ours mean tok |
|---|---|---|---|---|---|---|---|---|---|---|
| ALL | 437 | 20.1 | 25.4 | +5.3 [+2.1, +8.7] | 30.9 | 0.7 | 31.8 | 32.7 | 4619 | 964 |
| build_sim_v4 | 107 | 3.7 | 11.2 | +7.5 [+0.9, +14.0] | 36.4 | 1.9 | 34.6 | 50.5 | 5886 | 1242 |
| code_x_v4 | 50 | 96.0 | 96.0 | +0.0 [-8.0, +8.0] | 4.0 | 2.0 | 4.0 | 2.0 | 1546 | 1171 |
| mol_dock_v4 | 20 | 0.0 | 0.0 | +0.0 [+0.0, +0.0] | 0.0 | 0.0 | 25.0 | 15.0 | 1376 | 1365 |
| mol_kinetics_v4 | 50 | 72.0 | 74.0 | +2.0 [-16.0, +20.0] | 12.0 | 0.0 | 12.0 | 2.0 | 4247 | 1067 |
| mol_md_v4 | 20 | 0.0 | 5.0 | +5.0 [+0.0, +15.0] | 70.0 | 0.0 | 70.0 | 75.0 | 6916 | 24 |
| mol_rdkit_v4 | 150 | 0.0 | 8.7 | +8.7 [+4.7, +13.3] | 45.3 | 0.0 | 45.3 | 40.0 | 5279 | 756 |
| mol_render_v4 | 40 | 0.0 | 0.0 | +0.0 [+0.0, +0.0] | 15.0 | 0.0 | 17.5 | 22.5 | 3541 | 888 |

Caveat: eval_v4 was built from the same task families/templates as part of the training mix (fresh items, decontaminated to 0 verbatim/13-gram/skeleton/Jaccard collisions, but family-template overlap is by design). It measures in-distribution tool/sim skill, not general transfer; the stock model has not seen these templates.

## IFEval (541 prompts; seed 0; effort 0.9, max 8192; official lm-eval ifeval checker; answer channel only)

| Metric | Stock | Ours | Δ pts [95% CI] |
|---|---|---|---|
| prompt-level strict | 87.4 | 81.1 | -6.3 [-9.6, -3.1] |
| prompt-level loose | 88.5 | 83.2 | -5.4 [-8.5, -2.0] |
| inst-level strict | 89.0 | 84.4 | -4.6 |
| inst-level loose | 89.7 | 85.9 | -3.8 |
| truncation rate | 6.1 | 4.8 | |
| no-final rate | 6.1 | 6.8 | |
| thinking-gate rate | 100.0 | 94.5 | |
| mean output tokens | 1738 | 1485 | |

## Tool-call JSON (76 held-out prompts disjoint from training prompts; strict json.loads of the answer channel; seed 0)

| Subset | n | Stock strict pass | Ours strict pass | Stock fence rate | Ours fence rate | Stock trunc | Ours trunc | Stock mean tok | Ours mean tok |
|---|---|---|---|---|---|---|---|---|---|
| ALL | 76 | 56.6 | 100.0 | 0.0 | 0.0 | 0.0 | 0.0 | 324 | 127 |
| with 'no fences' line | 42 | 100.0 | 100.0 | 0.0 | 0.0 | 0.0 | 0.0 | 312 | 137 |
| plain (no instruction) | 34 | 2.9 | 100.0 | 0.0 | 0.0 | 0.0 | 0.0 | 340 | 114 |

## Reading these numbers honestly

- **Math headline.** Stock's 32 client timeouts (240 s wall-clock runaway generations) are scored as wrong. Excluding them, stock is 507/568 = 89.3% against ours 90.8%, so the like-for-like gap is about +1.5 points; the large effect is the loop/timeout behaviour (stock loop 5.8% vs ours 1.3%, 32 vs 0 timeouts). Ours has slightly more max-token truncations than stock on this suite (8 vs 3 of 600).
- **eval_v4** is in-distribution by design (same task families as training, fresh items), and both models fail to return a final answer on about a third of items at the 8,192-token cap (no-final: stock 31.8%, ours 32.7%). Ours reaches the same no-final rate with 4.8x fewer tokens (mean 964 vs 4,619), and on this run its thinking-gate rate is 63.8% (stock 100%), i.e. ours often answers without a reasoning pass. A second, independent run of ours on an H200 (`eval/results/ours_v4_h200_clean.*`) gave 24.5% pass but 22.2% truncation and mean 3,406 tokens, so the efficiency numbers on this suite depend on the serving stack; the pass rates agree (25.4% vs 24.5%).
- **IFEval** is a regression: prompt-level strict 87.4% -> 81.1% (-6.3 pts, CI [-9.6, -3.1]). Ours' IFEval answers were re-scored offline (59 stored finals were cut at 3,000 chars).
- **Tool-call JSON** prompts come from the training distribution (the stock model passes 100% when the prompt says "no fences"; the gap is on the plain prompts, 2.9% vs 100%).
- All runs: vLLM on GB10, T 0.6, top_p 0.95, `reasoning_effort` 0.9, max 8,192 tokens, answer channel only, both models served in the stock NVFP4/MXFP8 layout.
