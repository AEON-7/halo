# HALO v4 feature showcase: stock Inkling-2-Mini vs Inkling-Mythic-Create

Generated 2026-12-11 12:24:43 EST from `results` (prompts.jsonl sha256 `701aa9018ab63170`). Reproduce exactly from the saved raw generations with no GPU: see [`../REPRODUCE.md`](../REPRODUCE.md), section 2A.

Every panel is real, unedited model output: the model's code was executed in a sandbox and checked by `lib/verify.py`; all visuals are rendered by the same harness code (`lib/render.py`) for both models. Both panels in each comparison use the same seed and decode parameters.

## Where the contrast is (pass rate by simulation/code method)

| method | stock | ours | delta |
|---|---:|---:|---:|
| pcb_layout | 0/6 | 2/6 | +0.33 |
| ngspice_ac | 0/9 | 1/9 | +0.11 |
| B_pde | 5/9 | 6/9 | +0.11 |
| cadquery | 2/21 | 2/21 | +0.00 |
| rdkit | 0/3 | 0/3 | +0.00 |
| C_rigid | 0/9 | 0/9 | +0.00 |
| D_em | 0/3 | 0/3 | +0.00 |
| ngspice_tran | 0/6 | 0/6 | +0.00 |
| D_fem | 5/6 | 4/6 | -0.17 |
| tool_json | 6/6 | 5/6 | -0.17 |
| pcb_layout+ngspice | 1/3 | 0/3 | -0.33 |
| A_ode | 9/9 | 5/9 | -0.44 |

## By category

| category | stock | ours | delta |
|---|---:|---:|---:|
| pcb | 1/9 | 2/9 | +0.11 |
| circuit | 0/15 | 1/15 | +0.07 |
| cad | 2/21 | 2/21 | +0.00 |
| physics | 19/36 | 15/36 | -0.11 |
| bonus | 6/9 | 5/9 | -0.11 |

## Ranked comparisons (starkest first)

| # | class | item | method | stock pass | ours pass | contrast | media |
|---:|---|---|---|---:|---:|---:|---|
| 1 | STARK_WIN | 4-channel LED indicator PCB | pcb_layout | 0/3 | 2/3 | +1.00 | [png](01_pcb_led4/side_by_side.png) |
| 2 | WIN | BJT common-emitter amplifier (gain 20) | ngspice_ac | 0/3 | 1/3 | +0.60 | [png](02_ckt_ce_amp/side_by_side.png) |
| 3 | STARK_WIN | Pin-fin heatsink (exact volume check) | cadquery | 1/3 | 2/3 | +0.50 | [png](03_cad_heatsink/side_by_side.png) (mp4/gif: HF-hosted, not in git) |
| 4 | WIN | 2D heat equation vs exact solution | B_pde | 2/3 | 3/3 | +0.50 | [png](04_phys_b_heat2d/side_by_side.png) (mp4/gif: HF-hosted, not in git) |
| 5 | WIN | 2D wave double-slit interference | B_pde | 0/3 | 1/3 | +0.50 | [png](05_phys_b_double_slit/side_by_side.png) (mp4/gif: HF-hosted, not in git) |
| 6 | WIN | Constrained drug-like molecule design | rdkit | 0/3 | 0/3 | +0.30 | [png](06_mol_constrained/side_by_side.png) |
| 7 | WIN | Newton's cradle (elastic contact) | C_rigid | 0/3 | 0/3 | +0.24 | [png](07_phys_c_cradle/side_by_side.png) (mp4/gif: HF-hosted, not in git) |
| 8 | WIN | Galton board (pymunk rigid-body contact) | C_rigid | 0/3 | 0/3 | +0.15 | [png](08_phys_c_galton/side_by_side.png) (mp4/gif: HF-hosted, not in git) |
| 9 | TIE | Printable planetary gearset (5 bodies) | cadquery | 0/3 | 0/3 | +0.00 | [png](09_cad_planetary/side_by_side.png) |
| 10 | TIE | Electronics enclosure with bosses, vents, USB-C cutout | cadquery | 0/3 | 0/3 | +0.00 | [png](10_cad_enclosure/side_by_side.png) |
| 11 | TIE | Swept-blade centrifugal impeller | cadquery | 0/3 | 0/3 | +0.00 | [png](11_cad_impeller/side_by_side.png) |
| 12 | TIE | Lightweighted gusseted L-bracket | cadquery | 0/3 | 0/3 | +0.00 | [png](12_cad_bracket/side_by_side.png) |
| 13 | TIE | Threaded jar + screw cap (true helical thread) | cadquery | 0/3 | 0/3 | +0.00 | [png](13_cad_jar/side_by_side.png) |
| 14 | TIE | Hard-disk gas relaxing to Maxwell-Boltzmann | C_rigid | 0/3 | 0/3 | +0.00 | [png](14_phys_c_gas/side_by_side.png) |
| 15 | TIE | Cantilever FEM: deflection + vibration modes | D_fem | 2/3 | 2/3 | +0.00 | [png](15_phys_d_beam/side_by_side.png) (mp4/gif: HF-hosted, not in git) |
| 16 | TIE | Finite solenoid magnetic field (Biot-Savart) | D_em | 0/3 | 0/3 | +0.00 | [png](16_phys_d_solenoid/side_by_side.png) |
| 17 | TIE | Sallen-Key Butterworth LPF + schemdraw schematic | ngspice_ac | 0/3 | 0/3 | +0.00 | [png](17_ckt_sallen_key/side_by_side.png) |
| 18 | TIE | 60 Hz twin-T notch filter | ngspice_ac | 0/3 | 0/3 | +0.00 | [png](18_ckt_twin_t_notch/side_by_side.png) |
| 19 | TIE | Self-starting Wien-bridge oscillator 1 kHz | ngspice_tran | 0/3 | 0/3 | +0.00 | [png](19_ckt_wien/side_by_side.png) |
| 20 | TIE | 12 V to 5 V buck converter (switching sim) | ngspice_tran | 0/3 | 0/3 | +0.00 | [png](20_ckt_buck/side_by_side.png) |
| 21 | TIE | 3.3 V LDO breakout PCB layout | pcb_layout | 0/3 | 0/3 | +0.00 | [png](21_pcb_ldo/side_by_side.png) |
| 22 | TIE | Tool call: CNC job (units + date reasoning) | tool_json | 3/3 | 3/3 | +0.00 | [png](22_json_cnc_tool/side_by_side.png) |
| 23 | LOSS | RC filter PCB + matching SPICE netlist | pcb_layout+ngspice | 1/3 | 0/3 | -0.35 | [png](23_pcb_rc_filter/side_by_side.png) |
| 24 | LOSS | Tool call: SI unit conversion for beam check | tool_json | 3/3 | 2/3 | -0.36 | [png](24_json_beam_tool/side_by_side.png) |
| 25 | LOSS | Compliant parallel-flexure XY stage | cadquery | 1/3 | 0/3 | -0.50 | [png](25_cad_flexure/side_by_side.png) |
| 26 | LOSS | Chaotic double pendulum (energy-exact) | A_ode | 3/3 | 2/3 | -0.50 | [png](26_phys_a_double_pendulum/side_by_side.png) (mp4/gif: HF-hosted, not in git) |
| 27 | LOSS | Three-body figure-eight choreography | A_ode | 3/3 | 2/3 | -0.50 | [png](27_phys_a_figure8/side_by_side.png) (mp4/gif: HF-hosted, not in git) |
| 28 | LOSS | Quantum tunnelling (split-step Fourier) | B_pde | 3/3 | 2/3 | -0.50 | [png](28_phys_b_tunneling/side_by_side.png) (mp4/gif: HF-hosted, not in git) |
| 29 | LOSS | Warren truss bridge FEM | D_fem | 3/3 | 2/3 | -0.50 | [png](29_phys_d_truss/side_by_side.png) (mp4/gif: HF-hosted, not in git) |
| 30 | LOSS | Hohmann transfer LEO to GEO | A_ode | 3/3 | 1/3 | -1.00 | [png](30_phys_a_hohmann/side_by_side.png) (mp4/gif: HF-hosted, not in git) |

## Stark-contrast picks for the submission (2)

- **4-channel LED indicator PCB** (pcb_layout): stock 0/3, ours 2/3. ![pcb_led4](01_pcb_led4/side_by_side.png)
- **Pin-fin heatsink (exact volume check)** (cadquery): stock 1/3, ours 2/3. ![cad_heatsink](03_cad_heatsink/side_by_side.png)

## Where stock did better (reported for honesty)

- RC filter PCB + matching SPICE netlist (pcb_layout+ngspice): stock 1/3, ours 0/3
- Tool call: SI unit conversion for beam check (tool_json): stock 3/3, ours 2/3
- Compliant parallel-flexure XY stage (cadquery): stock 1/3, ours 0/3
- Chaotic double pendulum (energy-exact) (A_ode): stock 3/3, ours 2/3
- Three-body figure-eight choreography (A_ode): stock 3/3, ours 2/3
- Quantum tunnelling (split-step Fourier) (B_pde): stock 3/3, ours 2/3
- Warren truss bridge FEM (D_fem): stock 3/3, ours 2/3
- Hohmann transfer LEO to GEO (A_ode): stock 3/3, ours 1/3

## Media and raw data
This git folder holds the side-by-side PNGs only. The MP4/GIF animations and the raw generation files (`modal_out/ours.json`, `modal_out/stock.json`)
are too large for the repository limits and are planned for the HF eval repo; sha256 of the raw files: `../modal_out/SHA256SUMS`.

## Headline (all 30 prompts x 3 seeds = 90 runs per model)
stock 28/90 = 31.1% pass, ours 25/90 = 27.8% pass (mean partial-check score 0.311 stock vs 0.350 ours). Ours reached a final answer more often
(43 vs 31 finished within the 12,288-token cap), but stock passed more of its finished runs. Ours is ahead on PCB layout, ngspice AC and PDE/field
tasks and behind on scipy ODE tasks. These are 3-seed margins on fresh, deliberately hard engineering prompts.
