# eval_v5_2: the one eval command for Inkling-Mythic-Create v5.2

`bash recipes/inkling_mythic_create/eval_v5_2/eval.sh <MODEL_URL> <TAG>` sends every request in `jobs/eval_jobs_matched.jsonl` to a vLLM serve of ONE model
(served name `Inkling-2-Mini`, `--max-model-len 20480`), saves `results/raw/<TAG>_raw.jsonl`, then scores it locally (`score.sh`). Run it on the base model and on ours.
The request bodies are fixed in the job file, so both models get the same prompts, seeds, sampling and per-suite `max_tokens`.

| Suite | Prompts x seeds | max_tokens | reasoning_effort | Scorer |
|---|---|---:|---:|---|
| IFEval | 541 x (1000, 1001, 1002) | 16384 | 0.9 | `text/run_ifeval.py` (lm_eval IFEval checker, answer channel) |
| GSM8K (100) + MATH-500 (100) | 200 x (1000, 1001, 1002) | 8192 | 0.9 | `text/score.py` + `mathgrade.py` |
| Tool-call JSON | 76 x (1000, 1001, 1002) | 2048 | 0.0 | `text/run_tooljson.py` (strict `json.loads`, fences fail) |
| Pathfinder 5-category | 30 x (801, 802, 803) | 16384 | 0.9 | `verifiers/pathfinder_5cat/run_pf.py` (Playwright for HTML5, Python checks) |
| CadQuery-32 | 32 x (601, 602, 603) | 12288 | 0.9 | `verifiers/cad32_3dprint/run_cad32.py` (CadQuery execute, B-rep + watertight STL + dimension checks) |
| Complex CAD 12 | 12 x (901, 902, 903) | 16384 | 0.9 | `verifiers/cad_complex/run_complex.py` |
| direct_eda | 10 x (401-405) | 4096 | 0.0 | `verifiers/direct_eda_test/run_side_by_side.py` |
| Native CAD/SPICE | 6 x (501-505) | 8192 | 0.0 | `verifiers/native_cad_spice/run_native.py` (CadQuery / ngspice) |

Decode for every request: temperature 0.6, top_p 0.95, `skip_special_tokens: false`. `jobs/build_jobs_matched.py` is not needed to run (the job file is committed);
`jobs/eval_plan_matched.json` lists the caps and seeds. Dependencies: `requirements_eval.txt`, ngspice, Chromium for Playwright.

`results/` holds the measured run (base and v5.2 generated in the same Modal job, 8x H200, Dec 12 2026): `MATCHED_SCORECARD.md`, `matched_scorecard.json`,
per-run verdicts `records_compact.jsonl`, text-suite summaries `ab/`, and the raw generations `raw/*.jsonl.gz` (sha256 of the uncompressed files in `raw/SHA256SUMS.uncompressed`).
