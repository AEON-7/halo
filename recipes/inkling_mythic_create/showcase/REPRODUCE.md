# Reproduce the head-to-head showcase

The published head-to-head was generated on **Modal H200** (`modal_h200_gen.py`) and then executed, verified, rendered and ranked
**locally on CPU** with the harness in this folder. Both halves can be re-run independently. Generation is the only GPU step.

## 0. Environment (CPU side)
```
uv venv -p 3.12 venv_showcase
uv pip install --python venv_showcase/bin/python -r requirements_showcase.lock.txt
```
Also needed: the ngspice CLI (44.2; set `NGSPICE` if it is not at `/home/box/.local/bin/ngspice`), `ffmpeg`, and `unshare`
(the sandbox runs model code with `unshare -rn`, i.e. no network). See `ENVIRONMENT.txt`. If `venv_showcase/` is absent the scripts use
`$SHOWCASE_PY` or the current `python3`; export `SHOWCASE_PY=$PWD/venv_showcase/bin/python` to be explicit.
Prompts: `prompts.jsonl` (30 items, sha256 in `SHA256SUMS`; regenerate with `python build_prompts.py`). Decontamination: `python decontam_check.py`
(scans the v4 training files, `TRAIN_DIR`/`TRAIN_GLOB` overridable, plus `../eval/*_v4.jsonl`); result in `decontam_report.json`: 0 shared 8-grams, 0 shared 13-grams.

## 1. Harness self-test (no GPU, no model)
```
./run_showcase.sh smoke
```
Uses the synthetic fixtures in `tests/gold/` (orchestrator-written, **not** model outputs; see `tests/gold/README.md`).
Expected: 23/23 reference answers PASS, 0/7 deliberately broken variants PASS.

## 2A. Reproduce the published results from the saved raw generations (no GPU)
The raw Modal outputs `modal_out/ours.json` (527 generations: 90 showcase + 437 eval_v4) and `modal_out/stock.json` (90 showcase) are **not in git**
(multi-MB). They are meant to be hosted on the HF eval repo `AEON-7/Inkling-Mythic-Create-Eval-v4`; their sha256 values are pinned in `modal_out/SHA256SUMS`.
Download them into `modal_out/`, then:
```
python import_modal_out.py                 # checks sha256, writes results/<tag>/<id>/s<seed>/response.json + request.json
python run_side_by_side.py --tag stock --results results
python run_side_by_side.py --tag ours  --results results
python build_contrast_gallery.py --results results --out gallery
```
`run_side_by_side.py` reuses an existing `response.json` and never calls an endpoint, so this re-executes the saved model code in the sandbox,
re-verifies it and re-renders everything. Verified on 2026-12-11: all 360 imported response/request files were identical to the originals,
all 180 verdicts (pass, check fraction, stage, every check except wall-clock seconds) matched, and the rebuilt `SHOWCASE_INDEX.md` matched.
Side-by-side PNGs matched except for a few pixels of the printed script runtime.
Result summaries of the published run: `results/showcase_summary_{stock,ours}.json`, run metadata `results/MODAL_RUN.json`.

Clean eval_v4 rerun of ours (437 holdouts, from the same `ours.json`):
```
EVAL_PY=<python with the eval executor packages> python score_eval_v4_local.py modal_out/ours.json results/eval_v4_ours_h200_clean
```
It uses the staged scorer in `../eval/` (`eval_command_v4.py`, answer channel only). Verified: the summary is identical to the published
`results/eval_v4_ours_h200_clean.summary.json` (107/437 = 24.49%).

## 2B. Regenerate from scratch (GPU)
- Modal H200: `modal run modal_h200_gen.py` (needs Modal auth; writes `modal_out/{ours,stock}.json`). Ours = Inkling-Mythic-Create `main`
  (merged `if_final_v4_smpo` attention overlay rebuilt on stock by `build_model_dir.py`); stock = `thinkingmachines/Inkling-2-Mini`.
  vLLM v0.35.0, `--max-model-len 16384 --max-num-seqs 160 --gpu-memory-utilization 0.88 --language-model-only`. Then continue with 2A.
  Note: vLLM sampling is not guaranteed bit-identical across hardware/versions, so a fresh generation can differ run to run; 2A is the exact reproduction.
- Any OpenAI-compatible vLLM serve: serve stock `thinkingmachines/Inkling-2-Mini` and ours `AEON-7/Inkling-Mythic-Create` (`main`), then
  `URL=http://HOST:PORT ./run_showcase.sh stock`, `URL=http://HOST:PORT ./run_showcase.sh ours`, `./run_showcase.sh gallery`.
  `./run_showcase.sh all` is the original GB10 automation (specific to that machine).

Decode parameters (both models, all showcase runs): temperature 0.6, top_p 0.95, max_tokens 12288, `chat_template_kwargs.reasoning_effort` 0.9,
seeds 42, 43, 44, `skip_special_tokens` false. eval_v4: seed 1000, max_tokens 8192.

## Per-run artifacts (under `results/<tag>/<id>/s<seed>/`, produced by 2A/2B, not stored in git)
- `request.json`, `response.json` (raw model output, unmodified), `answer.txt`, `think.txt`
- `work/solution.py`: the extracted model code, unmodified; `work/exec.log`; the files the model wrote
- `record.json`: verdict with every check, its value and its target
- `work/render.png`, `work/render.mp4`

## Integrity rules
No hand edits to model output, no retries beyond the fixed seeds. Verifiers recompute every metric from saved arrays/geometry and never trust
numbers the model reports. Both models get the same prompt, decode parameters, sandbox, verifier and renderer; gallery pairs always use the same seed.
All 30 prompts are reported in `gallery/SHOWCASE_INDEX.md`, including the ones where stock did better.
