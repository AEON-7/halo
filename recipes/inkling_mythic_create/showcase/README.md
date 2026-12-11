# HALO v4 head-to-head feature showcase (stock Inkling-2-Mini vs Inkling-Mythic-Create)

**Packaged for the submission (local staging, 2026-12-11).** Results: [`gallery/SHOWCASE_INDEX.md`](gallery/SHOWCASE_INDEX.md) (all 30 prompts ranked by contrast,
side-by-side PNGs in `gallery/NN_<id>/side_by_side.png`). Exact reproduction: [`REPRODUCE.md`](REPRODUCE.md). MP4/GIF animations and raw generation
JSON files are kept out of git (size limits) and are listed for HF hosting in the staging note `MEDIA_FOR_HF.md`.
Headline: stock 28/90 vs ours 25/90 runs passed; ours leads on PCB layout, ngspice AC and PDE/field prompts, stock leads on scipy ODE prompts.

Fresh, verifiable engineering prompts where every answer is **executed and machine-checked**, then rendered with identical harness code for both models.

- `prompts.jsonl`: 30 prompts written 2026-12-11 (built by `build_prompts.py`). `decontam_check.py` found 0 shared 8-grams and 0 shared 13-grams with any v4 training or eval_v4 row (`decontam_report.json`).
  - CAD / 3D printing (7, CadQuery to STL): planetary gearset, enclosure, impeller, lightweighted bracket, flexure stage, threaded jar and cap, pin-fin heatsink.
  - Physics (12) across 4 solver methods:
    - A: scipy ODE (3): double pendulum, figure-eight three-body orbit, Hohmann transfer.
    - B: PDE / field (3): 2D heat equation vs exact solution, FDTD double slit, split-step quantum tunnelling.
    - C: rigid-body / contact (3): pymunk Galton board, Newton's cradle, hard-disk gas relaxing to Maxwell-Boltzmann.
    - D: FEM / EM (3): Warren truss, cantilever beam statics and modes, Biot-Savart solenoid.
  - Circuits (5, ngspice): Sallen-Key with schemdraw schematic, twin-T notch, CE amplifier, Wien oscillator, buck converter.
  - PCB (3): LDO breakout, 4-LED board, RC filter board with matching SPICE netlist. Each is DRC-checked, connectivity-checked and rendered.
  - Bonus (3): RDKit constrained molecule, two strict bare-JSON tool calls.
- `run_side_by_side.py`: generation (fixed seeds, logged decode params, raw output saved), then a sandboxed exec (`unshare -rn` with no network, rlimits and a timeout), then `lib/verify.py`, then `lib/render.py`.
- `build_contrast_gallery.py`: builds same-seed side-by-side PNG, MP4 and GIF files, ranks the contrast, and writes `gallery/SHOWCASE_INDEX.md` and `gallery/manifest.json`.
- `run_showcase.sh`: the one-command pipeline (see REPRODUCE.md).

Integrity rules: no hand edits to model output, and no retries beyond the fixed seeds. Verifiers recompute every metric from the saved arrays or geometry and never trust numbers the model reports. Both models get the same prompt, decode params, sandbox, verifier and renderer.

`tests/gold/` holds **orchestrator-written reference scripts** used only to self-test the harness (`./run_showcase.sh smoke`). They are not model outputs and must never be presented as such. `tests/gold/stock/` contains deliberately broken variants to exercise the FAIL paths.
