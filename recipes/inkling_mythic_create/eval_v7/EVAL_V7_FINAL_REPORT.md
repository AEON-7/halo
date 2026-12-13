# Eval v7 FINAL — Fresh, Frozen 3-Seed B1–B5 HALO Benchmark (Stock vs v5.2)

190 brand-new prompts × 3 seeds (2001/2002/2003) = 570 runs per model, zero CadQuery/OCCT dependencies. Stock = `thinkingmachines/Inkling-2-Mini` (shard sha 65e60f51…); v5.2 = `AEON-7/Inkling-Mythic-Create` @ db35e6f0 / 6af0d616 (shard sha bf3af029…, verified in all 8 containers). Identical vLLM v0.35.0 settings on H200 (max-model-len 20480, T=0.6, top_p=0.95; effort 0.9 / 16k cap for B1, B5; effort 0 / 2k cap for B2–B4). Scoring: frozen deterministic local verifiers (Playwright headless Chrome for HTML/SVG, sqlite3 / sandboxed Python for data, JSON-schema + semantic checks for tools); unit = prompt (mean over 3 seeds), paired bootstrap 10k.

## Integrity
- 13-gram contamination vs Data-v4 (phase1-3 + smpo_pairs), GRPO optB_rep8, v5 prompt pool, Track A/B (Eval-v5_2 mythic jobs), discovery_sweep_300 AND eval_v6_b1b6 prompts_220: **0 / 190** (`contam_check.json`). All boilerplate grader-contract text was rewritten so it shares no 13-gram with v6/discovery.
- Self-test: valid fixtures 190/190 pass, broken fixtures 0/380 pass (effort-0 thinking fixtures correctly fail strict and pass lenient). Repeat-consistency: 40 B1/B5 HTML fixture rows re-scored 2× → **0 pass/check mismatches**.
- `FROZEN_MANIFEST.json` (21 files: prompts, jobs, Modal script, contam check, every scorer/task/vendor/self-test file) written 08:39 EST before Modal; verified OK after Modal, before scoring and after scoring.
- Modal: one app `imc-v5_2-eval-v7-final-b1b5` (ap-UVdS5Y2F9nkBWMGzWSPJ16, 8× H200 containers, 4 shards/model), 08:39:43 → 08:48:23 EST (497 s local wall), 3718 container-s ≈ 1.03 H200-h ≈ **$4.69 GPU, ≈ $5.87 total** (list-price estimate). `modal app list --json` after: state stopped, **tasks "0"**.
- Finish reasons: Stock stop 403 / length 167; v5.2 stop 528 / length 42. 0 errors, 0 missing rows.

## Results (pass %, mean ± std across 3 seeds)

| Block | Stock | v5.2 | Δ pts [95% CI] | W/L/T (prompts) | cap hits (of runs) | mean tokens |
|---|---|---|---|---|---|---|
| B1 Interactive science dashboards | 66.7 ± 5.9 | 78.3 ± 6.6 | **+11.6** [+2.5, +20.8] | 16/5/19 | 36 → 7 | 12897 → 8615 |
| B2 Direct SVG diagrams | 0.0 ± 0.0 | 65.0 ± 2.0 | **+65.0** [+55.0, +75.0] | 36/0/4 | 82 → 15 | 1914 → 1161 |
| B3 Direct data (SQL/regex/transforms/extraction) | 0.0 ± 0.0 | 88.3 ± 1.2 | **+88.3** [+78.3, +96.7] | 36/0/4 | 9 → 0 | 611 → 115 |
| B4 Unseen tool calling | 0.0 ± 0.0 | 70.8 ± 2.4 | **+70.8** [+56.7, +83.3] | 31/0/9 | 0 → 0 | 162 → 110 |
| B5 Playable HTML5 games | 50.0 ± 9.8 | 73.3 ± 4.7 | **+23.3** [+11.1, +35.6] | 17/2/11 | 40 → 20 | 14026 → 11796 |
| **Pooled B1–B5 (190 prompts, 570 runs/model)** | 21.9 ± 1.7 | 75.3 ± 2.0 | **+53.4** [+47.0, +59.6] | 136/7/47 | 167 → 42 | 5495 → 3968 |

## effort=0 blocks: obedience and correct-if-thinking-allowed

| Block | Strict Stock → v5.2 | Obeyed effort=0 | Correct if thinking allowed | Lenient Δ [CI] |
|---|---|---|---|---|
| B2 Direct SVG diagrams | 0.0 → 65.0 | 0.0% → 100.0% | 25.0% → 65.0% | +40.0 [+28.3, +50.8] |
| B3 Direct data (SQL/regex/transforms/extraction) | 0.0 → 88.3 | 0.0% → 100.0% | 86.7% → 88.3% | +1.6 [-5.8, +8.3] |
| B4 Unseen tool calling | 0.0 → 70.8 | 0.0% → 72.5% | 97.5% → 98.3% | +0.8 [+0.0, +2.5] |

## Findings
- **Every block is a positive win with a CI above zero.** Pooled B1–B5: **21.9% → 75.3% (+53.4 [+47.0, +59.6], 136W / 7L)**.
- **B1 Science dashboards: +11.6 [+2.5, +20.8], 16W/5L.** This is smaller than v6 (+30.8), because Stock did better on this set (66.7%). 36 of Stock’s 40 failed runs hit the 16k cap while thinking; v5.2 hits it 7 times. v5.2 also uses about 33% fewer tokens (8.6k vs 12.9k).
- **B2 Direct SVG: +65.0 strict, and still +40.0 [+28.3, +50.8] if thinking is allowed** (25.0% → 65.0%). This is a real content win, not just obedience.
- **B3 data and B4 tools: the strict wins come from obedience and latency.** With thinking allowed the two models tie (B3 86.7 vs 88.3; B4 97.5 vs 98.3). v5.2 obeys effort=0 on 100% of B3 runs and 72.5% of B4 runs; it uses 5× fewer tokens on B3 (115 vs 611).
- **B5 Playable games: +23.3 [+11.1, +35.6], 17W/2L.** The control checks send real Playwright key and mouse input and read the live game state.

## Brand-new v5.2-only showcase candidates (v5.2 3/3 seeds, Stock ≤ 1/3)
- **Science dashboards** (2): `e13_venturi` (Stock 1/3), `e14_wind_turbine` (Stock 1/3)
- **Playable games (passed real key/mouse control checks)** (6): `h03_alien_wave` (Stock 1/3), `h05_falling_blocks` (Stock 1/3), `h11_tile_merge` (Stock 1/3), `h12_archery` (Stock 0/3), `h19_asteroid_miner` (Stock 1/3), `h29_dice_poker` (Stock 1/3)
- **Direct SVG diagrams (Stock 0/3)** (14): `w01_food_web` (Stock 0/3), `w02_osi_stack` (Stock 0/3), `w04_grouped_bars` (Stock 0/3), `w05_tooth` (Stock 0/3), `w06_moon_phases` (Stock 0/3), `w08_hydraulic_press` (Stock 0/3), `w10_pulley_block` (Stock 0/3), `w13_funnel` (Stock 0/3), `w16_em_spectrum` (Stock 0/3), `w26_drivetrain` (Stock 0/3), `w27_bar_magnet` (Stock 0/3), `w31_resistor_bands` (Stock 0/3), `w32_wasd_keys` (Stock 0/3), `w39_candlesticks` (Stock 0/3)
- Next tier: B1 `e29_shaft_torsion` and `e31_op_amp` (v5.2 2/3, Stock 0/3).

Artifacts: `results/v5_2/<block>/<id>/s2001/` (index.html + shot.png, or out.svg + render.png); seeds s2002/s2003 sit beside it.

Nothing live was touched: Space, HF repos, the GitHub branch, showcase_v5_2_final, staged_repo, discovery_sweep_300 and eval_v6_b1b6. Nothing was published.
