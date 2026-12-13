# B2–B4 reasoning-ON companion check (effort 0.9, max_tokens 8192) — Stock vs v5.2

Date: 2026-12-13 (America/New_York). Same 120 frozen B2/B3/B4 prompts × seeds 2001/2002/2003 = 360 runs per model. Modal app `imc-v5_2-eval-v7-b2b4-ron` (ap-iyycY05BzU7lbpZ1InO6be), 4 Stock + 4 v5.2 H200 containers, vLLM v0.35.0, max-model-len 20480, T=0.6, top_p=0.95, skip_special_tokens=false, same in-container shard SHA256 checks (all matched: Stock 65e60f51…, v5.2 bf3af029…, the weights behind HF 6af0d616). Only changes vs the frozen jobs: `reasoning_effort 0.0→0.9`, `max_tokens 2048→8192`.

Integrity: prompts_190.jsonl and all frozen src files verified against FROZEN_MANIFEST.json before use; 360/360 rows per model, 0 missing, 0 errors; Modal `modal_app_list_after.json` shows `tasks: "0"` (state stopped 10:46:11 EST). Scoring = the frozen verifiers (byte-identical copy of src/), final answer = text after the last <|content_text|>; the only wrapper change is that obedience (no-thinking) is not required, same as B1/B5. B1/B5 numbers are the frozen published rows. Paired bootstrap: 10k resamples over prompts (unit = mean of 3 seeds), rng seed 0.

### A. B2–B4 with reasoning ON (effort 0.9, 8192 cap)
| Block | Stock pass % ±seed std | v5.2 pass % ±seed std | Δ pts | 95% CI (10k paired bootstrap) | W/L/T prompts | 8k cap hits Stock→v5.2 | mean tokens Stock→v5.2 |
|---|---|---|---|---|---|---|---|
| B2 Direct SVG diagrams | 61.7±8.2 | 69.2±4.2 | +7.5 | [-3.3, +18.3] | 15/7/18 | 31 → 13 | 5726 → 4832 |
| B3 Direct data | 87.5±2.0 | 96.7±1.2 | +9.2 | [+2.5, +17.5] | 6/0/34 | 9 → 4 | 1662 → 1086 |
| B4 Unseen tool calling | 97.5±0.0 | 97.5±0.0 | +0.0 | [+0.0, +0.0] | 0/0/40 | 0 → 0 | 216 → 193 |
| **B2–B4 pooled** | 82.2±3.2 | 87.8±1.7 | +5.6 | [+1.4, +10.0] | 21/7/92 | 40 → 17 | 2534 → 2037 |

### B. Reference: same prompts at effort 0 strict (2048 cap), published
| Block | Stock pass % ±seed std | v5.2 pass % ±seed std | Δ pts | 95% CI (10k paired bootstrap) | W/L/T prompts | 2k cap hits Stock→v5.2 | mean tokens Stock→v5.2 |
|---|---|---|---|---|---|---|---|
| B2 Direct SVG diagrams (effort 0 strict) | 0.0±0.0 | 65.0±2.0 | +65.0 | [+55.0, +75.0] | 36/0/4 | 82 → 15 | 1914 → 1161 |
| B3 Direct data (effort 0 strict) | 0.0±0.0 | 88.3±1.2 | +88.3 | [+78.3, +96.7] | 36/0/4 | 9 → 0 | 611 → 115 |
| B4 Unseen tool calling (effort 0 strict) | 0.0±0.0 | 70.8±2.4 | +70.8 | [+56.7, +83.3] | 31/0/9 | 0 → 0 | 162 → 110 |
| **B2–B4 pooled (effort 0 strict)** | 0.0±0.0 | 74.7±0.4 | +74.7 | [+68.1, +81.1] | 103/0/17 | 91 → 15 | 895 → 462 |

### C. Combined B1–B5, all effort 0.9
| Block | Stock pass % ±seed std | v5.2 pass % ±seed std | Δ pts | 95% CI (10k paired bootstrap) | W/L/T prompts | cap hits (8k B2–B4 / 16k B1,B5) Stock→v5.2 | mean tokens Stock→v5.2 |
|---|---|---|---|---|---|---|---|
| B1 Interactive science dashboards | 66.7±5.9 | 78.3±6.6 | +11.6 | [+2.5, +20.8] | 16/5/19 | 36 → 7 | 12897 → 8615 |
| B2 Direct SVG diagrams | 61.7±8.2 | 69.2±4.2 | +7.5 | [-3.3, +18.3] | 15/7/18 | 31 → 13 | 5726 → 4832 |
| B3 Direct data | 87.5±2.0 | 96.7±1.2 | +9.2 | [+2.5, +17.5] | 6/0/34 | 9 → 4 | 1662 → 1086 |
| B4 Unseen tool calling | 97.5±0.0 | 97.5±0.0 | +0.0 | [+0.0, +0.0] | 0/0/40 | 0 → 0 | 216 → 193 |
| B5 Playable HTML5 games | 50.0±9.8 | 73.3±4.7 | +23.3 | [+11.1, +35.6] | 17/2/11 | 40 → 20 | 14026 → 11796 |
| **B1–B5 pooled, all effort 0.9** | 73.9±0.5 | 83.5±1.7 | +9.6 | [+5.6, +13.7] | 54/14/122 | 116 → 44 | 6530 → 4962 |
| B1–B5 pooled as published (B2–B4 effort 0 strict) | 21.9±1.7 | 75.3±2.0 | +53.4 | [+47.0, +59.6] | 136/7/47 | 167 → 42 | 5495 → 3968 |

## Reading
- B4 is a ceiling tie: both 97.5% (both fail only `tm_fire_dispatch_2` 3/3).
- B3: v5.2 +9.2 pts, CI excludes 0 (6 wins / 0 losses). Stock's loss is mostly 9 cap hits (long reasoning) and missing finals.
- B2: v5.2 +7.5 pts but the CI [-3.3, +18.3] includes 0 (15W/7L/18T) — direction favours v5.2, not statistically settled on its own. Both models still burn a lot of the 8k cap on SVG reasoning (31 vs 13 cap hits).
- Pooled B2–B4: +5.6 pts, CI [+1.4, +10.0], 21 W / 7 L / 92 T. Combined B1–B5 all effort 0.9: Stock 73.9 → v5.2 83.5, +9.6 pts, CI [+5.6, +13.7].
- v5.2 never lost a B3 or B4 prompt; it is equal-or-better on all three blocks with reasoning on, and uses fewer tokens (B2–B4 mean 2534 → 2037).
- Note: at effort 0.9 Stock thinks on 100% of rows; v5.2 skips the thinking block on ~16% of B4 and ~3% of B3 rows (still correct).
- The headline "Stock 0% at effort 0" in B2–B4 is because Stock ignores effort 0 and thinks (strict obedience fail); this reasoning-on run removes that criticism: the win is smaller (+5.6 pooled) but real.

## Cost / runtime
Modal app wall 5m11s (10:41:00–10:46:11 EST); generation wall 288s locally (~165s cold start + SHA/vLLM load, ~120s decode). 8 H200 containers × ~285s ≈ 2,280 GPU-s ≈ ~$2.9 at Modal's published H200 rate (estimate; check the Modal dashboard for the exact figure).

## Files
raw/b2b4_ron_{stock,v5_2}_raw.jsonl(+.sha256), jobs/eval_v7_b2b4_ron_jobs.jsonl (sha256 bbbc72f1…ebdd4f4 in JOBS_FROZEN.sha256), results/scores_*.jsonl, summary.json, modal_app_list_{before,after}.json, score_ron.py, aggregate_ron.py.
Scoring note: the first scoring attempt used system python without Playwright (all B2 renders failed); it was discarded and re-run entirely with the same pwvenv python the frozen eval used.
