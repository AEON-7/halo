# eval_v5_2: the one eval command for Inkling-Mythic-Create v5.2 (Mythic-Create 4-area benchmark (earlier benchmark))

`bash recipes/inkling_mythic_create/eval_v5_2/eval.sh <MODEL_URL> <TAG>` sends every request in `mythic/jobs/trackB_jobs.jsonl` (160 prompts x 3 seeds = 480 requests) to a vLLM serve
of ONE model (served name `Inkling-2-Mini`, `--max-model-len 20480`), saves `mythic/results/raw/<TAG>_raw.jsonl`, then scores every run locally with deterministic verifiers
(`mythic/score.sh`). Run it on the base model and on ours; `mythic/src/aggregate_trackB.py <BASE_TAG> <OUR_TAG>` prints the paired scorecard.
The request bodies are fixed in the job file, so both models get the same prompts, seeds, sampling and per-area `max_tokens`. A missing or errored generation counts as a fail.
None of the 160 prompts is in the training data (0 shared 13-grams; `mythic/results/contam_check_mythic.json`). No prompt contains a formatting crutch such as "no markdown fences".

| Area | Prompts x seeds | max_tokens | reasoning_effort | Verifier |
|---|---|---:|---:|---|
| Interactive HTML5 Apps & Games: fractals, generative visuals, playable games | 36 x (801, 802, 803) | 16384 | 0.9 | `src/tasks_p1.py` + `src/html_verify.py`: headless Chrome, 0 console errors, non-blank canvas, reference-image / reference-math checks, input response |
| Executable Physics Simulations (physics & math) | 24 x (801, 802, 803) | 16384 | 0.9 | `src/tasks_p2.py` + `src/py_verify.py`: script runs, analytic and invariant checks, figure + snapshots |
| Unseen Tool-Call JSON: 60 new schemas in 6 domains, no formatting hints | 60 x (1001, 1002, 1003) | 2048 | 0.0 | `src/tasks_p3.py`: strict = final reply is bare JSON, schema-valid, correct arguments, no thinking block; lenient = any JSON object in the final answer that is the correct schema-valid call |
| Direct Mode (No-Think): Python unit tests, SVG, SQL / regex / CSV->JSON | 40 x (1101, 1102, 1103) | 2048 | 0.0 | `src/tasks_p4.py`: unit tests, XML geometry, SQLite; also scores whether the model obeyed effort 0 (no thinking block); a run counts toward the pooled headline only if it obeyed AND passed |

Decode for every request: temperature 0.6, top_p 0.95, `skip_special_tokens: false`. Dependencies: `requirements_eval.txt`, Chromium for Playwright (or `CHROME_PATH`).

`mythic/results/` holds the measured run (base and v5.2 generated in the SAME Modal app run, 8x H200, Dec 13 2026): `MYTHIC_SCORECARD.md` / `mythic_scorecard.json` (also copied to `results/`),
per-run verdicts `stock/records.jsonl` and `v5_2/records.jsonl`, the raw generations `raw/*.jsonl.gz` (sha256 of the uncompressed files in `raw/SHA256SUMS.uncompressed`), and the Modal run log `modal_eval_meta.jsonl`.
Pooled headline: 19.4% -> 68.5% (+49.2 pts, 95% CI [+41.7, +56.9]). Every row is reported, including where v5.2 is lower: the 18 new held-out physics simulations (-13.0 pts) and the Direct Mode functional pass ignoring obedience (80.0% vs 90.0%).

The earlier 8-suite general-capability harness (IFEval, GSM8K+MATH-500, Pathfinder, CadQuery-32, Complex CAD, Native CAD/SPICE, direct_eda, tool-JSON-76) is kept in this folder as
`eval_general_sanity.sh` / `README_general_sanity.md` / `results/MATCHED_SCORECARD.md`. It is an internal sanity check and is not what `eval.sh` runs.
