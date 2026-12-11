"""build_prompts.py -> prompts.jsonl  (HALO v4 showcase battery; fresh prompts written 2026-12-11, decontam-checked by decontam_check.py)."""
import json
CONTRACT = """

Deliverable rules (your script is executed automatically and checked by a program, so follow them exactly):
- In your final answer, give exactly one complete Python 3 script in a single ```python fenced code block.
- It runs non-interactively as `python solution.py` in an empty working directory, CPU only, no network, {limit} s wall-clock limit. Available: numpy, scipy, matplotlib (Agg backend), cadquery, trimesh, manifold3d, shapely, pymunk, schemdraw, rdkit, sympy.
- Write exactly the output files listed above into the working directory (no subfolders). Do not open windows or show plots."""
OPAMP = """.subckt OPAMP inp inn out
Rin inp inn 10Meg
E1 n1 0 inp inn 1e5
R1 n1 n2 1k
C1 n2 0 1.59u
B1 out 0 V=12*tanh(V(n2)/12)
.ends"""
Q3904 = ".model Q2N3904 NPN(Is=6.734f Xti=3 Eg=1.11 Vaf=74.03 Bf=416.4 Ne=1.259 Ise=6.734f Ikf=66.78m Xtb=1.5 Br=.7371 Nc=2 Isc=0 Ikr=0 Rc=1 Cjc=3.638p Mjc=.3085 Vjc=.75 Fc=.5 Cje=4.493p Mje=.2593 Vje=.75 Tr=239.5n Tf=301.2p Itf=.4 Vtf=4 Xtf=2 Rb=10)"
NET = """
- Also write `circuit.cir`: a complete ngspice netlist (title line first, last line `.end`) with NO `.control` block and NO analysis statements (.ac/.tran/.op/.dc); the checker appends its own analysis."""
PCB = """
- Write `board.json` describing a single-sided PCB (top copper only, no vias; use 0-ohm jumper components if nets must cross). Schema (all units mm, absolute board coordinates, origin bottom-left):
  {"board": {"width_mm": W, "height_mm": H},
   "components": [{"ref": "R1", "value": "10k", "footprint": "0805", "x": cx, "y": cy,
                   "pads": [{"num": "1", "x": px, "y": py, "w": pw, "h": ph, "net": "NETNAME"}]}],
   "tracks": [{"net": "NETNAME", "width_mm": 0.4, "points": [[x0, y0], [x1, y1]]}],
   "silkscreen": [{"text": "LABEL", "x": tx, "y": ty}]}
  Pads are axis-aligned rectangles centred at (x, y). A track connects to a pad by having a point inside the pad. Copper of different nets must keep >= {clr} mm clearance, all copper must stay >= 0.3 mm inside the board edge, and every net must be fully connected by tracks."""

P = []
def add(id, cat, method, title, prompt, verifier, render, limit=180, kind="code", **params):
    if kind == "code": prompt = prompt + CONTRACT.format(limit=limit)
    P.append(dict(id=id, category=cat, method=method, title=title, kind=kind, prompt=prompt, verifier=verifier, render=render, time_limit_s=limit, params=params))

# ---------------- CAD & 3D printing ----------------
add("cad_planetary", "cad", "cadquery", "Printable planetary gearset (5 bodies)",
"""Design a 3D-printable planetary gearset in CadQuery, laid out in its assembled position. Module 1.5 mm, 20-degree involute teeth (true involute flanks, not trapezoids): sun gear 12 teeth, three planet gears 12 teeth each at 120-degree spacing, internal ring gear 36 teeth whose outer diameter is 66 mm. Every gear is 8 mm thick (z from 0 to 8). Leave 0.3 mm total radial/flank clearance so no two parts touch. Sun has a 5 mm bore, each planet a 3 mm bore.
Output: `planetary.stl` containing all 5 parts as separate closed solids, in mm.""",
"cad", "cad", stl="planetary.stl", bodies=5, bbox=[66, 66, 8], bbox_tol=1.0, no_intersections=True)
add("cad_enclosure", "cad", "cadquery", "Electronics enclosure with bosses, vents, USB-C cutout",
"""Model a 3D-printable electronics enclosure base in CadQuery: outer size exactly 80 x 50 x 30 mm (x, y, z), 2 mm walls and 2 mm floor, open top, 1 mm outer vertical-edge fillets. Inside the four corners put M3 mounting bosses: 6 mm outer diameter, 2.5 mm pilot hole, 8 mm tall above the floor, fused to the floor. Cut 6 vent slots (2 mm x 15 mm, through the wall) evenly along one 80 mm side wall, and a 9 x 3.5 mm USB-C cutout through one 50 mm end wall, centred, 5 mm above the floor bottom.
Output: `enclosure.stl` (single closed solid, mm).""",
"cad", "cad", stl="enclosure.stl", bodies=1, bbox=[80, 50, 30], bbox_tol=0.4, vol_range=[15000, 40000], min_genus=7)
add("cad_impeller", "cad", "cadquery", "Swept-blade centrifugal impeller",
"""Design a centrifugal pump impeller in CadQuery: 60 mm diameter, 3 mm thick back plate (z 0..3), central hub 20 mm diameter and 18 mm tall total (z 0..18) with a 5 mm through bore, and 6 backward-curved blades (each blade a curved arc-shaped wall about 2 mm thick, running from the hub to the plate rim, 15 mm tall above the plate) equally spaced. It must be one fused solid and rotationally symmetric (6-fold).
Output: `impeller.stl` (single closed solid, mm).""",
"cad", "cad", stl="impeller.stl", bodies=1, bbox=[60, 60, 18], bbox_tol=1.0, genus=1, com_axis_tol=0.3, vol_range=[11000, 26000])
add("cad_bracket", "cad", "cadquery", "Lightweighted gusseted L-bracket",
"""Model a lightweight L-bracket in CadQuery: horizontal leg 60 x 40 mm, vertical leg 60 x 40 mm (so the bounding box is 60 x 40 x 40 mm: x 60, y 40, z 40), both legs 4 mm thick, joined along the 60 mm edge. Add two triangular gussets (4 mm thick, 30 mm legs) near the ends of the joint. Put two 5.5 mm through holes in each leg (4 holes total), and cut at least 6 hexagonal lightening pockets that go fully through the vertical leg, keeping >= 3 mm of material around every hole and pocket.
Output: `bracket.stl` (single closed solid, mm).""",
"cad", "cad", stl="bracket.stl", bodies=1, bbox=[60, 40, 40], bbox_tol=0.5, min_genus=10)
add("cad_flexure", "cad", "cadquery", "Compliant parallel-flexure XY stage",
"""Design a monolithic compliant (flexure) parallelogram stage in CadQuery, printable flat: outer frame 50 x 50 mm, 6 mm thick (z 0..6). A central 16 x 16 mm moving platform is suspended from the frame by four thin straight leaf flexures (0.8 mm thick, 6 mm tall) such that it can translate. Put a 3 mm hole in each frame corner and one in the platform centre. One body.
Output: `flexure.stl` (single closed solid, mm).""",
"cad", "cad", stl="flexure.stl", bodies=1, bbox=[50, 50, 6], bbox_tol=0.4, min_genus=5, vol_range=[4000, 13000])
add("cad_jar", "cad", "cadquery", "Threaded jar + screw cap (true helical thread)",
"""Model a 3D-printable screw-top jar and its cap in CadQuery with a real helical thread (not rings). Jar: outer body 50 mm diameter, 60 mm tall, 2.5 mm wall, closed bottom, with a neck at the top carrying a 3 mm-pitch external helical thread of major diameter 44 mm over the top 10 mm. Cap: 56 mm outer diameter, 14 mm tall, closed top, with the matching internal helical thread (0.4 mm radial clearance). Put the cap in its screwed-on position on the jar, without touching it.
Outputs: `jar.stl` and `cap.stl` (each a single closed solid, mm).""",
"cad", "cad", stl="jar.stl", stl2="cap.stl", bodies=1, helix_check=True, no_intersections=True)
add("cad_heatsink", "cad", "cadquery", "Pin-fin heatsink (exact volume check)",
"""Model a pin-fin heatsink in CadQuery: square base 40 x 40 x 3 mm (z 0..3), with an 8 x 8 grid of cylindrical pin fins, 2.5 mm diameter and 15 mm tall above the base (z 3..18), on a 5 mm pitch centred on the base. No fillets or chamfers.
Output: `heatsink.stl` (single closed solid, mm).""",
"cad", "cad", stl="heatsink.stl", bodies=1, bbox=[40, 40, 18], bbox_tol=0.2, volume=40*40*3 + 64*3.141592653589793*1.25**2*15, volume_tol=0.02, min_area=11000)

# ---------------- Physics A: scipy/numpy ODE ----------------
add("phys_a_double_pendulum", "physics", "A_ode", "Chaotic double pendulum (energy-exact)",
"""Simulate a frictionless double pendulum with scipy: point masses m1 = m2 = 1 kg on massless rods l1 = l2 = 1 m, g = 9.81 m/s^2. Angles are measured from the downward vertical, counter-clockwise positive. Initial state: theta1 = 2.0 rad, theta2 = -0.5 rad, both angular velocities 0. Integrate t in [0, 20] s accurately enough that total energy is conserved to better than 1e-6 relative to m*g*l, and sample 2001 evenly spaced times.
Output: `pendulum.npz` with float arrays t (2001,), theta1, theta2, omega1, omega2 (each (2001,), rad and rad/s).""",
"double_pendulum", "pendulum")
add("phys_a_figure8", "physics", "A_ode", "Three-body figure-eight choreography",
"""Integrate the planar equal-mass three-body figure-eight orbit (G = 1, all masses 1) for exactly one period T = 6.32591398 with scipy. Initial conditions: r1 = (-0.97000436, 0.24308753), r2 = -r1, r3 = (0, 0); v3 = (-0.93240737, -0.86473146), v1 = v2 = -v3/2. Use tolerances tight enough that the bodies return to their starting positions to within 1e-4 and energy is conserved to 1e-8 relative.
Output: `threebody.npz` with t (N,) evenly spaced from 0 to T inclusive (N >= 1000), pos (N, 3, 2), vel (N, 3, 2).""",
"figure8", "threebody", T=6.32591398)
add("phys_a_hohmann", "physics", "A_ode", "Hohmann transfer LEO to GEO",
"""Simulate a Hohmann transfer around Earth (two-body point mass, mu = 3.986004418e14 m^3/s^2) by numerically integrating the orbit with scipy. Start at r = (7000 km, 0) on a circular counter-clockwise orbit. At t = 0 apply the prograde burn dv1 for the transfer ellipse to radius 42164 km, coast to apoapsis, apply the circularising burn dv2 there, then keep integrating one full period of the final circular orbit. Compute dv1, dv2 and the transfer time from your own analysis.
Outputs: `hohmann.npz` with t (N,), r (N, 2) in m, v (N, 2) in m/s, sampled at least every 60 s across the whole run; and `hohmann.json` with keys dv1_mps, dv2_mps, transfer_time_s.""",
"hohmann", "orbit", mu=3.986004418e14, r1=7000e3, r2=42164e3)
# ---------------- Physics B: PDE / field ----------------
add("phys_b_heat2d", "physics", "B_pde", "2D heat equation vs exact solution",
"""Solve the 2D heat equation u_t = alpha (u_xx + u_yy) with alpha = 0.01 on the unit square with u = 0 on all edges and u(x, y, 0) = sin(pi x) sin(pi y), using a finite-difference method in numpy/scipy on a 101 x 101 grid including the boundary nodes (spacing 0.01). Integrate to t = 5 and store 51 snapshots at t = 0, 0.1, ..., 5.0. Accuracy target: max error against the exact solution below 1e-3 at every snapshot.
Output: `heat.npz` with x (101,), y (101,), t (51,), u (51, 101, 101) where u[k, j, i] is the value at (x[i], y[j]).""",
"heat2d", "field", alpha=0.01)
add("phys_b_double_slit", "physics", "B_pde", "2D wave double-slit interference",
"""Simulate 2D scalar wave double-slit interference with a finite-difference time-domain scheme in numpy: u_tt = c^2 (u_xx + u_yy), c = 1, domain x in [0, 2], y in [-1, 1], grid spacing 0.005 (401 x 401 nodes). Drive a plane wave from a source line at x = 0.05 with u = sin(2 pi f t), f = 10 (wavelength 0.1). A rigid barrier (u = 0) of thickness 0.02 sits at x = 0.5 with two slits of width 0.04 centred at y = +0.15 and y = -0.15. Use absorbing boundaries (e.g. a damping sponge) on the outer edges so reflections do not swamp the pattern. Run to t = 3.0 respecting the CFL limit.
Output: `wave.npz` with x (401,), y (401,), t_frames (F,), frames (F, 401, 401) float32 snapshots (F between 40 and 80, evenly spaced over [0, 3]; frames[k, j, i] is u at (x[i], y[j])), and intensity (401,) = time average of u^2 along the screen line x = 1.8 over t in [2.4, 3.0], indexed by y.""",
"double_slit", "field_wave", L=1.3, lam=0.1, d=0.3, limit=240)
add("phys_b_tunneling", "physics", "B_pde", "Quantum tunnelling (split-step Fourier)",
"""Solve the 1D time-dependent Schrodinger equation (hbar = m = 1) with the split-step Fourier method in numpy on x in [-100, 100) with N = 4096 periodic points. Initial Gaussian wavepacket psi0 proportional to exp(-(x + 30)^2 / (4 sigma^2) + i k0 x), sigma = 5, k0 = 1.0, normalised to 1. Potential barrier V = 0.6 for |x| < 1, else 0. Time step 0.01, total time 60, store 121 snapshots at t = 0, 0.5, ..., 60. Report the transmission probability T (integral of |psi|^2 over x > 1 at t = 60) and reflection R (x < -1).
Outputs: `tunnel.npz` with x (4096,), V (4096,), t (121,), psi (121, 4096) complex; and `tunnel.json` with keys T and R.""",
"tunneling", "wave1d")
# ---------------- Physics C: rigid / multibody / contact ----------------
add("phys_c_galton", "physics", "C_rigid", "Galton board (pymunk rigid-body contact)",
"""Build a Galton board with pymunk. Units cm and s, gravity (0, -981). Static walls at x = 0 and x = 60, floor at y = 0. Pegs (static circles, radius 1.0) on a full-width staggered lattice: 12 rows, row i = 0..11 at y = 100 - 4 i, with pegs at x = 2 + 4 j + 2 (i mod 2) for j = 0..14 on even rows and j = 0..13 on odd rows (174 pegs). Bin dividers: static vertical segments at x = 6, 10, ..., 54 from y = 0 to y = 30. Drop N = 150 balls (radius 0.6, mass 1, elasticity 0.4, friction 0.5) one every 0.05 s from (30 + jitter, 104), jitter uniform in [-0.2, 0.2] from numpy default_rng(42). Elasticity 0.4 and friction 0.5 for pegs, walls and dividers too. Simulate 25 s with a fixed step of 1/1200 s (fast balls must not tunnel through the thin floor, walls or dividers); record all ball positions every 1/30 s (balls not yet dropped stay at (30, 104)).
Output: `galton.npz` with pegs (174, 2), peg_radius, ball_radius, frames (F, 150, 2) with F >= 750, bin_edges (15,) = [0, 6, 10, ..., 54, 60], final_counts (14,).""",
"galton", "particles", N=150)
add("phys_c_cradle", "physics", "C_rigid", "Newton's cradle (elastic contact)",
"""Simulate a 5-ball Newton's cradle in the plane with your own solver (numpy/scipy, event-driven impulses or stiff contact with a symplectic/Verlet integrator). Each ball: radius 0.02 m, mass 0.1 kg, hanging on a massless rod of length 0.3 m from pivots at x = 0, 0.04, 0.08, 0.12, 0.16 m (balls just touching at rest), g = 9.81. Perfectly elastic ball-ball collisions, no losses. Initial state: the leftmost ball is pulled out to the left by 30 degrees and released from rest, the others hang at rest. Simulate 3 s.
Output: `cradle.npz` with t (N,) evenly spaced with spacing <= 1 ms, theta (N, 5) rod angles from the downward vertical in rad (counter-clockwise positive, so the pulled-out ball starts at -30 deg = -0.5236 rad), pivots (5,), L, r.""",
"cradle", "cradle")
add("phys_c_gas", "physics", "C_rigid", "Hard-disk gas relaxing to Maxwell-Boltzmann",
"""Simulate a 2D hard-disk gas with your own collision solver in numpy: 200 disks of radius 0.01 and mass 1 in the unit box [0, 1] x [0, 1], perfectly elastic disk-disk and disk-wall collisions. Initial positions: non-overlapping, placed using numpy default_rng(0); initial speeds all exactly 1 with uniformly random directions from the same generator. Simulate to t = 20 and store 201 snapshots at t = 0, 0.1, ..., 20. Kinetic energy must be conserved and disks must never overlap; the speed distribution should relax from a spike at 1 to the 2D Maxwell-Boltzmann (Rayleigh) distribution.
Output: `gas.npz` with t (201,), pos (201, 200, 2), vel (201, 200, 2).""",
"gas", "gas", limit=240)
# ---------------- Physics D: FEM / EM ----------------
add("phys_d_truss", "physics", "D_fem", "Warren truss bridge FEM",
"""Solve a 2D pin-jointed Warren truss bridge with the direct stiffness method in numpy/scipy. Bottom chord nodes at (0,0), (2,0), ..., (12,0) m; top chord nodes at (1,2), (3,2), ..., (11,2) m. Members: the 6 bottom-chord segments, the 5 top-chord segments, and the 12 diagonals joining each top node (2k+1, 2) to the bottom nodes (2k, 0) and (2k+2, 0) - 23 members total. All members steel E = 200 GPa, A = 0.002 m^2. Pin support at (0,0) (both directions fixed), roller at (12,0) (vertical fixed). Loads: 20 kN downward at each interior bottom node (x = 2, 4, 6, 8, 10).
Output: `truss.npz` with nodes (13, 2), elements (23, 2) integer node indices, displacements (13, 2) in m, axial_force (23,) in N (tension positive), reactions (13, 2) in N.""",
"truss", "truss", E=200e9, A=0.002, P=20e3)
add("phys_d_beam", "physics", "D_fem", "Cantilever FEM: deflection + vibration modes",
"""Write an Euler-Bernoulli beam finite-element solver (cubic Hermite elements, consistent mass matrix) in numpy/scipy for a steel cantilever: length L = 2 m, rectangular section b = 0.05 m by h = 0.1 m (bending about the strong axis, I = b h^3 / 12), E = 210 GPa, density 7850 kg/m^3, fixed at x = 0, 40 equal elements. (1) Static: 1 kN downward tip load; transverse deflection w at the 41 nodes (downward negative). (2) Modal: the first 4 natural frequencies in Hz and their transverse mode shapes at the nodes (each normalised to max |w| = 1).
Output: `beam.npz` with x (41,), w_static (41,), freqs_hz (4,), modes (4, 41).""",
"beam", "beam", L=2.0, b=0.05, h=0.1, E=210e9, rho=7850.0, P=1000.0)
add("phys_d_solenoid", "physics", "D_em", "Finite solenoid magnetic field (Biot-Savart)",
"""Compute the magnetic field of a finite solenoid by numerically integrating the Biot-Savart law over a discretised helical wire in numpy (vectorise it). Solenoid: radius 0.05 m, length 0.2 m centred on the origin along z, 200 turns, current 2 A. Compute B in the x-z plane (y = 0) on a grid x in [-0.15, 0.15] (61 points) by z in [-0.2, 0.2] (81 points), and Bz on the axis at 201 points z in [-0.2, 0.2]. Skip/regularise points that fall within 2 mm of the wire.
Output: `solenoid.npz` with x (61,), z (81,), Bx (81, 61), Bz (81, 61) in tesla (Bx[j, i] at (x[i], z[j])), z_axis (201,), Bz_axis (201,).""",
"solenoid", "solenoid", R=0.05, Ls=0.2, N=200, I=2.0, limit=240)

# ---------------- Circuits: ngspice ----------------
add("ckt_sallen_key", "circuit", "ngspice_ac", "Sallen-Key Butterworth LPF + schemdraw schematic",
"""Design a unity-gain 2nd-order Sallen-Key Butterworth low-pass filter with a -3 dB cutoff of 1.00 kHz using this op-amp macro model (copy it verbatim into the netlist):
""" + OPAMP + """
Input source `VIN in 0 DC 0 AC 1`, output node `out`, op-amp supply is implicit in the macro. Specs checked: passband gain 0 dB +-0.5 dB at 10 Hz, -3 dB frequency 1 kHz +-5 %, no peaking above +0.5 dB, at least 38 dB attenuation at 10 kHz.
Outputs: `circuit.cir`, plus `schematic.png`: a clean schematic of the same circuit drawn with schemdraw (labelled component values).""" + NET,
"spice_ac_lpf", "bode", analysis="ac dec 100 1 1meg", fc=1000.0)
add("ckt_twin_t_notch", "circuit", "ngspice_ac", "60 Hz twin-T notch filter",
"""Design a 60 Hz mains-hum notch filter (twin-T, you may buffer it with the op-amp macro below) for ngspice:
""" + OPAMP + """
Input source `VIN in 0 DC 0 AC 1`, output node `out`. Specs checked: attenuation >= 30 dB at exactly 60 Hz, loss <= 3 dB at 10 Hz and at 1 kHz.
Output: `circuit.cir`.""" + NET,
"spice_ac_notch", "bode", analysis="ac dec 400 1 100k")
add("ckt_ce_amp", "circuit", "ngspice_ac", "BJT common-emitter amplifier (gain 20)",
"""Design a single-stage common-emitter 2N3904 amplifier from a 12 V supply with a voltage gain magnitude of 20 (+-3) at 1 kHz into a 10 kOhm load, stable bias with an emitter resistor (partially bypassed if needed). Use this model verbatim:
""" + Q3904 + """
Supply source `VCC vcc 0 DC 12`, input source `VIN in 0 DC 0 AC 1` coupled through a capacitor, transistor named Q1 with its collector at node `col`, load `RL out 0 10k` AC-coupled from the collector. Also checked: DC collector voltage between 4 and 8 V.
Output: `circuit.cir`.""" + NET,
"spice_ce", "bode", analysis="ac dec 100 10 10meg")
add("ckt_wien", "circuit", "ngspice_tran", "Self-starting Wien-bridge oscillator 1 kHz",
"""Design a Wien-bridge sine oscillator at 1.00 kHz with amplitude stabilisation (diode or other limiting) using this op-amp macro model:
""" + OPAMP + """
Output node `out`. The circuit must start oscillating by itself in a noise-free simulator from t = 0 (the checker runs `tran 5u 60m uic`; use initial conditions or a start-up kick inside the netlist). Specs checked over t = 40..60 ms: frequency 1 kHz +-10 %, peak-to-peak between 2 V and 22 V, amplitude steady (40-50 ms vs 50-60 ms p-p ratio within 0.85-1.15).
Output: `circuit.cir`.""" + NET,
"spice_wien", "scope", analysis="tran 5u 60m uic")
add("ckt_buck", "circuit", "ngspice_tran", "12 V to 5 V buck converter (switching sim)",
"""Design an open-loop synchronous-free (diode) buck converter in ngspice: input `VIN vin 0 DC 12`, output node `out`, load `RLOAD out 0 5` (5 V at 1 A), 200 kHz switching. Use a voltage-controlled switch with `.model SW1 SW(Ron=0.05 Roff=1Meg Vt=2.5 Vh=0.1)` driven by a PULSE source, freewheel diode `.model DSCH D(Is=1e-5 Rs=0.02 N=1.1)`, and choose L, C and duty cycle (account for losses) so that the checker's `tran 50n 3m uic` gives: average V(out) over 2.5-3.0 ms of 5.00 V +-5 %, peak-to-peak ripple <= 50 mV in that window, and no more than 8 V overshoot at start-up.
Output: `circuit.cir`.""" + NET,
"spice_buck", "scope", analysis="tran 50n 3m uic")
# ---------------- PCB ----------------
add("pcb_ldo", "pcb", "pcb_layout", "3.3 V LDO breakout PCB layout",
"""Lay out a small 3.3 V regulator breakout PCB, 30 x 20 mm. Parts: J1 2-pin 2.54 mm header input (pads 1 = VIN, 2 = GND, 1.7 x 1.7 mm pads), U1 AMS1117-3.3 in SOT-223 (pads 1 = GND, 2 = 3V3, 3 = VIN, plus the large tab = 3V3), C1 10 uF 0805 between VIN and GND, C2 22 uF 0805 between 3V3 and GND, J2 3-pin 2.54 mm header output (1 = 3V3, 2 = GND, 3 = VIN). Nets are exactly VIN, 3V3, GND; power tracks >= 0.5 mm wide. Add silkscreen labels for each ref and the board name.""" + PCB.replace("{clr}", "0.25"),
"pcb", "pcb", clr=0.25, size=[30, 20], refs={"J1": 2, "U1": 4, "C1": 2, "C2": 2, "J2": 3}, nets=["VIN", "3V3", "GND"], min_width=0.5, pin_nets={"J1": {"1": "VIN", "2": "GND"}, "U1": {"1": "GND", "2": "3V3", "3": "VIN", "*": "3V3"}, "C1": {"*": ["VIN", "GND"]}, "C2": {"*": ["3V3", "GND"]}, "J2": {"1": "3V3", "2": "GND", "3": "VIN"}})
add("pcb_led4", "pcb", "pcb_layout", "4-channel LED indicator PCB",
"""Lay out a 40 x 25 mm indicator PCB: J1 2-pin 2.54 mm header (1 = VCC, 2 = GND), four LEDs D1-D4 (0805, pad 1 = anode, pad 2 = cathode) each driven from VCC through its own series resistor R1-R4 (0805, 330 ohm): VCC -> Rn -> LEDn anode, LEDn cathode -> GND. Name the intermediate nets N1..N4. Tracks >= 0.3 mm. Silkscreen refs.""" + PCB.replace("{clr}", "0.2"),
"pcb", "pcb", clr=0.2, size=[40, 25], refs={"J1": 2, "R1": 2, "R2": 2, "R3": 2, "R4": 2, "D1": 2, "D2": 2, "D3": 2, "D4": 2}, nets=["VCC", "GND", "N1", "N2", "N3", "N4"], min_width=0.3, pin_nets=dict({"J1": {"1": "VCC", "2": "GND"}}, **{f"R{k}": {"*": ["VCC", f"N{k}"]} for k in range(1, 5)}, **{f"D{k}": {"1": f"N{k}", "2": "GND"} for k in range(1, 5)}))
add("pcb_rc_filter", "pcb", "pcb_layout+ngspice", "RC filter PCB + matching SPICE netlist",
"""Make a 1.0 kHz first-order RC low-pass filter board, 25 x 15 mm, and its matching SPICE netlist. Parts: J1 2-pin header (1 = IN, 2 = GND), R1 0805, C1 0805 (choose values for fc = 1/(2 pi R C) = 1 kHz +-5 %), J2 2-pin header (1 = OUT, 2 = GND). Nets IN, OUT, GND. Tracks >= 0.3 mm.""" + PCB.replace("{clr}", "0.2") + """
- Write `circuit.cir`: an ngspice netlist of the same filter using the same refs and values (R1, C1), node names in, out and 0 for GND, input source `VIN in 0 DC 0 AC 1`, NO .control block and NO analysis statements.""",
"pcb_rc", "pcb", clr=0.2, size=[25, 15], refs={"J1": 2, "R1": 2, "C1": 2, "J2": 2}, nets=["IN", "OUT", "GND"], min_width=0.3, analysis="ac dec 100 10 1meg", fc=1000.0, pin_nets={"J1": {"1": "IN", "2": "GND"}, "J2": {"1": "OUT", "2": "GND"}, "R1": {"*": ["IN", "OUT"]}, "C1": {"*": ["OUT", "GND"]}})

# ---------------- Bonus ----------------
add("mol_constrained", "bonus", "rdkit", "Constrained drug-like molecule design",
"""Design one small drug-like molecule that satisfies ALL of these, checked with RDKit: contains a pyridine ring; exactly one carboxylic acid group; exactly one amide bond; molecular weight 300-400 Da (Descriptors.MolWt); Crippen cLogP between 1.0 and 3.0; at most 2 H-bond donors and at most 6 H-bond acceptors (Lipinski NumHDonors / NumHAcceptors); at least 2 rings; no stereocentres. Answer with a JSON object with keys "smiles" and "name" and nothing else.""",
"rdkit", "mol", kind="json")
add("json_cnc_tool", "bonus", "tool_json", "Tool call: CNC job (units + date reasoning)",
"""You can call this tool:
{"name": "schedule_cnc_job", "parameters": {"type": "object", "required": ["material", "quantity", "tolerance_mm", "finish", "due_date", "priority"], "properties": {"material": {"type": "string", "enum": ["6061-T6", "7075-T6", "304SS", "Delrin"]}, "quantity": {"type": "integer"}, "tolerance_mm": {"type": "number"}, "finish": {"type": "string", "enum": ["as_machined", "bead_blast", "anodized_clear", "anodized_black"]}, "due_date": {"type": "string", "description": "YYYY-MM-DD"}, "priority": {"type": "string", "enum": ["standard", "rush"], "description": "rush if due in fewer than 10 calendar days from today"}}}}
Today is Friday 2026-12-11. Request: "Please get two dozen plus one brackets cut from 6061 T6, black anodize them, hold plus/minus 0.0004 inch, and I need them by next Friday."
Reply with only the tool call as a JSON object {"name": ..., "arguments": {...}}.""",
"json_cnc", "json", kind="json")
add("json_beam_tool", "bonus", "tool_json", "Tool call: SI unit conversion for beam check",
"""Tool available:
{"name": "beam_check", "parameters": {"type": "object", "required": ["length_m", "load_N", "E_Pa", "I_m4", "support"], "properties": {"length_m": {"type": "number"}, "load_N": {"type": "number"}, "E_Pa": {"type": "number"}, "I_m4": {"type": "number"}, "support": {"type": "string", "enum": ["cantilever", "simply_supported", "fixed_fixed"]}}}}
User: "Check my steel cantilever: it's 6 ft long, 500 lbf at the tip, E is 29,000 ksi and I is 12.4 in^4."
Reply with only the tool call as a JSON object {"name": ..., "arguments": {...}} with all values converted to SI.""",
"json_beam", "json", kind="json")

with open("prompts.jsonl", "w") as f:
    for p in P: f.write(json.dumps(p) + "\n")
from collections import Counter
print(len(P), Counter(p["category"] for p in P), Counter(p["method"] for p in P if p["category"] == "physics"))
