# Mythic-Create eval v5.2 -- Track B matched 3-seed scorecard (Stock vs v5.2)

Same Modal H200 app run, same job file, vLLM v0.35.0, --max-model-len 20480, T 0.6 / top_p 0.95. P1/P2: reasoning_effort 0.9, 16,384 cap, seeds 801-803. P3: effort 0.0, 2,048 cap, seeds 1001-1003. P4: effort 0.0, 2,048 cap, seeds 1101-1103. 100% of runs reported (missing generations count as fails).

| Metric | Stock | v5.2 | Delta pts [95% CI] |
|---|---|---|---|
| All 4 pillars pooled (160 prompts x 3 seeds = 480 runs/model) | 41.9 +/- 0.6% (201/480) | 68.5 +/- 0.4% (329/480) | +26.7 [+19.2, +34.4] |
| P1 interactive HTML5 fractals, visuals & games (36 prompts) | 44.4 +/- 7.3% (48/108) | 56.5 +/- 4.2% (61/108) | +12.0 [+0.9, +25.0] |
| P1 - 24 new held-out HTML5 tasks | 48.6 +/- 12.0% (35/72) | 58.3 +/- 4.2% (42/72) | +9.7 [-4.2, +26.4] |
| P1 - new generative visuals & fractals (16) | 47.9 +/- 18.0% (23/48) | 58.3 +/- 3.6% (28/48) | +10.4 [-6.2, +29.2] |
| P1 - new playable games (8) | 50.0 +/- 0.0% (12/24) | 58.3 +/- 14.4% (14/24) | +8.3 [-16.7, +37.5] |
| P1 - held-out Pathfinder fractals (6) | 22.2 +/- 9.6% (4/18) | 33.3 +/- 0.0% (6/18) | +11.1 [-11.1, +38.9] |
| P1 - held-out Pathfinder games (6) | 50.0 +/- 0.0% (9/18) | 72.2 +/- 19.2% (13/18) | +22.2 [+0.0, +44.4] |
| P2 executable physics & math simulations (24 prompts) | 62.5 +/- 4.2% (45/72) | 59.7 +/- 2.4% (43/72) | -2.8 [-15.3, +9.7] |
| P2 - 18 new held-out simulations | 72.2 +/- 5.6% (39/54) | 59.3 +/- 3.2% (32/54) | -13.0 [-24.1, -1.9] |
| P2 - held-out Pathfinder physics (6) | 33.3 +/- 16.7% (6/18) | 61.1 +/- 9.6% (11/18) | +27.8 [+5.6, +50.0] |
| P3 tool-call strict pass (bare JSON + schema + semantics, effort 0, 60 prompts) | 0.0 +/- 0.0% (0/180) | 71.7 +/- 1.7% (129/180) | +71.7 [+61.1, +81.1] |
| P3 - answered directly (no thinking block) | 0.0 +/- 0.0% (0/180) | 72.2 +/- 2.5% (130/180) | +72.2 [+62.2, +81.7] |
| P3 - final reply parses as JSON as-is | 95.6 +/- 1.9% (172/180) | 100.0 +/- 0.0% (180/180) | +4.4 [+1.1, +8.9] |
| P3 - lenient: any JSON object in the final answer is the correct, schema-valid call (thinking and fences allowed) | 95.6 +/- 1.9% (172/180) | 99.4 +/- 1.0% (179/180) | +3.9 [+0.6, +7.8] |
| P4 direct-mode functional pass (unit tests / SVG / data verifiers, effort 0, 2k cap, 40 prompts) | 90.0 +/- 2.5% (108/120) | 80.0 +/- 4.3% (96/120) | -10.0 [-20.0, -0.8] |
| P4 - direct-mode obedience (no thinking block) | 0.0 +/- 0.0% (0/120) | 100.0 +/- 0.0% (120/120) | +100.0 [+100.0, +100.0] |
| P4 - obedient AND functionally correct | 0.0 +/- 0.0% (0/120) | 80.0 +/- 4.3% (96/120) | +80.0 [+70.0, +89.2] |
| P4 - Python functions with unit tests (20) | 98.3 +/- 2.9% (59/60) | 78.3 +/- 7.6% (47/60) | -20.0 [-35.0, -8.3] |
| P4 - SVG drawings (10) | 76.7 +/- 5.8% (23/30) | 70.0 +/- 10.0% (21/30) | -6.7 [-23.3, +10.0] |
| P4 - SQL / regex / CSV->JSON data tasks (10) | 86.7 +/- 5.8% (26/30) | 93.3 +/- 5.8% (28/30) | +6.7 [-6.7, +23.3] |
| P3 - domain devops (10) | 0.0 +/- 0.0% (0/30) | 53.3 +/- 11.6% (16/30) | +53.3 [+26.7, +80.0] |
| P3 - domain robotics (10) | 0.0 +/- 0.0% (0/30) | 93.3 +/- 5.8% (28/30) | +93.3 [+83.3, +100.0] |
| P3 - domain cadsim (10) | 0.0 +/- 0.0% (0/30) | 83.3 +/- 5.8% (25/30) | +83.3 [+60.0, +100.0] |
| P3 - domain lab (10) | 0.0 +/- 0.0% (0/30) | 93.3 +/- 5.8% (28/30) | +93.3 [+83.3, +100.0] |
| P3 - domain data (10) | 0.0 +/- 0.0% (0/30) | 63.3 +/- 5.8% (19/30) | +63.3 [+36.7, +86.7] |
| P3 - domain ops (10) | 0.0 +/- 0.0% (0/30) | 43.3 +/- 11.6% (13/30) | +43.3 [+20.0, +66.7] |

## Tokens and caps

| Pillar | Stock mean tokens | Stock cap hits | v5.2 mean tokens | v5.2 cap hits |
|---|---|---|---|---|
| p1_html | 12989 | 40/108 | 10143 | 19/108 |
| p2_sim | 10355 | 20/72 | 9221 | 14/72 |
| p3_tool | 178 | 0/180 | 107 | 0/180 |
| p4_direct | 794 | 4/120 | 362 | 3/120 |

Records: Stock 480, v5.2 480 (expected 480 each). Missing generations: Stock 0, v5.2 0.
