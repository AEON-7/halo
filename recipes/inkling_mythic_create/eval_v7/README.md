# Eval v7 FINAL: fresh, frozen 3-seed B1-B5 benchmark (Stock vs v5.2)

The one eval command of this submission: `bash recipes/inkling_mythic_create/eval_v7/eval.sh <MODEL_URL> <TAG> [OUT]` (see the header of `eval.sh`).
190 brand-new prompts x seeds 2001/2002/2003 = 570 requests per model. Stock and v5.2 were generated in the same Modal app (`ap-UVdS5Y2F9nkBWMGzWSPJ16`, 8x H200, vLLM v0.35.0) and scored locally by the frozen deterministic verifiers in `src/`.

| Block | Size | Stock | v5.2 | Delta pts [95% CI] | W/L/T |
|---|---|---:|---:|---|---|
| Interactive Science Dashboards | 40 prompts, effort 0.9, 16k cap | 66.7% | 78.3% | +11.6 [+2.5, +20.8] | 16/5/19 |
| Direct SVG Diagrams | 40 prompts, effort 0, 2k cap | 0.0% | 65.0% | +65.0 [+55.0, +75.0] | 36/0/4 |
| Direct Data: SQL, Regex & Extraction | 40 prompts, effort 0, 2k cap | 0.0% | 88.3% | +88.3 [+78.3, +96.7] | 36/0/4 |
| Unseen Tool Calling | 40 prompts, effort 0, 2k cap | 0.0% | 70.8% | +70.8 [+56.7, +83.3] | 31/0/9 |
| Playable HTML5 Games + Control Checks | 30 prompts, effort 0.9, 16k cap | 50.0% | 73.3% | +23.3 [+11.1, +35.6] | 17/2/11 |
| **Pooled B1-B5** | 190 prompts, 570 runs/model | **21.9%** | **75.3%** | **+53.4 [+47.0, +59.6]** | 136/7/47 |

## Effort-0 blocks: obedience and correct-if-thinking-allowed

| Block | Strict Stock -> v5.2 | Obeyed effort 0 | Correct if thinking allowed | Thinking-allowed delta [95% CI] | Mean tokens |
|---|---|---|---|---|---|
| Direct SVG Diagrams | 0.0% -> 65.0% | 0.0% -> 100.0% | 25.0% -> 65.0% | +40.0 [+28.3, +50.8] | 1914 -> 1161 |
| Direct Data: SQL, Regex & Extraction | 0.0% -> 88.3% | 0.0% -> 100.0% | 86.7% -> 88.3% | +1.6 [-5.8, +8.3] | 611 -> 115 |
| Unseen Tool Calling | 0.0% -> 70.8% | 0.0% -> 72.5% | 97.5% -> 98.3% | +0.8 [+0.0, +2.5] | 162 -> 110 |

## Companion run: same B2-B4 prompts with reasoning ON (`b2b4_reasoning_on/`)

Not part of the eval command. The same 120 frozen B2-B4 prompts x seeds 2001-2003, rerun for both models with `reasoning_effort` 0.9 and `max_tokens` 8192 (only those two fields differ from the frozen jobs; `JOBS_FROZEN.sha256` pins the job file, prompts, raw outputs and scores). Scored with the byte-identical frozen verifiers on the final answer (thinking expected, so obedience is not required, as on B1/B5).

| Reasoning ON (effort 0.9) | Stock | v5.2 | Delta pts [95% CI] | W/L/T | Cap hits | Mean tokens |
|---|---:|---:|---|---|---|---|
| Direct SVG Diagrams (40 prompts, 8k cap) | 61.7% | 69.2% | +7.5 [-3.3, +18.3] | 15/7/18 | 31 -> 13 | 5,726 -> 4,832 |
| Direct Data: SQL, Regex & Extraction (40 prompts, 8k cap) | 87.5% | 96.7% | +9.2 [+2.5, +17.5] | 6/0/34 | 9 -> 4 | 1,662 -> 1,086 |
| Unseen Tool Calling (40 prompts, 8k cap) | 97.5% | 97.5% | +0.0 [+0.0, +0.0] | 0/0/40 | 0 -> 0 | 216 -> 193 |
| **Pooled B2-B4 (120 prompts, 360 runs/model)** | **82.2%** | **87.8%** | **+5.6 [+1.4, +10.0]** | 21/7/92 | 40 -> 17 | 2,534 -> 2,037 |
| **All 5 blocks B1-B5, reasoning ON everywhere (B1/B5 as published at 16k; 570 runs/model)** | **73.9%** | **83.5%** | **+9.6 [+5.6, +13.7]** | 54/14/122 | 116 -> 44 | 6,530 -> 4,962 |

## Integrity
- `FROZEN_MANIFEST.json`: SHA-256 of the prompts, jobs, Modal script, contamination check and every scorer, written before generation; the copies here are byte-identical to it.
- `contam_check.json`: 0 of 190 prompts share a 13-gram with the training data (SFT, SMPO, GRPO), the earlier 4-area eval (earlier benchmark), the 300-prompt discovery sweep or the offline Eval v6 prompts.
- Self-test: valid fixtures 190/190 pass, broken fixtures 0/380 pass; 40 HTML rows re-scored twice, 0 mismatches.
- `results/raw/`: raw generations of the measured run (gzip; uncompressed sha256 in `SHA256SUMS.uncompressed`). `results/scores_*.jsonl`: per-run verdicts. `summary.json`: the aggregate (`python3 aggregate_dir.py` reproduces it).
- `run_score.py` runs the frozen `src/score.py` unchanged; it only points the verifier at a Chrome/Chromium binary.
- No CadQuery / OCCT: 3D CAD was explored offline (Eval v6) and is disclosed in the writeup and `submission.yaml` limitations.
