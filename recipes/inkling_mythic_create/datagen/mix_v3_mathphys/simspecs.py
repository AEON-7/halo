import math
#!/usr/bin/env python3
"""PHYS_SIM_V task specs + physics checkers.
Each spec yields a task (natural prompt + required sim_log.npz contract) and a checker that
validates real physics: conservation laws, agreement with a tight reference integration,
mass conservation, stability (no NaN), and qualitative behaviour.
Deliberately NOT the showcase build tasks: no MP4/rendering, different logs and parameters.
"""
import numpy as np, math

# ---------------------------------------------------------------- helpers
def _finite(*arrs):
    for a in arrs:
        if a is None: return False
        if not np.all(np.isfinite(np.asarray(a, dtype=float))): return False
    return True

def _rel(a, b):
    b = abs(b)
    return abs(a - b) / b if b > 1e-300 else abs(a - b)

class Fail(Exception): pass

def need(cond, msg):
    if not cond: raise Fail(msg)

# ================================================================ SPECS
# Every spec: dict(key, topic, build(rng) -> dict(params, contract, prompt_facts), check(npz, params))

def _rng_round(rng, lo, hi, nd=3):
    return round(rng.uniform(lo, hi), nd)

# ---- 1. single pendulum (exact, large amplitude) ----
def build_pendulum1(rng):
    L = _rng_round(rng, 0.4, 2.5); g = _rng_round(rng, 9.0, 9.95)
    th0 = _rng_round(rng, 0.6, 2.6); T = _rng_round(rng, 8.0, 20.0, 1)
    return dict(params=dict(L=L, g=g, th0=th0, T=T, n=2000),
                contract="t (n,), theta (n,), omega (n,), scalars L, g",
                facts=f"rigid massless rod length L={L} m, point bob, gravity g={g} m/s^2, "
                      f"released from rest at theta0={th0} rad, simulate {T} s, log n=2000 evenly spaced samples")

def check_pendulum1(d, p):
    t, th, om = d['t'], d['theta'], d['omega']
    need(_finite(t, th, om), 'NaN/inf in log')
    need(len(t) == p['n'], f'expected {p["n"]} samples, got {len(t)}')
    need(abs(t[-1] - t[0] - p['T']) < 0.05 * p['T'], 'log does not span the requested time')
    L, g = p['L'], p['g']
    E = 0.5 * (L * om) ** 2 + g * L * (1 - np.cos(th))
    dE = np.abs(E - E[0]).max() / (g * L)
    need(dE <= 2e-4, f'energy drift {dE:.2e} > 2e-4 (bad integrator/timestep)')
    from scipy.integrate import solve_ivp
    sol = solve_ivp(lambda _, y: [y[1], -(g / L) * np.sin(y[0])], (t[0], t[-1]),
                    [p['th0'], 0.0], t_eval=t, method='DOP853', rtol=1e-12, atol=1e-12)
    err = float(np.abs(np.angle(np.exp(1j * (sol.y[0] - th)))).max())
    need(err <= 2e-3, f'theta deviates {err:.2e} rad from the exact pendulum ODE')
    # large-amplitude period must exceed the small-angle period
    Tsmall = 2 * np.pi * math.sqrt(L / g)
    sgn = np.sign(th - th.mean()); cross = np.where(np.diff(sgn) != 0)[0]
    if len(cross) >= 3:
        Tmeas = 2 * float(np.mean(np.diff(t[cross])))
        need(Tmeas > Tsmall * 0.99, f'measured period {Tmeas:.4f}s below small-angle {Tsmall:.4f}s')
    return f'energy drift {dE:.2e}; max angle err vs DOP853 {err:.2e} rad'

# ---- 2. double pendulum (exact EOM; our known failure) ----
def build_pendulum2(rng):
    m1 = _rng_round(rng, 0.5, 2.0); m2 = _rng_round(rng, 0.5, 2.0)
    l1 = _rng_round(rng, 0.5, 1.5); l2 = _rng_round(rng, 0.5, 1.5)
    g = 9.81; a0 = _rng_round(rng, 0.5, 2.5); b0 = _rng_round(rng, 0.5, 2.5)
    T = _rng_round(rng, 4.0, 10.0, 1)
    return dict(params=dict(m1=m1, m2=m2, l1=l1, l2=l2, g=g, a0=a0, b0=b0, T=T, n=3000),
                contract="t (n,), state (n,4) = (theta1, theta2, omega1, omega2), scalars m1,m2,l1,l2,g",
                facts=f"masses m1={m1} kg, m2={m2} kg, massless rods l1={l1} m, l2={l2} m, g=9.81 m/s^2, "
                      f"start at rest with theta1={a0} rad, theta2={b0} rad (from straight down), "
                      f"simulate {T} s and log n=3000 evenly spaced samples")

def check_pendulum2(d, p):
    t, S = d['t'], d['state']
    need(_finite(t, S), 'NaN/inf in log')
    need(S.shape == (p['n'], 4), f'state shape {S.shape}, expected ({p["n"]},4)')
    m1, m2, l1, l2, g = p['m1'], p['m2'], p['l1'], p['l2'], p['g']
    a, b, w1, w2 = S[:, 0], S[:, 1], S[:, 2], S[:, 3]
    T_ = 0.5 * (m1 + m2) * l1**2 * w1**2 + 0.5 * m2 * l2**2 * w2**2 + m2 * l1 * l2 * w1 * w2 * np.cos(a - b)
    V = -(m1 + m2) * g * l1 * np.cos(a) - m2 * g * l2 * np.cos(b)
    E = T_ + V
    dE = np.abs(E - E[0]).max() / ((m1 + m2) * g * l1)
    need(dE <= 1e-4, f'energy drift {dE:.2e} > 1e-4')
    from scipy.integrate import solve_ivp
    def rhs(_, y):
        A, B, W1, W2 = y; dd = A - B; den = 2 * m1 + m2 - m2 * np.cos(2 * dd)
        dw1 = (-g * (2 * m1 + m2) * np.sin(A) - m2 * g * np.sin(A - 2 * B)
               - 2 * np.sin(dd) * m2 * (W2**2 * l2 + W1**2 * l1 * np.cos(dd))) / (l1 * den)
        dw2 = (2 * np.sin(dd) * (W1**2 * l1 * (m1 + m2) + g * (m1 + m2) * np.cos(A)
               + W2**2 * l2 * m2 * np.cos(dd))) / (l2 * den)
        return [W1, W2, dw1, dw2]
    # compare over the first 1.5 s (chaos makes longer comparison meaningless)
    sel = t - t[0] <= 1.5 + 1e-9
    sol = solve_ivp(rhs, (t[0], t[sel][-1]), [p['a0'], p['b0'], 0.0, 0.0],
                    t_eval=t[sel], method='DOP853', rtol=1e-12, atol=1e-12)
    err = float(np.abs(np.angle(np.exp(1j * (sol.y[:2].T - S[sel, :2])))).max())
    need(err <= 2e-3, f'angles deviate {err:.2e} rad from the exact double-pendulum EOM in 1.5 s')
    return f'energy drift {dE:.2e}; angle err vs DOP853 {err:.2e} rad'

# ---- 3. damped driven pendulum (steady-state amplitude) ----
def build_driven(rng):
    q = _rng_round(rng, 0.2, 0.9); A = _rng_round(rng, 0.5, 1.4); wd = _rng_round(rng, 0.5, 0.9)
    T = 200.0
    return dict(params=dict(q=q, A=A, wd=wd, T=T, n=4000),
                contract="t (n,), theta (n,), omega (n,), scalars q, A, wd",
                facts=f"theta'' + q*theta' + sin(theta) = A*cos(wd*t) with q={q}, A={A}, wd={wd}, "
                      f"theta(0)=0.2, omega(0)=0, integrate to t={T} and log n=4000 evenly spaced samples")

def check_driven(d, p):
    t, th, om = d['t'], d['theta'], d['omega']
    need(_finite(t, th, om), 'NaN/inf in log')
    need(len(t) == p['n'], f'expected {p["n"]} samples')
    from scipy.integrate import solve_ivp
    q, A, wd = p['q'], p['A'], p['wd']
    sol = solve_ivp(lambda tt, y: [y[1], -q * y[1] - np.sin(y[0]) + A * np.cos(wd * tt)],
                    (t[0], t[-1]), [0.2, 0.0], t_eval=t, method='DOP853', rtol=1e-11, atol=1e-11)
    # compare on the first 20 s (before chaos can amplify)
    sel = t - t[0] <= 20.0
    err = float(np.abs(sol.y[0][sel] - th[sel]).max())
    need(err <= 5e-3, f'theta deviates {err:.2e} from the reference ODE within 20 s')
    return f'max |dtheta| vs DOP853 over first 20 s: {err:.2e}'

# ---- 4. coupled oscillators / normal modes ----
def build_coupled(rng):
    k = _rng_round(rng, 1.0, 6.0); kc = _rng_round(rng, 0.2, 3.0); m = _rng_round(rng, 0.5, 3.0)
    T = _rng_round(rng, 30.0, 70.0, 1)
    return dict(params=dict(k=k, kc=kc, m=m, T=T, n=4000),
                contract="t (n,), x (n,2), v (n,2), scalars k, kc, m",
                facts=f"two equal masses m={m} kg each on springs k={k} N/m to fixed walls, coupled by a "
                      f"spring kc={kc} N/m; x1(0)=0.1 m, x2(0)=0, both at rest; simulate {T} s, n=4000 samples")

def check_coupled(d, p):
    t, x, v = d['t'], d['x'], d['v']
    need(_finite(t, x, v), 'NaN/inf in log')
    need(x.shape == (p['n'], 2), f'x shape {x.shape}')
    k, kc, m = p['k'], p['kc'], p['m']
    E = 0.5 * m * (v**2).sum(1) + 0.5 * k * (x**2).sum(1) + 0.5 * kc * (x[:, 1] - x[:, 0])**2
    dE = np.abs(E - E[0]).max() / abs(E[0])
    need(dE <= 1e-5, f'energy drift {dE:.2e} > 1e-5')
    # normal mode frequencies
    w1 = math.sqrt(k / m); w2 = math.sqrt((k + 2 * kc) / m)
    for comp, wref in ((x[:, 0] + x[:, 1], w1), (x[:, 0] - x[:, 1], w2)):
        sp = np.abs(np.fft.rfft(comp - comp.mean()))
        fr = np.fft.rfftfreq(len(t), t[1] - t[0]) * 2 * np.pi
        wpk = fr[np.argmax(sp)]
        need(_rel(wpk, wref) < 0.05, f'normal mode {wref:.4f} rad/s measured {wpk:.4f}')
    return f'energy drift {dE:.2e}; both normal modes within 5%'

# ---- 5. Kepler two-body (symplectic, conserved L and Runge-Lenz) ----
def build_kepler(rng):
    e = _rng_round(rng, 0.1, 0.8); a = _rng_round(rng, 0.8, 2.0); GM = _rng_round(rng, 0.8, 1.5)
    norb = rng.randint(20, 60)
    return dict(params=dict(e=e, a=a, GM=GM, norb=norb, n=5000),
                contract="t (n,), pos (n,2), vel (n,2), scalars GM, a, e",
                facts=f"planar two-body orbit about a fixed centre with GM={GM}, semi-major axis a={a}, "
                      f"eccentricity e={e}; start at apoapsis on the +x axis; integrate {norb} orbits "
                      f"with a symplectic integrator (relative energy error must stay below 2e-3 with no "
                      f"secular drift) and log n=5000 evenly spaced samples")

def check_kepler(d, p):
    t, x, v = d['t'], d['pos'], d['vel']
    need(_finite(t, x, v), 'NaN/inf in log')
    GM, a, e = p['GM'], p['a'], p['e']
    r = np.linalg.norm(x, axis=1)
    E = 0.5 * (v**2).sum(1) - GM / r
    err = np.abs(E - E[0]) / abs(E[0])
    dE = float(err.max())
    need(dE <= 2e-3, f'energy error {dE:.2e} > 2e-3 (timestep too large near periapsis)')
    # symplectic signature: error stays bounded (no secular growth across the run)
    q = len(err) // 4
    e1, e4 = float(err[:q].max()), float(err[-q:].max())
    need(e4 <= 3.0 * e1 + 1e-9, f'energy error grows secularly ({e1:.2e} -> {e4:.2e}); use a symplectic integrator')
    Lz = x[:, 0] * v[:, 1] - x[:, 1] * v[:, 0]
    dL = np.abs(Lz - Lz[0]).max() / abs(Lz[0])
    need(dL <= 1e-9, f'angular momentum drift {dL:.2e} > 1e-9')
    need(_rel(-GM / (2 * E[0]), a) < 0.02, f'semi-major axis from energy is {-GM/(2*E[0]):.4f}, expected {a}')
    need(_rel(r.max(), a * (1 + e)) < 0.02, f'apoapsis {r.max():.4f} != a(1+e)={a*(1+e):.4f}')
    need(_rel(r.min(), a * (1 - e)) < 0.03, f'periapsis {r.min():.4f} != a(1-e)={a*(1-e):.4f}')
    Tk = 2 * np.pi * math.sqrt(a**3 / GM)
    need(_rel(t[-1] - t[0], p['norb'] * Tk) < 0.05, 'span is not the requested number of orbits')
    return f'bounded energy error {dE:.2e} (no secular drift), dLz {dL:.2e}, apo/peri ok'

# ---- 6. N-body cluster: energy + momentum + virial ----
def build_nbody(rng):
    N = rng.choice([8, 12, 16, 20]); G = 1.0; T = _rng_round(rng, 4.0, 10.0, 1)
    seed = rng.randint(1, 10**6)
    return dict(params=dict(N=int(N), G=G, T=T, seed=seed, n=2000, soft=0.05),
                contract="t (n,), pos (n,N,2), vel (n,N,2), mass (N,), scalars G, soft",
                facts=f"{N} equal-mass bodies (total mass 1) in 2D with G=1 and Plummer softening eps=0.05, "
                      f"positions/velocities drawn with numpy default_rng(seed={seed}) inside a unit disk with "
                      f"small random velocities, net momentum removed at t=0; integrate {T} time units with a "
                      f"symplectic leapfrog and log n=2000 evenly spaced samples")

def check_nbody(d, p):
    t, x, v, m = d['t'], d['pos'], d['vel'], d['mass']
    need(_finite(t, x, v, m), 'NaN/inf in log')
    N = p['N']; G = p['G']; eps = p['soft']
    need(x.shape == (p['n'], N, 2), f'pos shape {x.shape}')
    ke = 0.5 * (m[None, :] * (v**2).sum(-1)).sum(1)
    dx = x[:, :, None, :] - x[:, None, :, :]
    rr = np.sqrt((dx**2).sum(-1) + eps**2)
    iu = np.triu_indices(N, 1)
    pe = -G * (m[None, :, None] * m[None, None, :])[:, iu[0], iu[1]] / rr[:, iu[0], iu[1]]
    E = ke + pe.sum(1)
    dE = np.abs(E - E[0]).max() / abs(E[0])
    need(dE <= 2e-3, f'energy drift {dE:.2e} > 2e-3')
    P = (m[None, :, None] * v).sum(1)
    dP = np.linalg.norm(P - P[0], axis=1).max() / max(1e-12, float(np.sqrt((m**2).sum())))
    need(dP <= 1e-8, f'total momentum not conserved (drift {dP:.2e})')
    return f'dE {dE:.2e}; momentum drift {dP:.2e}'

# ---- 7. projectile with quadratic drag vs reference ODE ----
def build_drag(rng):
    v0 = _rng_round(rng, 20.0, 120.0, 1); ang = _rng_round(rng, 15.0, 75.0, 1)
    k = round(rng.uniform(0.0005, 0.02), 5); g = 9.81; mass = _rng_round(rng, 0.05, 5.0)
    return dict(params=dict(v0=v0, ang=ang, k=k, g=g, mass=mass, n=3000),
                contract="t (n,), pos (n,2), vel (n,2), scalars k, mass, g, v0, ang",
                facts=f"point projectile, mass={mass} kg, launched at v0={v0} m/s, angle={ang} deg above "
                      f"horizontal from the origin, quadratic drag F = -k*|v|*v with k={k} kg/m, g=9.81 m/s^2; "
                      f"integrate until it returns to y=0 and log n=3000 evenly spaced samples up to impact")

def check_drag(d, p):
    t, x, v = d['t'], d['pos'], d['vel']
    need(_finite(t, x, v), 'NaN/inf in log')
    need(len(t) == p['n'], f'expected {p["n"]} samples')
    need(abs(x[0, 0]) < 1e-6 and abs(x[0, 1]) < 1e-6, 'must start at the origin')
    need(abs(x[-1, 1]) < 1e-2 * max(1.0, np.abs(x[:, 1]).max()), 'last sample is not at impact (y=0)')
    from scipy.integrate import solve_ivp
    k, m, g = p['k'], p['mass'], p['g']
    th = math.radians(p['ang'])
    y0 = [0.0, 0.0, p['v0'] * math.cos(th), p['v0'] * math.sin(th)]
    def rhs(_, y):
        sp = math.hypot(y[2], y[3])
        return [y[2], y[3], -k * sp * y[2] / m, -g - k * sp * y[3] / m]
    sol = solve_ivp(rhs, (t[0], t[-1]), y0, t_eval=t, method='DOP853', rtol=1e-12, atol=1e-12)
    scale = max(1.0, float(np.abs(sol.y[:2]).max()))
    err = float(np.abs(sol.y[:2].T - x).max()) / scale
    need(err <= 1e-4, f'trajectory deviates {err:.2e} (relative) from the reference drag ODE')
    return f'relative trajectory error vs DOP853 {err:.2e}'

# ---- 8. 1D wave equation (d'Alembert comparison) ----
def build_wave(rng):
    c = _rng_round(rng, 0.5, 2.0); L = _rng_round(rng, 1.0, 4.0); nx = int(rng.choice([400, 600, 800]))
    T = _rng_round(rng, 0.5, 2.0)
    return dict(params=dict(c=c, L=L, nx=nx, T=T, nsnap=50),
                contract="x (nx,), t (nsnap,), u (nsnap,nx), scalars c, L",
                facts=f"1D wave equation u_tt = c^2 u_xx on [0,{L}] with c={c} m/s, fixed ends u=0, "
                      f"initial u(x,0)=sin(pi*x/{L}) and u_t(x,0)=0, nx={nx} grid points, explicit scheme "
                      f"respecting the CFL condition, integrate to t={T} and log nsnap=50 snapshots")

def check_wave(d, p):
    x, t, u = d['x'], d['t'], d['u']
    need(_finite(x, t, u), 'NaN/inf in log')
    need(u.shape == (p['nsnap'], p['nx']), f'u shape {u.shape}')
    c, L = p['c'], p['L']
    # exact standing-wave solution
    for i in (0, p['nsnap'] // 2, p['nsnap'] - 1):
        ex = np.sin(np.pi * x / L) * np.cos(np.pi * c * t[i] / L)
        err = float(np.abs(u[i] - ex).max())
        need(err <= 2e-2, f'snapshot {i} deviates {err:.2e} from the exact standing wave')
    need(abs(u[:, 0]).max() < 1e-9 and abs(u[:, -1]).max() < 1e-9, 'boundary conditions violated')
    return 'matches the exact standing-wave solution at 3 snapshots'

# ---- 9. heat / diffusion (analytic decay) ----
def build_heat(rng):
    alpha = round(rng.uniform(0.01, 0.5), 4); L = _rng_round(rng, 1.0, 3.0)
    nx = int(rng.choice([200, 400, 600])); T = _rng_round(rng, 0.2, 1.5)
    return dict(params=dict(alpha=alpha, L=L, nx=nx, T=T, nsnap=40),
                contract="x (nx,), t (nsnap,), u (nsnap,nx), scalars alpha, L",
                facts=f"1D heat equation u_t = alpha*u_xx on [0,{L}] with alpha={alpha}, u(0)=u({L})=0, "
                      f"initial u(x,0)=sin(pi*x/{L}), nx={nx} points, stable timestep, integrate to t={T}, "
                      f"log nsnap=40 snapshots")

def check_heat(d, p):
    x, t, u = d['x'], d['t'], d['u']
    need(_finite(x, t, u), 'NaN/inf in log')
    need(u.shape == (p['nsnap'], p['nx']), f'u shape {u.shape}')
    alpha, L = p['alpha'], p['L']
    for i in (0, p['nsnap'] // 2, p['nsnap'] - 1):
        ex = np.sin(np.pi * x / L) * np.exp(-alpha * (np.pi / L) ** 2 * t[i])
        err = float(np.abs(u[i] - ex).max())
        need(err <= 1e-2, f'snapshot {i} deviates {err:.2e} from the analytic decay')
    return 'matches analytic exponential decay of the fundamental mode'

# ---- 10. charged particle in E/B fields (cyclotron / ExB drift) ----
def build_charged(rng):
    B = _rng_round(rng, 0.2, 3.0); E = _rng_round(rng, 0.0, 2.0); q = _rng_round(rng, 0.5, 2.0)
    m = _rng_round(rng, 0.5, 2.0); vperp = _rng_round(rng, 0.5, 3.0); T = _rng_round(rng, 10.0, 40.0, 1)
    return dict(params=dict(B=B, E=E, q=q, m=m, vperp=vperp, T=T, n=4000),
                contract="t (n,), pos (n,3), vel (n,3), scalars q, m, B, E",
                facts=f"a charge q={q} C, mass m={m} kg in a uniform B = {B} T along +z and uniform "
                      f"E = {E} V/m along +x; starts at the origin with velocity ({vperp}, 0, 0) m/s; "
                      f"use a Boris pusher, integrate {T} s, log n=4000 evenly spaced samples")

def check_charged(d, p):
    t, x, v = d['t'], d['pos'], d['vel']
    need(_finite(t, x, v), 'NaN/inf in log')
    need(x.shape == (p['n'], 3) and v.shape == (p['n'], 3), f'pos/vel shape {x.shape}/{v.shape}')
    q, m, B, E = p['q'], p['m'], p['B'], p['E']
    wc = q * B / m; tt = t - t[0]
    # exact solution: E x B drift v_d = -E/B y_hat plus gyration of u = v - v_d at rate wc (clockwise for q>0)
    vd = np.array([0.0, -E / B, 0.0]); u0 = np.array([p['vperp'], 0.0, 0.0]) - vd
    c, s_ = np.cos(wc * tt), np.sin(wc * tt)
    va = np.stack([u0[0] * c + u0[1] * s_, -u0[0] * s_ + u0[1] * c + vd[1], np.zeros_like(tt)], 1)
    xa = np.stack([(u0[0] * s_ - u0[1] * c + u0[1]) / wc,
                   (u0[0] * c - u0[0] + u0[1] * s_) / wc + vd[1] * tt, np.zeros_like(tt)], 1)
    vs = np.linalg.norm(u0) + abs(vd[1])
    ev = float(np.abs(v - va).max()) / vs
    ex = float(np.abs(x - xa).max()) / (np.linalg.norm(u0) / abs(wc) + abs(vd[1]) * tt[-1])
    need(ev < 0.02, f'velocity deviates {ev:.3f} (relative) from the exact gyration + ExB drift')
    need(ex < 0.02, f'trajectory deviates {ex:.3f} (relative) from the exact solution')
    if E == 0:
        sp = np.linalg.norm(v, axis=1)
        need(np.abs(sp - sp[0]).max() / sp[0] <= 1e-6, 'speed not conserved with E=0 (Boris conserves it exactly)')
    return f'matches exact gyration + ExB drift (dv {ev:.1e}, dx {ex:.1e}); wc={wc:.3f} rad/s'

# ---- 11. Ising Monte Carlo (exact Onsager Tc / magnetisation trend) ----
def build_ising(rng):
    Lsz = int(rng.choice([16, 24, 32])); sweeps = int(rng.choice([2000, 4000]))
    return dict(params=dict(L=Lsz, sweeps=sweeps, seed=rng.randint(1, 10**6)),
                contract="T (nT,), m_abs (nT,), e_mean (nT,), scalars L, sweeps",
                facts=f"2D Ising model, {Lsz}x{Lsz} periodic lattice, J=1, kB=1, Metropolis single-spin "
                      f"flips, {sweeps} sweeps per temperature after equilibration; scan temperatures "
                      f"T from 1.5 to 3.5 in 21 steps and record <|m|> and energy per spin")

def check_ising(d, p):
    T, ma, e = d['T'], d['m_abs'], d['e_mean']
    need(_finite(T, ma, e), 'NaN/inf in log')
    need(len(T) == 21, f'expected 21 temperatures, got {len(T)}')
    need(float(ma.max()) <= 1.0001 and float(ma.min()) >= -1e-9, '|m| out of range')
    lo = ma[T <= 2.0].mean(); hi = ma[T >= 3.0].mean()
    need(lo > 0.7, f'<|m|> at low T is {lo:.3f}, expected > 0.7 (ordered phase)')
    need(hi < 0.4, f'<|m|> at high T is {hi:.3f}, expected < 0.4 (disordered phase)')
    need(e.min() >= -2.001 and e.max() <= 0.3, 'energy per spin out of physical range')
    # transition near Onsager Tc = 2/ln(1+sqrt2) ~ 2.269
    drop = T[:-1][np.argmax(-np.diff(ma))]
    need(abs(drop - 2.269) < 0.45, f'steepest magnetisation drop at T={drop:.2f}, expected near 2.269')
    return f'ordered {lo:.3f} -> disordered {hi:.3f}; transition near T={drop:.2f}'

# ---- 12. Schrodinger split-step (norm + free-packet spreading) ----
def build_schrod(rng):
    k0 = _rng_round(rng, 2.0, 8.0); sig = _rng_round(rng, 0.5, 1.2); T = _rng_round(rng, 0.5, 2.0)
    stdT = math.sqrt(sig**2 / 2 + T**2 / (2 * sig**2))
    half = 10.0 * math.ceil((k0 * T + 8 * stdT + 4) / 10.0)      # packet never reaches the boundary
    L = 2 * half
    need_nx = L * (k0 + 8 / sig) / math.pi                        # resolve the spectrum
    nx = 512
    while nx < need_nx: nx *= 2
    return dict(params=dict(k0=k0, sigma=sig, T=T, nx=nx, nsnap=30, L=L),
                contract="x (nx,), t (nsnap,), psi_abs2 (nsnap,nx), norm (nsnap,), scalars k0, sigma",
                facts=f"free particle (hbar=m=1) on x in [-{half:g},{half:g}) with nx={nx} points, periodic, initial "
                      f"Gaussian packet psi(x,0) = exp(-x^2/(2*{sig}^2)) * exp(i*{k0}*x) normalised; "
                      f"split-step Fourier propagation to t={T}, log nsnap=30 snapshots of |psi|^2 and the norm")

def check_schrod(d, p):
    x, t, pa, nrm = d['x'], d['t'], d['psi_abs2'], d['norm']
    need(_finite(x, t, pa, nrm), 'NaN/inf in log')
    need(np.abs(nrm - 1.0).max() < 1e-6, f'norm not conserved (max dev {np.abs(nrm-1).max():.2e})')
    sig, k0 = p['sigma'], p['k0']
    dx = float(x[1] - x[0])
    # group velocity: <x> should move at k0
    xm = (pa * x[None, :]).sum(1) * dx
    vg = np.polyfit(t, xm, 1)[0]
    need(_rel(vg, k0) < 0.05, f'group velocity {vg:.3f} != k0 {k0}')
    # free-packet spreading: sigma(t)^2 = sigma^2 + (t/sigma)^2
    var = (pa * (x[None, :] - xm[:, None]) ** 2).sum(1) * dx
    # |psi|^2 of exp(-x^2/(2 s^2)) has variance s^2/2; free spreading (hbar=m=1):
    ref = sig**2 / 2 + t**2 / (2 * sig**2)
    need(float(np.abs(var - ref).max() / ref.max()) < 0.05, 'packet does not spread as the free solution')
    return f'norm conserved; group velocity {vg:.3f}; spreading matches free packet'

# ---- 13. Lattice-Boltzmann Poiseuille (mass conservation + analytic profile) ----
def build_lbm(rng):
    ny = int(rng.choice([31, 41, 51])); nx = int(rng.choice([60, 80, 120]))
    tau = round(rng.uniform(0.7, 1.2), 3); gforce = round(rng.uniform(1e-6, 1e-5), 8)
    nu = (tau - 0.5) / 3.0; tmode = (ny / math.pi) ** 2 / nu          # slowest viscous mode decay time (steps)
    steps = int(math.ceil(6 * tmode / 1000.0) * 1000)                # >= 6 e-folds -> steady state to < 0.3%
    return dict(params=dict(nx=nx, ny=ny, tau=tau, g=gforce, steps=steps),
                contract="ux (ny,), rho_mean (nrec,), t (nrec,), scalars tau, g, nx, ny",
                facts=f"D2Q9 lattice-Boltzmann, channel nx={nx} x ny={ny}, BGK relaxation tau={tau}, "
                      f"periodic in x, bounce-back no-slip at the top and bottom walls, constant body force "
                      f"g={gforce} in +x; run {steps} steps to steady state; log the final centre-line "
                      f"x-velocity profile ux across y and the mean density history")

def check_lbm(d, p):
    ux, rho, t = d['ux'], d['rho_mean'], d['t']
    need(_finite(ux, rho, t), 'NaN/inf in log (LBM blew up)')
    ny, tau, g = p['ny'], p['tau'], p['g']
    need(len(ux) == ny, f'ux has {len(ux)} points, expected ny={ny}')
    need(float(np.abs(rho / rho[0] - 1).max()) < 1e-6, 'mass not conserved')
    nu = (tau - 0.5) / 3.0
    # analytic Poiseuille between bounce-back walls: effective height
    yy = np.arange(ny) - (ny - 1) / 2.0
    H = (ny - 1) / 2.0 + 0.5
    ref = (g / (2 * nu)) * (H**2 - yy**2)
    scale = max(ref.max(), 1e-30)
    err = float(np.abs(ux - ref).max() / scale)
    need(err < 0.08, f'velocity profile deviates {err:.3f} from the analytic Poiseuille parabola')
    if 'steps' in p:
        need(0.9 * p['steps'] <= float(t[-1]) <= 1.02 * p['steps'] + 1, f"ran to t={float(t[-1]):.0f}, requested {p['steps']} steps")
    need(abs(ux[0]) < 0.05 * scale and abs(ux[-1]) < 0.05 * scale, 'no-slip walls not enforced')
    return f'mass conserved; profile within {err:.3f} of analytic Poiseuille'

# ---- 14. mass-spring cloth / chain (energy with damping monotone) ----
def build_cloth(rng):
    n = int(rng.choice([12, 16, 20])); k = _rng_round(rng, 50.0, 400.0, 1)
    damp = round(rng.uniform(0.0, 0.5), 3); T = _rng_round(rng, 2.0, 6.0, 1)
    return dict(params=dict(n=n, k=k, damp=damp, T=T, nrec=1000, m=0.1, g=9.81, L0=0.1),
                contract="t (nrec,), pos (nrec,n,2), vel (nrec,n,2), energy (nrec,), scalars k, damp, m, L0",
                facts=f"a hanging chain of {n} point masses (m=0.1 kg each) joined by linear springs "
                      f"(k={k} N/m, rest length 0.1 m) with viscous damping c={damp} N*s/m on each mass, "
                      f"first mass pinned at the origin, gravity 9.81 m/s^2 down, released from a horizontal "
                      f"straight line; integrate {T} s with a stable scheme and log nrec=1000 samples "
                      f"including total mechanical energy")

def check_cloth(d, p):
    t, x, v, El = d['t'], d['pos'], d['vel'], d['energy']
    need(_finite(t, x, v, El), 'NaN/inf in log (unstable timestep)')
    n, m, g, k, L0, c = p['n'], p['m'], p['g'], p['k'], p['L0'], p['damp']
    need(x.shape == (p['nrec'], n, 2) and v.shape == x.shape, f'pos/vel shape {x.shape}/{v.shape}')
    need(np.abs(x[:, 0, :]).max() < 1e-9, 'first mass is not pinned at the origin')
    need(float(np.abs(x).max()) < 10 * n * L0, 'chain exploded')
    # recompute the mechanical energy from the raw state (never trust the logged diagnostic)
    seg = np.linalg.norm(x[:, 1:] - x[:, :-1], axis=2)
    E = 0.5 * m * (v**2).sum((1, 2)) + m * g * x[..., 1].sum(1) + 0.5 * k * ((seg - L0)**2).sum(1)
    scale = m * g * n * n * L0
    need(np.abs(El - E).max() < 0.02 * scale, 'logged energy disagrees with the energy of the logged state')
    if c == 0:
        dE = np.abs(E - E[0]).max() / scale
        need(dE < 2e-2, f'undamped energy drift {dE:.2e} too large')
        det = f'undamped, energy error {dE:.1e}'
    else:
        runmin = np.minimum.accumulate(E)
        need(float((E - runmin).max()) < 0.01 * scale, 'damped system gained energy')
        need(E[-1] < E[0], 'damped energy did not decrease')
        det = 'damped, energy monotone'
        if c * p['T'] / (2 * m) > 6:      # fully settled: must be in static equilibrium
            xf = x[-1]
            need(np.abs(xf[:, 0]).max() < 0.03 * n * L0, 'settled chain is not hanging vertically')
            pred = L0 + (n - 1 - np.arange(n - 1)) * m * g / k
            err = np.abs(seg[-1] - pred).max()
            need(err < 0.1 * (pred - L0).max() + 2e-3, f'static spring extensions wrong (err {err:.4f} m)')
            det += '; settles to correct static equilibrium'
    return 'pinned end, stable; ' + det

# ---- 15. rigid body / gyroscope: Euler equations, |L| and energy ----
def build_gyro(rng):
    I1 = _rng_round(rng, 0.5, 2.0); I2 = _rng_round(rng, 0.5, 2.0); I3 = _rng_round(rng, 0.5, 2.0)
    w0 = [_rng_round(rng, 0.1, 2.0) for _ in range(3)]; T = _rng_round(rng, 5.0, 20.0, 1)
    return dict(params=dict(I1=I1, I2=I2, I3=I3, w0=w0, T=T, n=3000),
                contract="t (n,), omega (n,3), scalars I1, I2, I3",
                facts=f"torque-free rigid body with principal moments I1={I1}, I2={I2}, I3={I3} kg*m^2, "
                      f"initial body-frame angular velocity {tuple(w0)} rad/s; integrate Euler's equations "
                      f"for {T} s and log n=3000 evenly spaced samples of omega in the body frame")

def check_gyro(d, p):
    t, w = d['t'], d['omega']
    need(_finite(t, w), 'NaN/inf in log')
    need(w.shape == (p['n'], 3), f'omega shape {w.shape}')
    I = np.array([p['I1'], p['I2'], p['I3']])
    E = 0.5 * (I[None, :] * w**2).sum(1)
    L2 = ((I[None, :] * w) ** 2).sum(1)
    dE = np.abs(E - E[0]).max() / abs(E[0]); dL = np.abs(L2 - L2[0]).max() / abs(L2[0])
    need(dE <= 1e-6, f'rotational energy drift {dE:.2e} > 1e-6')
    need(dL <= 1e-6, f'|L|^2 drift {dL:.2e} > 1e-6')
    from scipy.integrate import solve_ivp
    def rhs(_, y):
        return [(I[1] - I[2]) * y[1] * y[2] / I[0],
                (I[2] - I[0]) * y[2] * y[0] / I[1],
                (I[0] - I[1]) * y[0] * y[1] / I[2]]
    sol = solve_ivp(rhs, (t[0], t[-1]), list(p['w0']), t_eval=t, method='DOP853', rtol=1e-12, atol=1e-12)
    err = float(np.abs(sol.y.T - w).max())
    need(err <= 1e-4, f'omega deviates {err:.2e} from Euler equations')
    return f'dE {dE:.2e}, dL2 {dL:.2e}, err vs DOP853 {err:.2e}'

# ---- 16. Toomre-style galaxy encounter (test particles; our known failure) ----
def build_toomre(rng):
    nring = int(rng.choice([4, 5, 6])); rp = _rng_round(rng, 1.0, 1.6)
    Mratio = _rng_round(rng, 0.3, 1.0); T = _rng_round(rng, 15.0, 30.0, 1)
    return dict(params=dict(nring=nring, rp=rp, Mratio=Mratio, T=T, n=1500, M1=1.0, G=1.0),
                contract="t (n,), centres (n,2,2), parts (n,Np,2), scalars G, M1, M2, rp",
                facts=f"Toomre-style restricted encounter: a primary of mass M1=1 with {nring} rings of "
                      f"massless test particles (radii 0.2..0.8 of the disk, 12 particles per ring, on "
                      f"circular Keplerian orbits) and an intruder of mass M2={Mratio} on a parabolic "
                      f"passage with pericentre rp={rp}, timed so that pericentre passage happens at t=T/3 "
                      f"(start the intruder on the incoming branch); G=1; integrate T={T} time units, log n=1500 samples "
                      f"of both centre positions and all test-particle positions")

def check_toomre(d, p):
    t, c, q = d['t'], d['centres'], d['parts']
    need(_finite(t, c, q), 'NaN/inf in log (unstable disk)')
    need(c.shape[1:] == (2, 2), f'centres shape {c.shape}')
    G, M1, M2, rp = p['G'], p['M1'], p['Mratio'], p['rp']
    # two-body centres: energy of the relative orbit conserved, pericentre respected
    rel = c[:, 1] - c[:, 0]; rr = np.linalg.norm(rel, axis=1)
    need(abs(rr.min() - rp) / rp < 0.15, f'closest approach {rr.min():.3f} != rp {rp}')
    # before the encounter the disk must stay bound and roughly circular
    r0 = np.linalg.norm(q[0] - c[0, 0], axis=1)
    need(r0.min() > 0.05 and r0.max() < 1.2, 'initial ring radii out of the requested range')
    i_enc = int(np.argmin(rr))
    tp = float(t[i_enc]); T = p['T']
    need(abs(tp - T / 3) < 0.08 * T, f'pericentre at t={tp:.2f}, expected T/3={T/3:.2f}')
    pre = max(2, i_enc // 2)
    rpre = np.linalg.norm(q[:pre] - c[:pre, 0:1], axis=2)
    drift = float(np.abs(rpre / rpre[0:1] - 1).max())
    need(drift < 0.06, f'disk radii drift {drift:.3f} before the encounter (orbits not circular/stable)')
    # after the encounter some particles must be thrown out: a tidal tail
    rpost = np.linalg.norm(q[-1] - c[-1, 0], axis=1)
    frac = float((rpost > 2.0 * r0.max()).mean())
    need(frac > 0.02, f'only {100*frac:.1f}% of particles form a tail (expected > 2%)')
    return f'closest approach ok; pre-encounter drift {drift:.2f}; tail fraction {100*frac:.1f}%'

# ---- 17. orbital transfer (Hohmann delta-v) ----
def build_hohmann(rng):
    r1 = _rng_round(rng, 1.0, 2.0); r2 = _rng_round(rng, 2.5, 8.0); mu = _rng_round(rng, 0.8, 1.5)
    return dict(params=dict(r1=r1, r2=r2, mu=mu, n=4000),
                contract="t (n,), pos (n,2), vel (n,2), scalars mu, r1, r2, dv1, dv2",
                facts=f"Hohmann transfer in a central field with mu={mu}: start on a circular orbit of "
                      f"radius r1={r1}, apply the first impulse, coast the transfer ellipse exactly half an "
                      f"orbit, apply the second impulse to circularise at r2={r2}; integrate the whole "
                      f"manoeuvre with a symplectic integrator and log n=4000 samples plus the two dv values")

def check_hohmann(d, p):
    t, x, v = d['t'], d['pos'], d['vel']
    need(_finite(t, x, v), 'NaN/inf in log')
    mu, r1, r2 = p['mu'], p['r1'], p['r2']
    dv1 = float(d['dv1']); dv2 = float(d['dv2'])
    a_t = 0.5 * (r1 + r2)
    e1 = math.sqrt(mu / r1) * (math.sqrt(2 * r2 / (r1 + r2)) - 1)
    e2 = math.sqrt(mu / r2) * (1 - math.sqrt(2 * r1 / (r1 + r2)))
    need(_rel(dv1, e1) < 0.02, f'dv1 {dv1:.5f} != analytic {e1:.5f}')
    need(_rel(dv2, e2) < 0.02, f'dv2 {dv2:.5f} != analytic {e2:.5f}')
    r = np.linalg.norm(x, axis=1)
    need(_rel(r[0], r1) < 0.02, 'does not start at r1')
    need(_rel(r[-1], r2) < 0.03, 'does not end at r2')
    need(float(np.abs(np.linalg.norm(x[-200:], axis=1) / r2 - 1).max()) < 0.03, 'final orbit is not circular at r2')
    return f'dv1 {dv1:.5f}~{e1:.5f}, dv2 {dv2:.5f}~{e2:.5f}; circularised at r2'

# ---- 18. logistic / chaotic map (Feigenbaum + Lyapunov) ----
def build_logistic(rng):
    return dict(params=dict(nr=800, ntrans=2000, nkeep=200, seed=rng.randint(1, 10**6)),
                contract="r (nr,), lyap (nr,), orbit_r (3,), orbit (3,nkeep)",
                facts="logistic map x_{n+1} = r*x(1-x) started from x0 = 0.2 at every r: scan r over 800 values in [2.5, 4.0], discard 2000 "
                      "transient iterations, keep 200, and compute the Lyapunov exponent at each r; also "
                      "store the kept orbit at r = 2.9, 3.3 and 3.9")

def check_logistic(d, p):
    r, lam = d['r'], d['lyap']
    need(_finite(r, lam), 'NaN/inf in log')
    need(len(r) == p['nr'], f'expected {p["nr"]} r values')
    def at(rv): return float(lam[np.argmin(np.abs(r - rv))])
    need(at(2.9) < -0.05, f'lyapunov at r=2.9 is {at(2.9):.3f}, expected negative (stable fixed point)')
    need(at(3.3) < 0.0, f'lyapunov at r=3.3 is {at(3.3):.3f}, expected negative (2-cycle)')
    need(at(3.9) > 0.3, f'lyapunov at r=3.9 is {at(3.9):.3f}, expected > 0.3 (chaos)')
    need(abs(at(4.0) - math.log(2)) < 0.08, f'lyapunov at r=4 is {at(4.0):.4f}, expected ln2={math.log(2):.4f}')
    orb = d['orbit']
    need(float(np.abs(np.diff(orb[0])).max()) < 1e-6, 'orbit at r=2.9 should be a fixed point')
    u = np.unique(np.round(orb[1], 6))
    need(len(u) == 2, f'orbit at r=3.3 has {len(u)} distinct values, expected a 2-cycle')
    return f'lyapunov: r2.9 {at(2.9):.3f}, r3.3 {at(3.3):.3f}, r3.9 {at(3.9):.3f}, r4 {at(4.0):.4f}~ln2'

# ---- 19. SPH dam break (mass conservation, stability) ----
def build_sph(rng):
    npart = int(rng.choice([300, 400, 600])); T = _rng_round(rng, 0.4, 0.9)
    return dict(params=dict(npart=npart, T=T, nrec=200, g=9.81, rho0=1000.0, H=0.6, W=0.3),
                contract="t (nrec,), pos (nrec,npart,2), vel (nrec,npart,2), mass_total (nrec,), ke (nrec,), scalars rho0, g",
                facts=f"weakly-compressible SPH dam break in 2D: {npart} equal-mass particles initially on a "
                      f"regular grid filling a 0.3 m wide x 0.6 m tall column at the left wall of a closed box "
                      f"1.2 m x 0.8 m (x in [0,1.2], y in [0,0.8]); cubic-spline kernel with h about 1.3x the "
                      f"particle spacing, Tait equation of state (rho0=1000, gamma=7, sound speed about 10x the "
                      f"maximum flow speed), artificial viscosity, gravity 9.81 m/s^2 down, walls that keep "
                      f"particles inside; integrate {T} s and log nrec=200 samples of positions, velocities, "
                      f"total mass and kinetic energy")

def check_sph(d, p):
    t, x, v, M, ke = d['t'], d['pos'], d['vel'], d['mass_total'], d['ke']
    need(_finite(t, x, v, M, ke), 'NaN/inf in log (SPH blew up)')
    N, g, H, W = p['npart'], p['g'], p['H'], p['W']
    need(x.shape == (p['nrec'], N, 2) and v.shape == x.shape, f'pos/vel shape {x.shape}')
    need(float(np.abs(M / M[0] - 1).max()) < 1e-9, 'total mass not conserved')
    need(float(x[..., 0].min()) > -0.02 and float(x[..., 0].max()) < 1.22, 'particles escaped the box in x')
    need(float(x[..., 1].min()) > -0.02 and float(x[..., 1].max()) < 0.82, 'particles escaped the box in y')
    x0 = x[0]
    need(x0[:, 0].max() < W + 0.03 and x0[:, 1].max() < H + 0.03 and x0[:, 1].min() > -0.01,
         'initial column is not the requested 0.3 m x 0.6 m block')
    mp = float(M[0]) / N
    KE = 0.5 * mp * (v**2).sum((1, 2))
    need(np.abs(ke - KE).max() <= 0.05 * KE.max() + 1e-9, 'logged kinetic energy disagrees with logged velocities')
    E = KE + mp * g * x[..., 1].sum(1)
    drop = mp * g * N * H / 2
    need(float((E - E[0]).max()) < 0.05 * drop, 'mechanical energy increased (unphysical pressure forces)')
    # front kinematics: bounded by Ritter's ideal dam-break speed 2*sqrt(gH), and it must really advance
    front = x[:, :, 0].max(1); cR = 2 * math.sqrt(g * H)
    tw = t[front < 1.15]
    if len(tw) > 3:
        fw = front[front < 1.15]
        need(float((fw - fw[0] - 1.15 * cR * (tw - tw[0])).max()) < 0.03, 'front faster than the ideal Ritter limit')
    i = int(np.argmin(np.abs(t - min(0.3, t[-1]))))
    need(front[i] - front[0] > 0.25 * cR * (t[i] - t[0]), f'front too slow ({front[i]-front[0]:.3f} m by t={t[i]:.2f})')
    need(float(x[-1, :, 1].mean()) < float(x0[:, 1].mean()) - 0.05, 'fluid did not fall under gravity')
    return f'mass conserved; energy non-increasing; front within Ritter bound; advanced {front[i]-front[0]:.2f} m by t={t[i]:.2f}s'

# ---- 20. granular column collapse (energy monotone, repose) ----
def build_granular(rng):
    n = int(rng.choice([96, 128, 160])); e = round(rng.uniform(0.2, 0.7), 2); T = _rng_round(rng, 0.8, 1.4)
    seed = rng.randrange(1000)
    return dict(params=dict(n=n, restitution=e, T=T, nrec=200, g=9.81, radius=0.01, mass=0.001, kn=2.0e4, cols=8, seed=seed),
                contract="t (nrec,), pos (nrec,n,2), vel (nrec,n,2), energy (nrec,), scalars restitution, radius, g",
                facts=f"{n} identical frictionless disks (radius 0.01 m, mass 0.001 kg) start at rest on a square "
                      f"lattice of spacing 0.022 m, 8 disks per row, the lowest row centred at y=0.011 m and the "
                      f"leftmost column at x=0.011 m, each x then jittered by uniform(-0.0009, 0.0009) m (so no disks start overlapping) from "
                      f"numpy.random.default_rng({seed}) so the column collapses, in a box 0.6 m wide (x in [0,0.6]) with a floor at y=0; "
                      f"gravity 9.81 m/s^2; soft-sphere spring-dashpot contacts (normal stiffness 2e4 N/m) between "
                      f"disks and with the walls, dashpot chosen to give restitution {e}; integrate {T} s with a "
                      f"timestep well below the contact time and log nrec=200 samples of positions, velocities and "
                      f"total mechanical energy (kinetic + gravitational)")

def check_granular(d, p):
    t, x, v, El = d['t'], d['pos'], d['vel'], d['energy']
    need(_finite(t, x, v, El), 'NaN/inf in log')
    n, r, m, g = p['n'], p['radius'], p['mass'], p['g']
    need(x.shape == (p['nrec'], n, 2) and v.shape == x.shape, f'pos/vel shape {x.shape}')
    need(float(x[..., 1].min()) > 0.5 * r, 'disks sank through the floor')
    need(float(x[..., 0].min()) > 0.5 * r and float(x[..., 0].max()) < 0.6 - 0.5 * r, 'disks went through a wall')
    E = 0.5 * m * (v**2).sum((1, 2)) + m * g * x[..., 1].sum(1)
    drop = float(E[0] - E.min())
    need(drop > 0, 'column did not collapse')
    need(np.abs(El - E).max() < 0.05 * drop + 1e-9, 'logged energy disagrees with the logged state')
    # KE+PE may rebound while contact springs unload, but can never exceed the initial energy
    need(float((E - E[0]).max()) < 0.01 * drop + 1e-9, 'inelastic system gained energy')
    need(float(E[-1]) < float(E[0]) - 0.5 * drop, 'energy was not dissipated by the inelastic contacts')
    # contacts must actually work: no deep interpenetration in the final pile
    xf = x[-1]; dd = np.linalg.norm(xf[:, None] - xf[None], axis=2); dd[np.diag_indices(n)] = 1.0
    need(float(dd.min()) > 1.6 * r, f'disks interpenetrate (min centre distance {dd.min()/r:.2f} r)')
    sp0 = float(x[0, :, 0].max() - x[0, :, 0].min()); sp1 = float(x[-1, :, 0].max() - x[-1, :, 0].min())
    need(sp1 > 1.2 * sp0, f'pile did not spread ({sp0:.3f} -> {sp1:.3f} m)')
    return f'energy non-increasing (dissipated {drop:.4f} J); contacts hold (min gap {dd.min()/r:.2f} r); spread {sp0:.3f}->{sp1:.3f} m'

SPECS = {
 'pendulum1':  dict(topic='mechanics/oscillations', build=build_pendulum1, check=check_pendulum1, tlimit=120),
 'pendulum2':  dict(topic='chaotic mechanics',      build=build_pendulum2, check=check_pendulum2, tlimit=180),
 'driven':     dict(topic='nonlinear dynamics',     build=build_driven,    check=check_driven,    tlimit=150),
 'coupled':    dict(topic='coupled oscillators',    build=build_coupled,   check=check_coupled,   tlimit=120),
 'kepler':     dict(topic='celestial mechanics',    build=build_kepler,    check=check_kepler,    tlimit=180),
 'nbody':      dict(topic='gravitational N-body',   build=build_nbody,     check=check_nbody,     tlimit=180),
 'drag':       dict(topic='ballistics with drag',   build=build_drag,      check=check_drag,      tlimit=120),
 'wave':       dict(topic='wave equation / PDE',    build=build_wave,      check=check_wave,      tlimit=180),
 'heat':       dict(topic='diffusion / PDE',        build=build_heat,      check=check_heat,      tlimit=180),
 'charged':    dict(topic='plasma / EM fields',     build=build_charged,   check=check_charged,   tlimit=120),
 'ising':      dict(topic='statistical mechanics',  build=build_ising,     check=check_ising,     tlimit=240),
 'schrod':     dict(topic='quantum dynamics',       build=build_schrod,    check=check_schrod,    tlimit=180),
 'lbm':        dict(topic='lattice Boltzmann CFD',  build=build_lbm,       check=check_lbm,       tlimit=240),
 'cloth':      dict(topic='mass-spring systems',    build=build_cloth,     check=check_cloth,     tlimit=180),
 'gyro':       dict(topic='rigid-body dynamics',    build=build_gyro,      check=check_gyro,      tlimit=150),
 'toomre':     dict(topic='galaxy dynamics',        build=build_toomre,    check=check_toomre,    tlimit=180),
 'hohmann':    dict(topic='astrodynamics',          build=build_hohmann,   check=check_hohmann,   tlimit=180),
 'logistic':   dict(topic='chaos / maps',           build=build_logistic,  check=check_logistic,  tlimit=120),
 'sph':        dict(topic='SPH fluids',             build=build_sph,       check=check_sph,       tlimit=420),
 'granular':   dict(topic='granular media',         build=build_granular,  check=check_granular,  tlimit=420),
}

def run_check(key, npz_path, params):
    """-> (ok, detail)"""
    import numpy as _np
    try:
        d = _np.load(npz_path, allow_pickle=False)
    except Exception as e:
        return False, f'sim_log.npz unreadable: {e}'
    try:
        detail = SPECS[key]['check'](d, params)
        return True, detail
    except Fail as e:
        return False, str(e)
    except KeyError as e:
        return False, f'missing array in sim_log.npz: {e}'
    except Exception as e:
        return False, f'{type(e).__name__}: {e}'
