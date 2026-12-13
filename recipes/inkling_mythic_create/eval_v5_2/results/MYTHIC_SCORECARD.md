# Mythic-Create eval v5.2 -- Track B matched 3-seed scorecard (Stock vs v5.2)

Same Modal H200 app run, same job file, vLLM v0.35.0, --max-model-len 20480, T 0.6 / top_p 0.95. Interactive HTML5 + Physics Simulations: reasoning_effort 0.9, 16,384 cap, seeds 801-803. Tool-Call JSON: effort 0.0, 2,048 cap, seeds 1001-1003. Direct Mode: effort 0.0, 2,048 cap, seeds 1101-1103; it counts in the pooled headline only when obeyed AND correct. 100% of runs reported (missing generations count as fails).

| Metric | Stock | v5.2 | Delta pts [95% CI] |
|---|---|---|---|
| All 4 pillars pooled (160 prompts x 3 seeds = 480 runs/model; Direct Mode counts only when obeyed AND correct) | 19.4 +/- 1.1% (93/480) | 68.5 +/- 0.4% (329/480) | +49.2 [+41.7, +56.9] |
| Interactive HTML5 Apps & Games (36 prompts) | 44.4 +/- 7.3% (48/108) | 56.5 +/- 4.2% (61/108) | +12.0 [+0.9, +25.0] |
| Interactive HTML5 - 24 new held-out tasks | 48.6 +/- 12.0% (35/72) | 58.3 +/- 4.2% (42/72) | +9.7 [-4.2, +26.4] |
| Interactive HTML5 - new generative visuals & fractals (16) | 47.9 +/- 18.0% (23/48) | 58.3 +/- 3.6% (28/48) | +10.4 [-6.2, +29.2] |
| Interactive HTML5 - new playable games (8) | 50.0 +/- 0.0% (12/24) | 58.3 +/- 14.4% (14/24) | +8.3 [-16.7, +37.5] |
| Interactive HTML5 - held-out Pathfinder fractals (6) | 22.2 +/- 9.6% (4/18) | 33.3 +/- 0.0% (6/18) | +11.1 [-11.1, +38.9] |
| Interactive HTML5 - held-out Pathfinder games (6) | 50.0 +/- 0.0% (9/18) | 72.2 +/- 19.2% (13/18) | +22.2 [+0.0, +44.4] |
| Executable Physics Simulations - full suite (24 prompts) | 62.5 +/- 4.2% (45/72) | 59.7 +/- 2.4% (43/72) | -2.8 [-15.3, +9.7] |
| Executable Physics Simulations - 18 new held-out simulations | 72.2 +/- 5.6% (39/54) | 59.3 +/- 3.2% (32/54) | -13.0 [-24.1, -1.9] |
| Executable Physics Simulations - held-out Pathfinder physics (6) | 33.3 +/- 16.7% (6/18) | 61.1 +/- 9.6% (11/18) | +27.8 [+5.6, +50.0] |
| Unseen Tool-Call JSON - strict: bare JSON + schema + correct arguments, no thinking (effort 0, 60 prompts) | 0.0 +/- 0.0% (0/180) | 71.7 +/- 1.7% (129/180) | +71.7 [+61.1, +81.1] |
| Unseen Tool-Call JSON - answered directly (no thinking block) | 0.0 +/- 0.0% (0/180) | 72.2 +/- 2.5% (130/180) | +72.2 [+62.2, +81.7] |
| Unseen Tool-Call JSON - final reply is valid JSON as-is | 95.6 +/- 1.9% (172/180) | 100.0 +/- 0.0% (180/180) | +4.4 [+1.1, +8.9] |
| Unseen Tool-Call JSON - lenient: any correct, schema-valid JSON object in the final answer (thinking and fences allowed) | 95.6 +/- 1.9% (172/180) | 99.4 +/- 1.0% (179/180) | +3.9 [+0.6, +7.8] |
| Direct Mode (No-Think) - functional pass ignoring obedience (Stock opens a thinking block despite effort 0; not counted in the pooled headline) | 90.0 +/- 2.5% (108/120) | 80.0 +/- 4.3% (96/120) | -10.0 [-20.0, -0.8] |
| Direct Mode (No-Think) - mode obedience (no thinking block at effort 0) | 0.0 +/- 0.0% (0/120) | 100.0 +/- 0.0% (120/120) | +100.0 [+100.0, +100.0] |
| Direct Mode (No-Think) - verified pass: obeyed AND functionally correct (effort 0, 2k cap, 40 prompts; the Direct Mode score in the pooled headline) | 0.0 +/- 0.0% (0/120) | 80.0 +/- 4.3% (96/120) | +80.0 [+70.0, +89.2] |
| Direct Mode - Python functions with unit tests (20), functional pass ignoring obedience | 98.3 +/- 2.9% (59/60) | 78.3 +/- 7.6% (47/60) | -20.0 [-35.0, -8.3] |
| Direct Mode - SVG drawings (10), functional pass ignoring obedience | 76.7 +/- 5.8% (23/30) | 70.0 +/- 10.0% (21/30) | -6.7 [-23.3, +10.0] |
| Direct Mode - SQL / regex / CSV->JSON data tasks (10), functional pass ignoring obedience | 86.7 +/- 5.8% (26/30) | 93.3 +/- 5.8% (28/30) | +6.7 [-6.7, +23.3] |
| Unseen Tool-Call JSON - domain devops (10), strict | 0.0 +/- 0.0% (0/30) | 53.3 +/- 11.6% (16/30) | +53.3 [+26.7, +80.0] |
| Unseen Tool-Call JSON - domain robotics (10), strict | 0.0 +/- 0.0% (0/30) | 93.3 +/- 5.8% (28/30) | +93.3 [+83.3, +100.0] |
| Unseen Tool-Call JSON - domain cadsim (10), strict | 0.0 +/- 0.0% (0/30) | 83.3 +/- 5.8% (25/30) | +83.3 [+60.0, +100.0] |
| Unseen Tool-Call JSON - domain lab (10), strict | 0.0 +/- 0.0% (0/30) | 93.3 +/- 5.8% (28/30) | +93.3 [+83.3, +100.0] |
| Unseen Tool-Call JSON - domain data (10), strict | 0.0 +/- 0.0% (0/30) | 63.3 +/- 5.8% (19/30) | +63.3 [+36.7, +86.7] |
| Unseen Tool-Call JSON - domain ops (10), strict | 0.0 +/- 0.0% (0/30) | 43.3 +/- 11.6% (13/30) | +43.3 [+20.0, +66.7] |
| All 4 pillars pooled, Direct Mode counted by functional pass ignoring obedience (earlier headline definition; not the headline) | 41.9 +/- 0.6% (201/480) | 68.5 +/- 0.4% (329/480) | +26.7 [+18.8, +34.4] |

## Tokens and caps

| Pillar | Stock mean tokens | Stock cap hits | v5.2 mean tokens | v5.2 cap hits |
|---|---|---|---|---|
| p1_html | 12989 | 40/108 | 10143 | 19/108 |
| p2_sim | 10355 | 20/72 | 9221 | 14/72 |
| p3_tool | 178 | 0/180 | 107 | 0/180 |
| p4_direct | 794 | 4/120 | 362 | 3/120 |

Records: Stock 480, v5.2 480 (expected 480 each). Missing generations: Stock 0, v5.2 0.
