# IF-61 matched eval: cost calculation logged BEFORE launch (Sun Dec 13 2026 02:29:26 GMT+0000 (Coordinated Universal Time))

Job file: eval_jobs_matched.jsonl (sha256 5321dd5e8e348eac55bd9193d0f287934017503239942c597ca0b2b37430cce5), 2,753 jobs per model, 5,506 total.
Per suite (per model): IFEval 541x3 @16384, GSM8K+MATH-500 200x3 @8192, Tool-JSON 76x3 @2048, Pathfinder 30x3 @16384,
direct_eda 10x5 @4096, Native 6x5 @8192, CadQuery-32 32x3 @12288, Complex CAD 12x3 @16384.
direct_eda / Native keep all 5 seeds already measured (401-405 / 501-505) per the staged plan s3 rule "report all 5"; that is a superset of 3.

Projected completion tokens (from v5_2_eval raw means and the Stock means/cap counts in SUBMISSION_EVAL_PLAN_V5_2.md):
- v5.2 ~6.8M (IFEval 4.1M incl. ~50 caps/seed extended to 16k, math 0.47M, PF 1.09M, CAD32 0.6M, Complex 0.43M, rest 0.14M)
- Stock ~7.4M (IFEval 3.9M, math 0.58M, PF 1.26M, CAD32 0.67M, Complex 0.54M, direct+native 0.40M, tool 0.07M)
- Total ~14.2M tokens.

Observed throughput, v5.2 gate eval (3 shards): 2.87M tokens in 3x~315 s gen = ~3,040 tok/s per H200 (tail-limited); load+build ~160 s per container.
Plan: 8 containers (v5_2:4, stock:4), 1x H200 each, same app run.
- Pessimistic (3,040 tok/s): 14.2M/3,040 = 4,670 s gen + 8x160 s load = 5,950 container-s -> GPU $7.50 at $4.54/h.
- Expected (4,500 tok/s, fuller batches of ~690 jobs/shard): 3,160 + 1,280 = 4,440 s -> GPU $5.60.
- Expected wall time: ~10-15 min (16k-token tail ~300 s runs first because jobs are sorted longest-cap first).
- CPU (8 cores) + memory (96 GiB) per container add ~$1.15/h -> ~$1.4-1.9 extra.
Decision: full 3 seeds on every suite (no slicing needed): projected GPU spend $5.6-7.5, inside the <= $9 cap.
Abort rule: if any container exceeds 30 min wall or projected spend passes $9, stop the app and report.
