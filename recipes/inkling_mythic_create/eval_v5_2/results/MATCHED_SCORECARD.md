# IF-61 matched 3-seed eval: Stock vs Inkling-Mythic-Create v5.2 (same Modal job)

Run: Modal app `imc-v5_2-matched-eval` (ap-wygRNbM4je8t9VdkUgryK1), Sat Dec 12 2026, 9:29-9:42 PM EST. 8 containers in ONE app run
(stock x4 shards, v5.2 x4 shards), 1x H200 each, vLLM v0.35.0, `--max-model-len 20480`, `--max-num-seqs 256`, prefix caching on.
Both models received the identical job file `eval_jobs_matched.jsonl` (sha256 5321dd5e...0cce5): 2,753 requests per model, 0 errors.
Shard-1 SHA256 verified in-container: stock 65e60f51...3539d1, v5.2 bf3af029...cbbe9.
Decode: temperature 0.6, top_p 0.95, skip_special_tokens false, reasoning_effort 0.9 (thinking suites) / 0.0 (direct-mode suites and Tool-JSON).
Scoring: local, deterministic, same scorers as the v5.2 gate (lm_eval IFEval checker CONC=1, mathgrade, strict json.loads, CadQuery+trimesh
executor/verifiers, Playwright/Python Pathfinder verifiers, ngspice). Replay misses 0/0. Raw: matched_{stock,v5_2}_raw.jsonl (sha256 in SHA256SUMS).
Mean +- std is over seeds (sample std). Delta CI: paired bootstrap over prompts, all seeds of a prompt kept together, 4,000 resamples, rng seed 0.

| Suite (cap, seeds) | Runs/model | Stock | v5.2 | Delta v5.2 - Stock [95% CI] | Notes |
|---|---:|---:|---:|---:|---|
| **Pathfinder 5-category** (16384; 801-803) | 90 | 36.7% +- 14.5 (33/90) | **52.2% +- 5.1 (47/90)** | **+15.6 [+3.3, +28.9]** | cap hits 51 vs 28; mean tokens 13,798 vs 11,743 |
|   Fractals (HTML5) | 18 | 2/18 | **8/18** | +33.3 [+5.6, +66.7] | caps 16 vs 8 |
|   Physics (Python sims) | 18 | 5/18 | **9/18** | +22.2 [+5.6, +44.4] | caps 12 vs 7 |
|   Games (HTML5) | 18 | 10/18 | **15/18** | +27.8 [+5.6, +50.0] | caps 5 vs 0 |
|   Materials (Python) | 18 | 6/18 | 7/18 | +5.6 [-16.7, +33.3] | tie within noise |
|   Crypto (stdlib Python) | 18 | 10/18 | 8/18 | -11.1 [-38.9, +11.1] | loss, within noise |
| **Tool-Call JSON, strict bare JSON** (2048; 1000-1002) | 228 | 56.6% +- 0.0 (129/228) | **100% +- 0.0 (228/228)** | **+43.4 [+32.9, +53.9]** | seen distribution; mean tokens 338 vs 128 |
|   prompts without a "no fences" line | 102 | 2.9% (3/102) | **100% (102/102)** | +97.1 [+91.2, +100] | |
| **Direct-mode obedience** (effort 0: answer with no thinking block) | 80 | 0/80 | **80/80** | +100 | direct_eda + Native x 5 seeds; caps 67 vs 5; mean tokens 5,064 vs 1,175. Tool-JSON (effort 0): 0/228 vs 228/228 |
| Complex CAD 12 (16384; 901-903) | 36 | 5.6% +- 4.8 (2/36) | 8.3% +- 8.3 (3/36) | +2.8 [-5.6, +11.1] | watertight STL 3 vs 7; caps 26 vs 11; mean tokens 15,093 vs 11,005 |
| CadQuery 32 (12288; 601-603) | 96 | 37.5% +- 3.1 (36/96) | 36.5% +- 4.8 (35/96) | -1.0 [-12.5, +10.4] | **tie** at 12288 (v5.2 led 29/64 vs 18/64 at 8192); watertight 50 vs 43; caps 20 vs 7; tokens 7,284 vs 5,524 |
| GSM8K + MATH-500 (8192; 1000-1002) | 600 | 88.0% +- 1.5 | 88.8% +- 0.3 | +0.8 [-1.2, +3.0] | tie; GSM8K 85.3 vs 86.3, MATH-500 90.7 vs 91.3; loops 13 vs 10; tokens 803 vs 753; 0 errors/timeouts |
| **IFEval prompt-level strict** (16384; 1000-1002) | 1,623 | **88.1% +- 2.0** | 82.7% +- 0.9 | **-5.4 [-7.5, -3.3]** | regression; loose 89.4 vs 84.6; inst-strict 89.7 vs 85.3; cap hits 97 (6.0%) vs 140 (8.6%); strict on finished runs 93.6 vs 90.2 |
| Native CAD/SPICE (8192, effort 0; 501-505) | 30 | 10.0% +- 9.1 (3/30) | 3.3% +- 7.5 (1/30) | -6.7 [-13.3, 0.0] | loss; Stock caps 21/30 vs 1/30; tokens 6,833 vs 783 |
| direct_eda (4096, effort 0; 401-405) | 50 | 4.0% +- 5.5 (2/50) | 6.0% +- 8.9 (3/50) | +2.0 [-4.0, +8.0] | tie; caps 46 vs 4 |

## What changed vs the single-seed gate numbers
- **CadQuery 32 win disappears at the matched 12288 cap.** At 8192 Stock capped on 23/64 and v5.2 led 29/64 vs 18/64. With 12288 tokens Stock converts most of those
  (36/96) and the two are tied. What remains is efficiency: v5.2 hits the cap 7 times vs 20 and uses ~24% fewer tokens. Any showcase line saying "29/64 vs 18/64" or
  "45% more passing parts" must be re-captioned as an 8k-budget result or replaced with the matched numbers.
- **Math like-for-like is a tie** (+0.8, CI crosses 0). The old "84.5%" Stock number was a GB10 timeout artifact; on the same H200 stack Stock scores 88.0%.
- **IFEval regression holds at a 16k cap** (-5.4 pts, CI excludes 0).
- **Pathfinder is the significant artifact win** (+15.6, CI excludes 0), driven by Fractals, Physics and Games.

## Cost
8 x H200 containers, 5,158 container-seconds total (per container 622-681 s; generation 458-508 s after 156-171 s load) -> **GPU $6.50** at $4.54/h.
CPU (8 cores) + memory (96 GiB) per container add about $1.65 (estimate). Pre-launch projection in COST_ESTIMATE.md: 14.2M tokens, GPU $5.6-7.5; actual 13.74M tokens.
After the app finished: `modal app list --json` -> 4 apps, all `stopped`, `tasks: "0"` (modal_app_list_after_matched_eval.json).
