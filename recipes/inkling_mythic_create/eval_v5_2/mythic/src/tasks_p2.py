"""Pillar 2 (Mythic-Create eval v5.2): 18 NEW held-out executable physics / math simulation tasks with analytic or high-precision references.
Frozen before inference. The 6 reused Pathfinder physics tasks (p1..p6) are verified by py_verify.py (unchanged checks)."""
import json, math, os, sys, subprocess
import numpy as np
import py_verify as PV
from py_verify import chk, close, figure_ok

SUF = ("Deliver one complete Python 3 script in a single " + chr(96) * 3 + "python code block. Available: Python 3.12 standard library, numpy, scipy "
       "and matplotlib (headless, Agg backend). It must finish in under 45 seconds on one CPU core, save a clear plot of the result as figure.png in the "
       "current directory, and print as its final stdout line RESULT: followed by one JSON object with the keys listed (plain numbers or lists).")
T = []
def add(i, title, body): T.append(dict(id=i, category="sim_new", title=title, kind="py", prompt=body + " " + SUF))

add("s01_qho_spectrum", "Quantum harmonic oscillator spectrum",
    "Find the lowest five energy levels of the 1D quantum harmonic oscillator H = -(1/2) d^2/dx^2 + x^2/2 (hbar = m = omega = 1) numerically with a finite-difference Hamiltonian on a large enough box, and plot the first four eigenfunctions offset by their energies inside the potential. RESULT keys: energies (list of the five lowest eigenvalues, ascending).")
add("s02_kepler_orbit", "Kepler orbit with a symplectic integrator",
    "Integrate a test particle around a point mass with GM = 1 starting at (1, 0) with velocity (0, 1.2) using a symplectic leapfrog / velocity-Verlet integrator for at least 10 orbits, measure the orbit from the trajectory and plot it. RESULT keys: period (measured orbital period), eccentricity, aphelion (maximum distance from the centre), max_rel_energy_error (max |E - E0| / |E0| over the run).")
add("s03_heat_equation", "1D heat equation decay",
    "Solve the heat equation u_t = u_xx on the unit interval, both ends held at zero, starting from the profile sin(pi x) + 0.5 sin(3 pi x), with a stable finite-difference scheme, and plot snapshots of u(x, t) for several times. RESULT keys: u_mid_t01 (u(0.5, 0.1)), total_heat_t01 (integral of u over [0, 1] at t = 0.1).")
add("s04_laplace_box", "Electrostatic potential in a box",
    "Solve Laplace's equation for the electrostatic potential inside the unit square with the top edge (y = 1) held at V = 1 and the other three edges grounded, using an iterative relaxation (Jacobi / Gauss-Seidel / SOR) or a direct sparse solve on a fine grid, and plot the potential with equipotential contours. RESULT keys: V_center (V(0.5, 0.5)), V_upper (V(0.5, 0.75)), V_left (V(0.25, 0.5)).")
add("s05_ising", "2D Ising model across the phase transition",
    "Run a Metropolis Monte Carlo simulation of the 2D ferromagnetic Ising model (J = 1, k_B = 1, no field) on a 32 x 32 periodic lattice at temperatures T = 1.5 and T = 3.5, starting from an ordered state, with enough equilibration and measurement sweeps, and plot magnetisation per spin versus temperature for a sweep of temperatures. RESULT keys: abs_m_T15 and abs_m_T35 (mean |magnetisation per spin| at the two temperatures).")
add("s06_lorenz_lyapunov", "Lorenz attractor Lyapunov exponent",
    "Estimate the largest Lyapunov exponent of the Lorenz system (sigma = 10, rho = 28, beta = 8/3) by integrating a reference trajectory and a nearby perturbed one with periodic renormalisation (Benettin method) over a long time, and plot the attractor in the x-z plane. RESULT keys: lyapunov (largest exponent, natural-log units per unit time).")
add("s07_feigenbaum", "Logistic-map period-doubling cascade",
    "Locate numerically the first period-doubling bifurcation points of the logistic map x -> r x (1 - x): r1 where period 1 becomes period 2, r2 (2 -> 4), r3 (4 -> 8) and r4 (8 -> 16), to at least 4 decimal places, estimate Feigenbaum's delta from them, and plot the bifurcation diagram. RESULT keys: r1, r2, r3, r4, delta_estimate ((r3 - r2) / (r4 - r3)).")
add("s08_tunneling", "Quantum tunnelling through a barrier",
    "Compute the transmission probability of a quantum particle (hbar = m = 1) through a rectangular potential barrier of height V0 = 1 on 0 <= x <= 2 by numerically integrating the stationary Schrodinger equation (e.g. transfer matrix or shooting / finite differences), for energies E = 0.5 and E = 1.5, and plot T(E) for 0 < E < 4. RESULT keys: T_E05, T_E15.")
add("s09_driven_resonance", "Driven damped oscillator resonance curve",
    "Simulate the driven damped oscillator x'' + 0.1 x' + x = cos(w t) numerically for a fine sweep of driving frequencies w around 1, measure the steady-state amplitude from the simulated motion (after transients die out), and plot the resonance curve. RESULT keys: w_peak (frequency of maximum measured amplitude), amp_peak (that amplitude).")
add("s10_van_der_pol", "Van der Pol limit cycle",
    "Integrate the Van der Pol oscillator x'' - mu (1 - x^2) x' + x = 0 with mu = 1 from a small initial condition until it settles on its limit cycle, measure the cycle and plot the phase portrait with several trajectories converging to it. RESULT keys: amplitude (maximum x on the limit cycle), period.")
add("s11_kuramoto", "Kuramoto synchronisation",
    "Simulate the Kuramoto model of N = 1000 phase oscillators d(theta_i)/dt = omega_i + (K/N) sum_j sin(theta_j - theta_i) with deterministic natural frequencies omega_i = 0.5 * tan(pi * (i - 0.5) / N - pi / 2), i = 1..N (quantiles of a Lorentzian with half-width 0.5), uniformly random initial phases, for coupling K = 3 and K = 0.5. Measure the time-averaged order parameter r = |mean(exp(i theta))| after transients and plot r(t) for both runs. RESULT keys: r_K3, r_K05.")
add("s12_brownian", "Brownian motion diffusion coefficient",
    "Simulate 2000 independent 2D Brownian particles with diffusion coefficient D = 0.5 (Euler-Maruyama, dt = 0.01, 1000 steps, numpy random generator with seed 1), compute the mean squared displacement curve, fit the diffusion coefficient from it and plot MSD(t) with the fit. RESULT keys: D_fit, msd_final (MSD at the last time).")
add("s13_spring_chain", "Normal modes of a mass-spring chain",
    "Simulate a chain of 10 equal masses (m = 1) connected by 11 identical springs (k = 1) between two fixed walls, starting from a random displacement, integrate the motion for a long time and measure the three lowest normal-mode angular frequencies from the FFT of the simulated displacements; also compute them exactly from the eigenvalues of the stiffness matrix and plot the spectrum. RESULT keys: omega_measured (three lowest from the simulation), omega_exact (three lowest from the eigenvalues).")
add("s14_gray_scott", "Gray-Scott pattern formation",
    "Simulate the Gray-Scott reaction-diffusion system on a 128 x 128 periodic grid with Du = 0.16, Dv = 0.08, F = 0.035, k = 0.065 (dt = 1, grid spacing 1, five-point Laplacian), starting from U = 1, V = 0 with a perturbed square seed in the centre, for at least 5000 steps until a spot / labyrinth pattern forms, and plot the final V field. Also save snapshots.npy: an array of at least 20 V fields (shape (T, 128, 128)) taken during the run, the last one being the final field. RESULT keys: mean_v and std_v (mean and standard deviation of the final V field).")
add("s15_projectile_drag", "Projectile with quadratic air drag",
    "A 1 kg projectile is launched from the ground at 50 m/s and 45 degrees in uniform gravity g = 9.81 m/s^2 with quadratic air drag F = -0.005 |v| v (newtons, kg/m coefficient). Integrate the motion accurately until it returns to launch height, compare with the drag-free trajectory, and plot both. RESULT keys: range (horizontal distance in m), max_height (m), flight_time (s).")
add("s16_string_modes", "Vibrating string spectrum",
    "Simulate a plucked string with the 1D wave equation u_tt = u_xx on 0 <= x <= 1 with fixed ends (wave speed 1), initially at rest in a triangular shape with its peak (height 0.01) at x = 0.3, using an explicit finite-difference leapfrog scheme, record the displacement at x = 0.2 over a long time and find the two lowest frequencies in its spectrum; plot the string shape at several times and the spectrum. RESULT keys: f1, f2 (two lowest spectral peak frequencies in cycles per unit time), energy_drift (max relative change of the discrete total energy).")
add("s17_hydrogen_radial", "Hydrogen atom s-states",
    "Find the three lowest l = 0 bound-state energies of the hydrogen atom in atomic units by solving the radial equation -(1/2) u'' - u / r = E u with u(0) = 0 on a finite-difference grid out to a large radius, and plot the three radial probability densities. RESULT keys: energies (three lowest, ascending).")
add("s18_boris_cyclotron", "Charged particle in magnetic and crossed fields",
    "Use the Boris pusher to integrate a particle with q = m = 1 in a uniform magnetic field B = (0, 0, 2) starting at the origin with velocity (1, 0, 0.5) and no electric field, measuring the gyration from the trajectory; then repeat with an added electric field E = (0, 1, 0) and measure the guiding-centre drift velocity. Plot both 3D trajectories. RESULT keys: radius (gyroradius), period (gyration period), pitch (distance moved along z per gyration), max_rel_energy_error (pure-B run), drift_vx (x component of the drift velocity in the crossed-field run).")

def lst(v, n): return isinstance(v, list) and len(v) >= n and all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v[:n])
def s01(r, w, c):
    e = r.get("energies"); chk(c, "five lowest levels = 0.5, 1.5, 2.5, 3.5, 4.5 (+/-0.01)", lst(e, 5) and all(abs(a - b) <= 0.01 for a, b in zip(sorted(e)[:5], (0.5, 1.5, 2.5, 3.5, 4.5))), e)
def s02(r, w, c):
    chk(c, "period = 14.9933 (+/-0.5%)", close(r.get("period"), 14.99332, rel=0.005), r.get("period"))
    chk(c, "eccentricity = 0.44 (+/-0.005)", close(r.get("eccentricity"), 0.44, ab=0.005), r.get("eccentricity"))
    chk(c, "aphelion = 2.5714 (+/-0.01)", close(r.get("aphelion"), 2.571429, ab=0.01), r.get("aphelion"))
    v = r.get("max_rel_energy_error"); chk(c, "symplectic: max_rel_energy_error < 1e-3", isinstance(v, (int, float)) and 0 <= v < 1e-3, v)
def s03(r, w, c):
    chk(c, "u(0.5, 0.1) = 0.37264 (+/-1e-3)", close(r.get("u_mid_t01"), 0.3726385, ab=1e-3), r.get("u_mid_t01"))
    ref = 2 / math.pi * math.exp(-math.pi ** 2 * 0.1) + 0.5 * 2 / (3 * math.pi) * math.exp(-9 * math.pi ** 2 * 0.1)
    chk(c, "total heat at t = 0.1 = %.5f (+/-1e-3)" % ref, close(r.get("total_heat_t01"), ref, ab=1e-3), r.get("total_heat_t01"))
def s04(r, w, c):
    chk(c, "V(0.5, 0.5) = 0.25 (+/-0.005)", close(r.get("V_center"), 0.25, ab=0.005), r.get("V_center"))
    chk(c, "V(0.5, 0.75) = 0.5405 (+/-0.008)", close(r.get("V_upper"), 0.540529, ab=0.008), r.get("V_upper"))
    chk(c, "V(0.25, 0.5) = 0.1820 (+/-0.005)", close(r.get("V_left"), 0.182028, ab=0.005), r.get("V_left"))
def s05(r, w, c):
    chk(c, "ordered phase: |m|(T=1.5) = 0.986 (Onsager) +/-0.03", close(r.get("abs_m_T15"), 0.9865, ab=0.03), r.get("abs_m_T15"))
    v = r.get("abs_m_T35"); chk(c, "disordered phase: |m|(T=3.5) < 0.15", isinstance(v, (int, float)) and 0 <= v < 0.15, v)
def s06(r, w, c):
    chk(c, "largest Lyapunov exponent = 0.906 (+/-0.07)", close(r.get("lyapunov"), 0.9056, ab=0.07), r.get("lyapunov"))
def s07(r, w, c):
    chk(c, "r1 = 3 (+/-1e-3), r2 = 3.449490 (+/-1e-3)", close(r.get("r1"), 3.0, ab=1e-3) and close(r.get("r2"), 3.449490, ab=1e-3), (r.get("r1"), r.get("r2")))
    chk(c, "r3 = 3.544090 (+/-1e-3), r4 = 3.564407 (+/-1e-3)", close(r.get("r3"), 3.544090, ab=1e-3) and close(r.get("r4"), 3.564407, ab=1e-3), (r.get("r3"), r.get("r4")))
    chk(c, "delta_estimate = 4.66 (+/-0.25)", close(r.get("delta_estimate"), 4.656, ab=0.25), r.get("delta_estimate"))
def s08(r, w, c):
    chk(c, "T(E=0.5) = 0.07065 (+/-2%)", close(r.get("T_E05"), 0.0706508, rel=0.02), r.get("T_E05"))
    chk(c, "T(E=1.5) = 0.78394 (+/-2%)", close(r.get("T_E15"), 0.7839403, rel=0.02), r.get("T_E15"))
def s09(r, w, c):
    chk(c, "w_peak = 0.9975 (+/-0.006)", close(r.get("w_peak"), 0.997497, ab=0.006), r.get("w_peak"))
    chk(c, "amp_peak = 10.01 (+/-2.5%)", close(r.get("amp_peak"), 10.0125, rel=0.025), r.get("amp_peak"))
def s10(r, w, c):
    chk(c, "limit-cycle amplitude = 2.0086 (+/-0.02)", close(r.get("amplitude"), 2.00862, ab=0.02), r.get("amplitude"))
    chk(c, "limit-cycle period = 6.6633 (+/-0.04)", close(r.get("period"), 6.66329, ab=0.04), r.get("period"))
def s11(r, w, c):
    chk(c, "r(K=3) = sqrt(1 - 1/3) = 0.816 (+/-0.05)", close(r.get("r_K3"), 0.81650, ab=0.05), r.get("r_K3"))
    v = r.get("r_K05"); chk(c, "r(K=0.5) incoherent < 0.15", isinstance(v, (int, float)) and 0 <= v < 0.15, v)
def s12(r, w, c):
    chk(c, "D_fit = 0.5 (+/-6%)", close(r.get("D_fit"), 0.5, rel=0.06), r.get("D_fit"))
    chk(c, "MSD(t = 10) = 4 D t = 20 (+/-6%)", close(r.get("msd_final"), 20.0, rel=0.06), r.get("msd_final"))
def s13(r, w, c):
    ex = [2 * math.sin(n * math.pi / 22) for n in (1, 2, 3)]
    m = r.get("omega_measured"); e = r.get("omega_exact")
    chk(c, "omega_exact = 2 sin(n pi / 22), n = 1..3 (+/-1e-4)", lst(e, 3) and all(abs(a - b) <= 1e-4 for a, b in zip(sorted(e)[:3], ex)), e)
    chk(c, "omega_measured from the simulated FFT within 2% of exact", lst(m, 3) and all(abs(a - b) <= 0.02 * b for a, b in zip(sorted(m)[:3], ex)), m)
def s14(r, w, c):
    s = PV.snaps(w, 3)
    chk(c, "snapshots.npy: >= 20 frames of shape (128, 128), finite", s is not None and s.ndim == 3 and s.shape[1:] == (128, 128), None if s is None else s.shape)
    if s is not None and s.ndim == 3:
        last = s[-1]; chk(c, "final V field forms a pattern (std > 0.02) with values in [0, 1]", float(last.std()) > 0.02 and last.min() >= -1e-6 and last.max() <= 1 + 1e-6, f"std={float(last.std()):.4f} range=[{float(last.min()):.3f},{float(last.max()):.3f}]")
        chk(c, "reported mean_v / std_v match the saved final field (+/-1e-3)", close(r.get("mean_v"), float(last.mean()), ab=1e-3) and close(r.get("std_v"), float(last.std()), ab=1e-3), (r.get("mean_v"), r.get("std_v")))
    else:
        chk(c, "final V field forms a pattern (std > 0.02) with values in [0, 1]", False, "no snapshots"); chk(c, "reported mean_v / std_v match the saved final field (+/-1e-3)", False, "no snapshots")
def s15(r, w, c):
    chk(c, "range = 136.26 m (+/-0.5%)", close(r.get("range"), 136.2647, rel=0.005), r.get("range"))
    chk(c, "max_height = 43.73 m (+/-0.5%)", close(r.get("max_height"), 43.7310, rel=0.005), r.get("max_height"))
    chk(c, "flight_time = 5.943 s (+/-0.5%)", close(r.get("flight_time"), 5.943063, rel=0.005), r.get("flight_time"))
def s16(r, w, c):
    chk(c, "f1 = 0.5 (+/-2%)", close(r.get("f1"), 0.5, rel=0.02), r.get("f1"))
    chk(c, "f2 = 1.0 (+/-2%)", close(r.get("f2"), 1.0, rel=0.02), r.get("f2"))
    v = r.get("energy_drift"); chk(c, "energy_drift < 2%", isinstance(v, (int, float)) and 0 <= v < 0.02, v)
def s17(r, w, c):
    e = r.get("energies"); chk(c, "E = -1/2, -1/8, -1/18 (+/-1.5%)", lst(e, 3) and all(abs(a - b) <= 0.015 * abs(b) for a, b in zip(sorted(e)[:3], (-0.5, -0.125, -1 / 18))), e)
def s18(r, w, c):
    chk(c, "gyroradius = 0.5 (+/-1%)", close(r.get("radius"), 0.5, rel=0.01), r.get("radius"))
    chk(c, "gyration period = pi (+/-1%)", close(r.get("period"), math.pi, rel=0.01), r.get("period"))
    chk(c, "pitch = pi/2 (+/-1%)", close(r.get("pitch"), math.pi / 2, rel=0.01), r.get("pitch"))
    v = r.get("max_rel_energy_error"); chk(c, "Boris conserves energy in pure B (< 1e-8)", isinstance(v, (int, float)) and 0 <= v < 1e-8, v)
    chk(c, "E x B drift_vx = E/B = 0.5 (+/-2%)", close(r.get("drift_vx"), 0.5, rel=0.02), r.get("drift_vx"))
NEW = {t["id"]: globals()[t["id"][:3]] for t in T}
assert len(T) == 18

def run_py(code, work, timeout=60):
    os.makedirs(work, exist_ok=True); open(os.path.join(work, "main.py"), "w").write(code)
    env = dict(os.environ, MPLBACKEND="Agg", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", PYTHONHASHSEED="0")
    try:
        p = subprocess.run([PV.PY, "main.py"], cwd=work, capture_output=True, text=True, timeout=timeout, env=env); out, err, rc = p.stdout, p.stderr, p.returncode
    except subprocess.TimeoutExpired as e:
        out = e.stdout.decode(errors="ignore") if isinstance(e.stdout, bytes) else (e.stdout or ""); err, rc = "TIMEOUT", -9
    open(os.path.join(work, "exec.log"), "w").write(f"rc={rc}\n--stdout--\n{out[-4000:]}\n--stderr--\n{err[-4000:]}")
    res = None
    for line in out.splitlines()[::-1]:
        if line.startswith("RESULT:"):
            try: res = json.loads(line[7:].strip())
            except Exception: res = None
            break
    return rc, res, err
def verify_new(code, work, tid):
    c = []; rc, res, err = run_py(code, work)
    chk(c, "script exits 0 within 60 s wall (45 s budget)", rc == 0, (err or "").strip().splitlines()[-1][:150] if rc else "ok")
    chk(c, "final line RESULT: {json} parses", isinstance(res, dict), "")
    chk(c, "figure.png saved (>= 200 x 150)", figure_ok(work))
    if isinstance(res, dict):
        try: NEW[tid](res, work, c)
        except Exception as e: chk(c, "task checks ran", False, f"{type(e).__name__}: {e}")
    else: chk(c, "task checks ran", False, "no RESULT")
    return c
def verify(code, work, tid):
    return PV.verify_py(code, work, tid) if tid in ("p1_lid_cavity", "p2_double_pendulum", "p3_fdtd_slab", "p4_figure_eight", "p5_nlse_solitons", "p6_fput") else verify_new(code, work, tid)
