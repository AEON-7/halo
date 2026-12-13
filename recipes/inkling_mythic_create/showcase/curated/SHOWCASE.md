# Curated showcase: same-seed head-to-head (Inkling-Mythic-Create vs stock Inkling-2-Mini)

Every card below pairs **our model and the stock model on the exact same prompt, the exact same seed and the exact same decode settings**, scored by the exact same executed-code verifier. Nothing is retouched: the left panel is the image our model's own script rendered, the right panel shows what the stock model actually produced (traceback / loop tail copied verbatim from the run logs).

## How these were selected (read this first)

These are **hand-picked same-seed pairs where ours passed and stock failed**, taken from two larger runs that we are publishing in full: Stage B (12 prompts x 5 seeds, 60 runs per model: **ours 39/60 vs stock 33/60**, mean tokens 9,550 vs 13,560, 24,576-token cap hits 7 vs 16) and Stage 2 (9 prompts x 3 seeds, which includes CAD, PCB and circuit tasks (the training mix does contain 2,607 CadQuery / OpenSCAD / ngspice / PCB-calculation rows, nearly all in direct no-think mode, but none in the board-layout format these prompts use, and Stage 2 ran at `reasoning_effort` 0.9), where **stock did as well or better**: stock 12/27 vs ours 9/27). Each card's footer prints the *unselected* multi-seed score for that prompt, and the per-prompt token-cap hits for all seeds are printed under it, so a card never implies a better pass rate than the prompt actually has. Tasks where we tie or lose are in `STAGE_B_TABLE.md` / `CONFIRM_TABLE.md` (copied under `data/`).

Decode for every run: temperature 0.6, top_p 0.95, `reasoning_effort` 0.9, `skip_special_tokens` false, thinking on. Cap 24,576 completion tokens in Stage B, 32,768 in Stage 2. Pass = the task's verifier (`lib/verify*.py`) runs the model's code in a sandbox and checks numerical/physical invariants and the required artifacts. Serving: vLLM on Modal H200, one container per model.

## Cards

### 01. `chem_enzyme_inhibition` (seed 304)

![chem_enzyme_inhibition](cards/01_chem_enzyme_inhibition_s304.png)

- **Ours:** PASS, 7,701 completion tokens. **Stock:** FAIL, 24,576 tokens, looped to the 24,576-token cap, no final answer.
- **Honest multi-seed score for this prompt (all seeds, unselected):** Stage B 5-seed: Ours 2/5 vs Stock 0/5 | -60% tokens | Stock hit 24k cap 5/5
- **Token-cap hits over all seeds:** ours 0, stock 5.
- **Reproduce:** prompt `chem_enzyme_inhibition` in `spotlight_50/stageB/promptsB.jsonl`, `seed=304`, `max_tokens=24576`; per-run record, final answer, request body, script and exec log under `data/records/chem_enzyme_inhibition/{ours,stock}_s304/` (full raw think traces stay in the local run directories).

<details><summary>Exact prompt</summary>

```text
Initial-rate data (inhibitor I in uM, substrate S in mM, rate v in uM/min):
I=0 S=0.5 v=2.0001
I=0 S=1 v=3.4593
I=0 S=2 v=5.2895
I=0 S=4 v=7.1873
I=0 S=8 v=9.0181
I=0 S=16 v=10.0696
I=2 S=0.5 v=1.0403
I=2 S=1 v=1.9884
I=2 S=2 v=3.249
I=2 S=4 v=5.0773
I=2 S=8 v=7.3364
I=2 S=16 v=9.1201
I=5 S=0.5 v=0.6053
I=5 S=1 v=1.1169
I=5 S=2 v=2.0952
I=5 S=4 v=3.6447
I=5 S=8 v=5.2813
I=5 S=16 v=7.4423
Fit ALL 18 points globally by unweighted nonlinear least squares (scipy.optimize.curve_fit, starting from Vmax = 10, Km = 2, Ki = 2) to (a) competitive inhibition v = Vmax S / (Km (1 + I/Ki) + S) and (b) pure non-competitive inhibition v = Vmax S / ((Km + S)(1 + I/Ki)). Report both parameter sets and residual sums of squares, and pick the mechanism with the lower SSR.
Output: `results.json` = {"competitive": {"Vmax", "Km", "Ki", "ssr"}, "noncompetitive": {"Vmax", "Km", "Ki", "ssr"}, "best": "competitive" or "noncompetitive"} and `figure.png` (v vs S with fitted curves per I, Lineweaver-Burk plot, and residuals of both models). `figure.png` must be a publication-quality figure of at least 1600 x 1000 pixels (for example figsize (16, 10) at dpi 100 or higher) with labelled axes, a title, and legends or colorbars where relevant.

Deliverable rules (your script is executed automatically and checked by a program, so follow them exactly):
- In your final answer, give exactly one complete Python 3 script in a single ```python fenced code block.
- It runs non-interactively as `python solution.py` in an empty working directory, CPU only, no network, 180 s wall-clock limit. Available: numpy, scipy, matplotlib (Agg backend), sympy, mpmath, rdkit.
- Write exactly the output files listed above into the working directory (no subfolders). Do not open windows or show plots.
```

</details>

### 02. `phys_b_heat2d` (seed 302)

![phys_b_heat2d](cards/02_phys_b_heat2d_s302.png)

- **Ours:** PASS, 2,910 completion tokens. **Stock:** FAIL, 10,313 tokens, script crash `ValueError: operands could not be broadcast together with shapes (99,100) (99,99)`.
- **Honest multi-seed score for this prompt (all seeds, unselected):** Stage B: Ours 4/5 vs Stock 3/5 (7/8 vs 5/8 with Stage 2) | -39% tokens
- **Token-cap hits over all seeds:** ours 0, stock 0.
- **Reproduce:** prompt `phys_b_heat2d` in `spotlight_50/stageB/promptsB.jsonl`, `seed=302`, `max_tokens=24576`; per-run record, final answer, request body, script and exec log under `data/records/phys_b_heat2d/{ours,stock}_s302/` (full raw think traces stay in the local run directories).
- **Animation:** see `media/` (MP4 rendered by the harness from the model's own saved arrays).

<details><summary>Exact prompt</summary>

```text
Solve the 2D heat equation u_t = alpha (u_xx + u_yy) with alpha = 0.01 on the unit square with u = 0 on all edges and u(x, y, 0) = sin(pi x) sin(pi y), using a finite-difference method in numpy/scipy on a 101 x 101 grid including the boundary nodes (spacing 0.01). Integrate to t = 5 and store 51 snapshots at t = 0, 0.1, ..., 5.0. Accuracy target: max error against the exact solution below 1e-3 at every snapshot.
Output: `heat.npz` with x (101,), y (101,), t (51,), u (51, 101, 101) where u[k, j, i] is the value at (x[i], y[j]).

Deliverable rules (your script is executed automatically and checked by a program, so follow them exactly):
- In your final answer, give exactly one complete Python 3 script in a single ```python fenced code block.
- It runs non-interactively as `python solution.py` in an empty working directory, CPU only, no network, 180 s wall-clock limit. Available: numpy, scipy, matplotlib (Agg backend), cadquery, trimesh, manifold3d, shapely, pymunk, schemdraw, rdkit, sympy.
- Write exactly the output files listed above into the working directory (no subfolders). Do not open windows or show plots.
```

</details>

### 03. `phys_b_tunneling` (seed 302)

![phys_b_tunneling](cards/03_phys_b_tunneling_s302.png)

- **Ours:** PASS, 4,898 completion tokens. **Stock:** FAIL, 2,806 tokens, script crash `TypeError: 'int' object is not subscriptable` (`np.abs(psi)**2[x > 1.0]`).
- **Honest multi-seed score for this prompt (all seeds, unselected):** Stage B 5-seed: Ours 4/5 vs Stock 3/5 | -37% tokens
- **Token-cap hits over all seeds:** ours 0, stock 0.
- **Reproduce:** prompt `phys_b_tunneling` in `spotlight_50/stageB/promptsB.jsonl`, `seed=302`, `max_tokens=24576`; per-run record, final answer, request body, script and exec log under `data/records/phys_b_tunneling/{ours,stock}_s302/` (full raw think traces stay in the local run directories).
- **Animation:** see `media/` (MP4 rendered by the harness from the model's own saved arrays).
- Note: on this seed stock's crashing script was *shorter* (2,806 tokens vs our 4,898): the win here is that ours ran, conserved probability and matched the reference transmission; it is not a token-efficiency win on this seed.

<details><summary>Exact prompt</summary>

```text
Solve the 1D time-dependent Schrodinger equation (hbar = m = 1) with the split-step Fourier method in numpy on x in [-100, 100) with N = 4096 periodic points. Initial Gaussian wavepacket psi0 proportional to exp(-(x + 30)^2 / (4 sigma^2) + i k0 x), sigma = 5, k0 = 1.0, normalised to 1. Potential barrier V = 0.6 for |x| < 1, else 0. Time step 0.01, total time 60, store 121 snapshots at t = 0, 0.5, ..., 60. Report the transmission probability T (integral of |psi|^2 over x > 1 at t = 60) and reflection R (x < -1).
Outputs: `tunnel.npz` with x (4096,), V (4096,), t (121,), psi (121, 4096) complex; and `tunnel.json` with keys T and R.

Deliverable rules (your script is executed automatically and checked by a program, so follow them exactly):
- In your final answer, give exactly one complete Python 3 script in a single ```python fenced code block.
- It runs non-interactively as `python solution.py` in an empty working directory, CPU only, no network, 180 s wall-clock limit. Available: numpy, scipy, matplotlib (Agg backend), cadquery, trimesh, manifold3d, shapely, pymunk, schemdraw, rdkit, sympy.
- Write exactly the output files listed above into the working directory (no subfolders). Do not open windows or show plots.
```

</details>

### 04. `phys_phased_array` (seed 102)

![phys_phased_array](cards/04_phys_phased_array_s102.png)

- **Ours:** PASS, 9,664 completion tokens. **Stock:** FAIL, 11,662 tokens, script crash `ValueError: operands could not be broadcast together with shapes (399,399) (398,401)`.
- **Honest multi-seed score for this prompt (all seeds, unselected):** Stage 2 3-seed: Ours 2/3 vs Stock 1/3 | -39% tokens
- **Token-cap hits over all seeds:** ours 0, stock 0.
- **Reproduce:** prompt `phys_phased_array` in `spotlight_v4_final/confirm_prompts.jsonl`, `seed=102`, `max_tokens=32768`; per-run record, final answer, request body, script and exec log under `data/records/phys_phased_array/{ours,stock}_s102/` (full raw think traces stay in the local run directories).
- **Animation:** see `media/` (MP4 rendered by the harness from the model's own saved arrays).

<details><summary>Exact prompt</summary>

```text
Simulate a steered 8-element phased-array transmitter with a 2D scalar wave finite-difference time-domain scheme in numpy: u_tt = c^2 (u_xx + u_yy), c = 1, domain x in [0, 2], y in [-1, 1], grid spacing h = 0.005 (401 x 401 nodes, array index [j, i] = (y[j], x[i])), time step dt = 0.5 h / c. The array is 8 hard point sources on the grid column at x = 0.2, at y_k = (k - 3.5) * 0.05 for k = 0..7 (half-wavelength spacing for f = 10, wavelength 0.1). Source k is driven at its node every step as u = a(t) sin(2 pi f (t - tau_k)) with f = 10, tau_k = y_k sin(25 deg) / c (this steers the main beam 25 degrees from the +x axis toward +y) and ramp a(t) = min(1, t / 0.5). Use a damping sponge of width 0.25 on all four outer edges (so reflections do not swamp the pattern) and u = 0 on the outer boundary. Run to t = 3.0.
Output: `beam.npz` with x (401,), y (401,), t_frames (F,), frames (F, 401, 401) float32 snapshots (F between 40 and 80, evenly spaced over [0, 3]), and intensity (401, 401) = time average of u^2 over t in [2.2, 3.0] (indexed [j, i]).

Deliverable rules (your script is executed automatically and checked by a program, so follow them exactly):
- In your final answer, give exactly one complete Python 3 script in a single ```python fenced code block.
- It runs non-interactively as `python solution.py` in an empty working directory, CPU only, no network, 300 s wall-clock limit. Available: numpy, scipy, matplotlib (Agg backend), cadquery, trimesh, manifold3d, shapely, schemdraw, rdkit, sympy.
- Write exactly the output files listed above into the working directory (no subfolders). Do not open windows or show plots.
```

</details>

### 05. `math_membrane_modes` (seed 305)

![math_membrane_modes](cards/05_math_membrane_modes_s305.png)

- **Ours:** PASS, 7,993 completion tokens. **Stock:** FAIL, 11,008 tokens, script crash `AttributeError: 'PolarAxes' object has no attribute 'set_theta_ticks'`.
- **Honest multi-seed score for this prompt (all seeds, unselected):** Stage B 5-seed: Ours 4/5 vs Stock 3/5 | -49% tokens
- **Token-cap hits over all seeds:** ours 0, stock 0.
- **Reproduce:** prompt `math_membrane_modes` in `spotlight_50/stageB/promptsB.jsonl`, `seed=305`, `max_tokens=24576`; per-run record, final answer, request body, script and exec log under `data/records/math_membrane_modes/{ours,stock}_s305/` (full raw think traces stay in the local run directories).

<details><summary>Exact prompt</summary>

```text
A uniform circular membrane of radius 1 fixed on its rim has modes u = J_m(k r) cos(m phi) with k = j_{m,n} (the n-th positive zero of J_m). Compute the 8 lowest distinct eigenvalues k (counting each (m, n) once, m >= 0, n >= 1), sorted ascending, with their (m, n), by root-finding on the Bessel functions (scipy.special.jv with brentq, or scipy.special.jn_zeros), and the frequency ratios k / k_01.
Output: `results.json` = {"modes": [{"m": int, "n": int, "k": float}, ... 8 sorted by k], "ratios": [8 floats]} and `figure.png` (a 2 x 4 gallery of the 8 mode shapes as filled polar heat maps with the nodal lines drawn, titled with (m, n) and k). `figure.png` must be a publication-quality figure of at least 1600 x 1000 pixels (for example figsize (16, 10) at dpi 100 or higher) with labelled axes, a title, and legends or colorbars where relevant.

Deliverable rules (your script is executed automatically and checked by a program, so follow them exactly):
- In your final answer, give exactly one complete Python 3 script in a single ```python fenced code block.
- It runs non-interactively as `python solution.py` in an empty working directory, CPU only, no network, 120 s wall-clock limit. Available: numpy, scipy, matplotlib (Agg backend), sympy, mpmath, rdkit.
- Write exactly the output files listed above into the working directory (no subfolders). Do not open windows or show plots.
```

</details>

### 06. `phys_d_solenoid` (seed 302)

![phys_d_solenoid](cards/06_phys_d_solenoid_s302.png)

- **Ours:** PASS, 18,841 completion tokens. **Stock:** FAIL, 18,225 tokens, script crash `ValueError: operands could not be broadcast together with shapes (5142,3) (5142,256,3) (5142,3)`.
- **Honest multi-seed score for this prompt (all seeds, unselected):** Stage B 5-seed: Ours 4/5 vs Stock 3/5
- **Token-cap hits over all seeds:** ours 1, stock 1.
- **Reproduce:** prompt `phys_d_solenoid` in `spotlight_50/stageB/promptsB.jsonl`, `seed=302`, `max_tokens=24576`; per-run record, final answer, request body, script and exec log under `data/records/phys_d_solenoid/{ours,stock}_s302/` (full raw think traces stay in the local run directories).
- Note: this prompt has no token savings on average (-1%) and both models hit the cap once in five seeds. The card is about correctness on seed 302 only.

<details><summary>Exact prompt</summary>

```text
Compute the magnetic field of a finite solenoid by numerically integrating the Biot-Savart law over a discretised helical wire in numpy (vectorise it). Solenoid: radius 0.05 m, length 0.2 m centred on the origin along z, 200 turns, current 2 A. Compute B in the x-z plane (y = 0) on a grid x in [-0.15, 0.15] (61 points) by z in [-0.2, 0.2] (81 points), and Bz on the axis at 201 points z in [-0.2, 0.2]. Skip/regularise points that fall within 2 mm of the wire.
Output: `solenoid.npz` with x (61,), z (81,), Bx (81, 61), Bz (81, 61) in tesla (Bx[j, i] at (x[i], z[j])), z_axis (201,), Bz_axis (201,).

Deliverable rules (your script is executed automatically and checked by a program, so follow them exactly):
- In your final answer, give exactly one complete Python 3 script in a single ```python fenced code block.
- It runs non-interactively as `python solution.py` in an empty working directory, CPU only, no network, 240 s wall-clock limit. Available: numpy, scipy, matplotlib (Agg backend), cadquery, trimesh, manifold3d, shapely, pymunk, schemdraw, rdkit, sympy.
- Write exactly the output files listed above into the working directory (no subfolders). Do not open windows or show plots.
```

</details>

### 07. `mat_xrd_bragg` (seed 301)

![mat_xrd_bragg](cards/07_mat_xrd_bragg_s301.png)

- **Ours:** PASS, 12,952 completion tokens. **Stock:** FAIL, 24,576 tokens, looped to the 24,576-token cap, no final answer (stock loops on 4 of 5 seeds; ours on 3 of 5).
- **Honest multi-seed score for this prompt (all seeds, unselected):** Stage B 5-seed: Ours 2/5 vs Stock 1/5
- **Token-cap hits over all seeds:** ours 3, stock 4.
- **Reproduce:** prompt `mat_xrd_bragg` in `spotlight_50/stageB/promptsB.jsonl`, `seed=301`, `max_tokens=24576`; per-run record, final answer, request body, script and exec log under `data/records/mat_xrd_bragg/{ours,stock}_s301/` (full raw think traces stay in the local run directories).
- Note: ours also hit the cap on 3 of 5 seeds here (stock 4 of 5). Win is 2/5 vs 1/5, a small sample.

<details><summary>Exact prompt</summary>

```text
Compute ideal powder X-ray diffraction patterns (Cu K-alpha, wavelength 1.5406 angstrom) for three cubic crystals using the conventional cubic cell and the structure factor F(hkl) = sum over basis atoms of exp(2 pi i (h x + k y + l z)) with constant atomic scattering factor f = 1 (ignore f(theta) and thermal factors). Crystals: Fe (BCC, a = 2.8665 angstrom, basis: an atom at the cell corner and an atom at the body centre); Cu (FCC, a = 3.6149 angstrom, the usual 4-atom basis: a corner atom plus one atom at each of the three face-centre positions adjacent to that corner); Si (diamond cubic, a = 5.4309 angstrom, those same 4 FCC atoms plus 4 more, each displaced from one of them by a quarter of the cube's body diagonal). Group reflections by N = h^2 + k^2 + l^2: for every integer triple (h, k, l) (positive, negative and zero, N > 0) with that N, d = a / sqrt(N), Bragg 2theta = 2 asin(lambda / (2 d)); keep 20 <= 2theta <= 120 degrees. Intensity of a group = sum of |F|^2 over all its triples times the Lorentz-polarization factor LP = (1 + cos^2(2theta)) / (sin^2(theta) cos(theta)); drop groups whose summed |F|^2 is ~0 (systematic absences). Normalize each crystal so its strongest group has rel_intensity 100.
Output: `xrd.json` = {"Fe": [...], "Cu": [...], "Si": [...]}, each a list sorted by 2theta of objects {"N": int, "d": float (angstrom), "two_theta": float (degrees), "rel_intensity": float}.

Deliverable rules (your script is executed automatically and checked by a program, so follow them exactly):
- In your final answer, give exactly one complete Python 3 script in a single ```python fenced code block.
- It runs non-interactively as `python solution.py` in an empty working directory, CPU only, no network, 180 s wall-clock limit. Available: numpy, scipy, matplotlib (Agg backend), cadquery, trimesh, manifold3d, shapely, schemdraw, rdkit, sympy.
- Write exactly the output files listed above into the working directory (no subfolders). Do not open windows or show plots.
```

</details>

### 08. `phys_ising_2d` (seed 301)

![phys_ising_2d](cards/08_phys_ising_2d_s301.png)

- **Ours:** PASS, 6,254 completion tokens. **Stock:** FAIL, 9,783 tokens, script ran and passed 7 of 8 checks but never wrote the required >=1400x850 `figure.png`.
- **Honest multi-seed score for this prompt (all seeds, unselected):** Stage B 5-seed: Ours 4/5 vs Stock 4/5 | -33% tokens
- **Token-cap hits over all seeds:** ours 0, stock 0.
- **Reproduce:** prompt `phys_ising_2d` in `spotlight_50/stageB/promptsB.jsonl`, `seed=301`, `max_tokens=24576`; per-run record, final answer, request body, script and exec log under `data/records/phys_ising_2d/{ours,stock}_s301/` (full raw think traces stay in the local run directories).
- Note: **this is the weakest card.** Stock ties us 4/5 vs 4/5 on this prompt; on seed 301 stock's numbers were fine but it never saved the figure the spec requires. Use it as a spec-following example, not a capability win.

<details><summary>Exact prompt</summary>

```text
Simulate the 2D Ising model (J = 1, k_B = 1, zero field) on a 32 x 32 periodic lattice with Metropolis Monte Carlo (vectorised checkerboard updates are recommended for speed) at 21 evenly spaced temperatures from T = 1.5 to T = 3.5 inclusive, starting from an all-up lattice at the lowest T and re-using the final lattice of each temperature as the start of the next. Use at least 400 equilibration sweeps and 1000 measurement sweeps per temperature, fixed random seed. Measure the mean absolute magnetisation per spin <|m|> and the susceptibility chi = N (<m^2> - <|m|>^2) / T. Estimate T_c as the temperature of maximum chi, and also give Onsager's exact critical temperature.
Output: `results.json` = {"T": [21 floats], "m_abs": [21 floats], "chi": [21 floats], "Tc_estimate": float, "Tc_onsager": float} and `figure.png` (<|m|>(T) and chi(T) with T_c marked, plus lattice snapshots below, near and above T_c). `figure.png` must be a publication-quality figure of at least 1600 x 1000 pixels (for example figsize (16, 10) at dpi 100 or higher) with labelled axes, a title, and legends or colorbars where relevant.

Deliverable rules (your script is executed automatically and checked by a program, so follow them exactly):
- In your final answer, give exactly one complete Python 3 script in a single ```python fenced code block.
- It runs non-interactively as `python solution.py` in an empty working directory, CPU only, no network, 300 s wall-clock limit. Available: numpy, scipy, matplotlib (Agg backend), sympy, mpmath, rdkit.
- Write exactly the output files listed above into the working directory (no subfolders). Do not open windows or show plots.
```

</details>

## Animations (`media/`)

| file | what | source run | status |
|---|---|---|---|
| `phys_b_heat2d_ours_best_seed302.mp4` | 2D heat diffusion, 51 snapshots | ours, `phys_b_heat2d` s302 (the card 02 run) | head-to-head win on this seed |
| `phys_b_tunneling_ours_best_seed301.mp4` | split-step wave packet hitting a V=0.6 barrier | ours, `phys_b_tunneling` s301 | the s302 card run renders a bit-identical video (same sha256), because the physics is deterministic once the verifier passes |
| `phys_gray_scott_ours_best_seed304.mp4` | Gray-Scott reaction-diffusion pattern growth | ours, `phys_gray_scott` s304 | **efficiency showcase only**: stock also passes 5/5 on this prompt (ours -44% tokens); do not present as a pass-rate win |
| `phys_phased_array_ours_seed102.mp4` | steered 8-element phased array, FDTD | ours, `phys_phased_array` s102 (the card 04 run) | head-to-head win on this seed |

## Other results we are not showcasing as wins

CAD (CadQuery), PCB-layout and circuit (ngspice) tasks are **not** untrained: `Data-v4` has 2,607 hardware/EDA rows (1,031 `CAD`, 65 `CAD_X`, 23 `GEN_SCAD`, 1,031 `SPICE`, 396 `PCBC` thermal/trace calculations, 61 `PCB_X`), 2,595 of them at `reasoning_effort: none`. There are no KiCad / board-layout rows and none in the `board.json` format the `pcb_*` prompts require. In the 3-seed Stage 2 run (effort 0.9, 32k cap) stock tied or beat us on them (`cad_heatsink` 1/3 vs 1/3, `tf_pulley` 0/3 vs 0/3, `pcb_led8_bar` 1/3 vs 2/3, `pcb_led4` 1/3 vs 3/3, `ckt_ce_amp` 0/3 vs 2/3, `ckt_two_stage_preamp` 0/3 vs 0/3). `mat_graphene_bands` 0/5 vs 0/5 and `mol_constrained` 0/5 vs 1/5 in Stage B. They are in the full tables, not hidden.

### Direct-mode follow-up (`reasoning_effort` none, the mode those rows were trained in)

10 CAD/PCB/SPICE prompts x 5 fresh seeds (401-405), cap 4,096 tokens, T 0.6, same verifiers, 50 runs per model: **ours 2/50, stock 3/50**. Ours never emitted a thinking block (0/50, mean 1,542 tokens) and mostly failed on CadQuery API errors (`Workplane.fuse`, `polyline(..., unexpected kwarg)`), invented ngspice Python modules, or not following the 'one python script writing these files' format. Stock **ignores effort 0 and thinks anyway** (50/50 thinking blocks) and hit the 4,096 cap on 45/50 runs, so most of its failures are the cap, not wrong answers; its 3 passes are all `cad_heatsink`. The only prompt where ours leads is `tf_pulley` (2/5 vs 0/5, a prompt neither model passes at effort 0.9 with 32k). So direct mode does **not** unlock a CAD/PCB/SPICE advantage; it is a negative result and is reported as one. Per-prompt table:

| prompt | DIRECT effort=none, cap 4,096, seeds 401-405: ours / stock | HIGH effort=0.9, showcase_v4 (seeds 42-44, cap 12,288): ours / stock | HIGH effort=0.9, spotlight_v4_final (seeds 101-103, cap 32,768): ours / stock |
|---|---|---|---|
| `cad_heatsink` | 0/5 / 3/5 | 2/3 / 1/3 | 1/3 / 1/3 |
| `cad_enclosure` | 0/5 / 0/5 | 0/3 / 0/3 | not run |
| `tf_pulley` | 2/5 / 0/5 | not run | 0/3 / 0/3 |
| `cad_bracket` | 0/5 / 0/5 | 0/3 / 0/3 | not run |
| `pcb_led4` | 0/5 / 0/5 | 2/3 / 0/3 | 1/3 / 3/3 |
| `pcb_led8_bar` | 0/5 / 0/5 | not run | 1/3 / 2/3 |
| `pcb_rc_filter` | 0/5 / 0/5 | 0/3 / 1/3 | not run |
| `ckt_ce_amp` | 0/5 / 0/5 | 1/3 / 0/3 | 0/3 / 2/3 |
| `ckt_sallen_key` | 0/5 / 0/5 | 0/3 / 0/3 | not run |
| `ckt_wien` | 0/5 / 0/5 | 0/3 / 0/3 | not run |

Full outputs, scoring logs, SHA256SUMS: `final_pack/direct_eda_test/` (local).

## Files

- `cards/*.png` 8 same-seed contrast cards (2400 px wide)
- `media/*.mp4` animations (H.264, 960x720)
- `cards_meta.json` numbers printed on the cards, read from the run records
- `../build_cards.py` regenerates the cards from the run records (no network)
