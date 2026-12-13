"""verify.py: deterministic verifiers for the HALO v4 showcase battery.
Each verifier(outdir, params, answer_text) -> dict(pass=bool, checks=[{name, ok, value, target}], metrics={...}).
A run passes only if every check passes. Verifiers never trust model-reported metrics; they recompute from the saved arrays/geometry."""
import json, os, re, math, subprocess, tempfile
import numpy as np
NGSPICE = os.environ.get("NGSPICE", "/home/box/.local/bin/ngspice")

class V:
    def __init__(s): s.checks = []; s.metrics = {}
    def c(s, name, ok, value=None, target=None):
        s.checks.append(dict(name=name, ok=bool(ok), value=_j(value), target=target)); return bool(ok)
    def out(s, extra=None):
        d = {"pass": bool(s.checks) and all(c["ok"] for c in s.checks), "checks": s.checks, "metrics": {k: _j(v) for k, v in s.metrics.items()},
             "check_frac": round(sum(c["ok"] for c in s.checks) / max(1, len(s.checks)), 4)}
        if extra: d.update(extra)
        return d
def _j(v):
    if isinstance(v, (np.floating, np.integer)): return v.item()
    if isinstance(v, np.ndarray): return v.tolist() if v.size <= 16 else f"array{v.shape}"
    if isinstance(v, float): return float(f"{v:.6g}")
    return v
def fail(msg): return {"pass": False, "checks": [dict(name="artifact", ok=False, value=msg, target="required outputs present")], "metrics": {}, "check_frac": 0.0}
def npz(outdir, name, keys):
    p = os.path.join(outdir, name)
    if not os.path.exists(p): raise FileNotFoundError(f"missing {name}")
    d = np.load(p, allow_pickle=False)
    miss = [k for k in keys if k not in d.files]
    if miss: raise KeyError(f"{name} missing keys {miss}")
    return {k: d[k] for k in d.files}
def rel(a, b): return abs(a - b) / max(abs(b), 1e-300)

# ---------------- CAD ----------------
def cad(outdir, p, ans):
    import trimesh
    v = V(); files = [p["stl"]] + ([p["stl2"]] if p.get("stl2") else [])
    meshes = []
    for f in files:
        fp = os.path.join(outdir, f)
        if not v.c(f"{f} exists", os.path.exists(fp) and os.path.getsize(fp) > 200, os.path.exists(fp)): return v.out()
        try: m = trimesh.load(fp, force="mesh")
        except Exception as e: v.c(f"{f} loads", False, str(e)[:120]); return v.out()
        if not v.c(f"{f} non-empty mesh", len(m.faces) > 10, len(m.faces)): return v.out()
        meshes.append(m)
        bodies = m.split(only_watertight=False)
        v.metrics[f"{f}.faces"] = len(m.faces); v.metrics[f"{f}.bodies"] = len(bodies)
        v.c(f"{f} body count", len(bodies) == p["bodies"], len(bodies), p["bodies"])
        v.c(f"{f} every body watertight", all(b.is_watertight for b in bodies), sum(b.is_watertight for b in bodies), len(bodies))
    m = meshes[0]
    ext = m.extents
    v.metrics["bbox_mm"] = [round(float(x), 2) for x in ext]
    if "bbox" in p:
        err = np.abs(np.sort(ext) - np.sort(p["bbox"])).max()
        v.c("bounding box matches spec", err <= p["bbox_tol"], [round(float(x), 2) for x in ext], f"{p['bbox']} +-{p['bbox_tol']}")
    vol = abs(float(m.volume)) if m.is_watertight else None
    v.metrics["volume_mm3"] = vol
    if "vol_range" in p: v.c("volume in plausible range", vol is not None and p["vol_range"][0] <= vol <= p["vol_range"][1], vol, p["vol_range"])
    if "volume" in p: v.c("volume matches analytic", vol is not None and rel(vol, p["volume"]) <= p["volume_tol"], vol, f"{p['volume']:.0f} +-{p['volume_tol']*100:.0f}%")
    if "min_area" in p: v.c("surface area (fins present)", m.area >= p["min_area"], float(m.area), f">= {p['min_area']}")
    if p["bodies"] == 1 and ("genus" in p or "min_genus" in p):
        g = (2 - m.euler_number) / 2; v.metrics["genus"] = g
        if "genus" in p: v.c("topology: through-hole count (genus)", g == p["genus"], g, p["genus"])
        else: v.c("topology: through-holes/slots present (genus)", g >= p["min_genus"], g, f">= {p['min_genus']}")
    if p.get("com_axis_tol"):
        com = m.center_mass; c = (m.bounds[0] + m.bounds[1]) / 2
        d = float(np.hypot(*(com[:2] - c[:2]))); v.c("rotational balance (COM on axis)", d <= p["com_axis_tol"], d, f"<= {p['com_axis_tol']} mm")
    if p.get("no_intersections"):
        parts = (m.split(only_watertight=False) if len(meshes) == 1 else meshes)
        inter = 0.0; ok_bool = True
        try:
            for i in range(len(parts)):
                for j in range(i + 1, len(parts)):
                    a, b = parts[i], parts[j]
                    if not (a.is_watertight and b.is_watertight): ok_bool = False; continue
                    if np.any(a.bounds[1] < b.bounds[0]) or np.any(b.bounds[1] < a.bounds[0]): continue
                    x = trimesh.boolean.intersection([a, b], engine="manifold")
                    inter += abs(float(x.volume)) if len(x.faces) else 0.0
        except Exception as e: ok_bool = False; v.metrics["intersect_err"] = str(e)[:100]
        v.c("parts do not interpenetrate", ok_bool and inter < 1.0, round(inter, 3), "< 1 mm^3 overlap")
    if p.get("helix_check"):
        z0, z1 = m.bounds[0][2], m.bounds[1][2]; cx, cy = (m.bounds[0][:2] + m.bounds[1][:2]) / 2
        devs = []
        for z in np.linspace(z1 - 8, z1 - 2, 4):
            sec = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
            if sec is None: continue
            pts = np.asarray(sec.vertices)[:, :2]; r = np.hypot(pts[:, 0] - cx, pts[:, 1] - cy)
            ang = np.arctan2(pts[:, 1] - cy, pts[:, 0] - cx); rmax = []
            for k in range(36):
                sel = (ang >= -np.pi + k * np.pi / 18) & (ang < -np.pi + (k + 1) * np.pi / 18)
                if sel.any(): rmax.append(r[sel].max())
            if len(rmax) > 20: devs.append(max(rmax) - min(rmax))
        dv = max(devs) if devs else 0.0
        v.c("jar neck carries a helical thread (section radius varies with angle)", dv >= 0.8, round(dv, 3), ">= 0.8 mm")
        if len(meshes) > 1:
            cap = meshes[1]; v.c("cap encloses neck (concentric, overlapping in z)", abs(np.hypot(*(((cap.bounds[0][:2] + cap.bounds[1][:2]) / 2) - [cx, cy]))) < 1.0 and cap.bounds[0][2] < z1 and cap.extents[0] > m.extents[0] * 0.8, [round(float(x), 2) for x in cap.bounds.ravel()])
    return v.out()

# ---------------- Physics A ----------------
def _dp_rhs(t, y, g=9.81):
    t1, t2, w1, w2 = y; d = t1 - t2; den = 3 - np.cos(2 * d)
    a1 = (-g * 3 * np.sin(t1) - g * np.sin(t1 - 2 * t2) - 2 * np.sin(d) * (w2 ** 2 + w1 ** 2 * np.cos(d))) / den
    a2 = (2 * np.sin(d) * (w1 ** 2 * 2 + g * 2 * np.cos(t1) + w2 ** 2 * np.cos(d))) / den
    return [w1, w2, a1, a2]
def double_pendulum(outdir, p, ans):
    from scipy.integrate import solve_ivp
    v = V(); d = npz(outdir, "pendulum.npz", ["t", "theta1", "theta2", "omega1", "omega2"])
    t = d["t"].astype(float)
    if not v.c("2001 samples on [0,20]", t.shape == (2001,) and abs(t[0]) < 1e-9 and abs(t[-1] - 20) < 1e-6, t.shape): return v.out()
    t1, t2, w1, w2 = (d[k].astype(float) for k in ["theta1", "theta2", "omega1", "omega2"])
    v.c("initial state matches", abs(t1[0] - 2.0) < 1e-6 and abs(t2[0] + 0.5) < 1e-6 and abs(w1[0]) < 1e-9 and abs(w2[0]) < 1e-9, [t1[0], t2[0], w1[0], w2[0]])
    g = 9.81
    E = 0.5 * (2 * w1 ** 2 + w2 ** 2 + 2 * w1 * w2 * np.cos(t1 - t2)) - g * (2 * np.cos(t1) + np.cos(t2))
    drift = np.max(np.abs(E - E[0])) / (g * 1.0); v.metrics["energy_drift_rel_mgl"] = drift
    v.c("energy conserved (|dE|/mgl < 1e-6)", drift < 1e-6, drift, "< 1e-6")
    ref = solve_ivp(_dp_rhs, [0, 5], [2.0, -0.5, 0, 0], method="DOP853", rtol=1e-12, atol=1e-12, t_eval=t[t <= 5])
    n = ref.y.shape[1]; err = max(np.abs(t1[:n] - ref.y[0]).max(), np.abs(t2[:n] - ref.y[1]).max()); v.metrics["traj_err_0_5s"] = err
    v.c("trajectory matches reference over 0-5 s (correct equations of motion)", err < 1e-3, err, "< 1e-3 rad")
    return v.out()
def figure8(outdir, p, ans):
    v = V(); d = npz(outdir, "threebody.npz", ["t", "pos", "vel"]); t, x, u = d["t"].astype(float), d["pos"].astype(float), d["vel"].astype(float)
    if not v.c("shapes (N>=1000, 3, 2)", t.ndim == 1 and len(t) >= 1000 and x.shape == (len(t), 3, 2) and u.shape == x.shape, x.shape): return v.out()
    v.c("spans one period", abs(t[0]) < 1e-9 and abs(t[-1] - p["T"]) < 1e-5, t[-1], p["T"])
    r1 = np.array([-0.97000436, 0.24308753]); v.c("initial conditions", np.abs(x[0] - [r1, -r1, [0, 0]]).max() < 1e-7, x[0].ravel())
    def energy(X, U):
        K = 0.5 * (U ** 2).sum((1, 2)); Pt = 0
        for i in range(3):
            for j in range(i + 1, 3): Pt = Pt - 1 / np.linalg.norm(X[:, i] - X[:, j], axis=1)
        return K + Pt
    E = energy(x, u); de = np.max(np.abs(E - E[0])) / abs(E[0]); v.metrics["energy_drift_rel"] = de
    v.c("energy conserved (rel < 1e-8)", de < 1e-8, de, "< 1e-8")
    ret = np.abs(x[-1] - x[0]).max(); v.metrics["return_err"] = ret
    v.c("closes the figure-eight after one period", ret < 1e-4, ret, "< 1e-4")
    com = np.abs(x.mean(1)).max(); v.c("centre of mass fixed", com < 1e-6, com)
    return v.out()
def hohmann(outdir, p, ans):
    v = V(); d = npz(outdir, "hohmann.npz", ["t", "r", "v"]); mu, r1, r2 = p["mu"], p["r1"], p["r2"]
    try: j = json.load(open(os.path.join(outdir, "hohmann.json")))
    except Exception as e: v.c("hohmann.json readable", False, str(e)[:80]); return v.out()
    t, R, U = d["t"].astype(float), d["r"].astype(float), d["v"].astype(float)
    at = (r1 + r2) / 2; dv1 = math.sqrt(mu / r1) * (math.sqrt(2 * r2 / (r1 + r2)) - 1); dv2 = math.sqrt(mu / r2) * (1 - math.sqrt(2 * r1 / (r1 + r2))); tt = math.pi * math.sqrt(at ** 3 / mu)
    for k, ref in [("dv1_mps", dv1), ("dv2_mps", dv2), ("transfer_time_s", tt)]:
        val = float(j.get(k, float("nan"))); v.c(f"{k} correct", rel(val, ref) < 0.005, val, f"{ref:.1f} +-0.5%")
    if not v.c("trajectory shapes", R.ndim == 2 and R.shape[1] == 2 and U.shape == R.shape and len(t) == len(R) and len(t) > 100, R.shape): return v.out()
    v.c("sampled at least every 60 s", np.max(np.diff(t)) <= 60.0 + 1e-6, float(np.max(np.diff(t))))
    rn = np.linalg.norm(R, axis=1); v.c("starts on 7000 km orbit", rel(rn[0], r1) < 1e-3, rn[0])
    T2 = 2 * math.pi * math.sqrt(r2 ** 3 / mu)
    v.c("run covers transfer + one GEO period", t[-1] >= tt + 0.95 * T2, t[-1], tt + T2)
    late = t >= tt + 60; rr = rn[late] if late.any() else np.array([0.0])
    dev = np.max(np.abs(rr - r2)) / r2; v.metrics["final_orbit_radius_dev"] = dev
    v.c("final orbit circular at 42164 km (within 1%)", late.any() and dev < 0.01, dev, "< 0.01")
    mid = (t > 60) & (t < tt - 60); spec = 0.5 * (U ** 2).sum(1) - mu / rn
    if mid.any(): eps = np.ptp(spec[mid]) / abs(-mu / (2 * at)); v.c("transfer-arc energy conserved (integrator accuracy)", eps < 1e-4, eps, "< 1e-4")
    return v.out()
# ---------------- Physics B ----------------
def heat2d(outdir, p, ans):
    v = V(); d = npz(outdir, "heat.npz", ["x", "y", "t", "u"]); x, y, t, u = (d[k].astype(float) for k in ["x", "y", "t", "u"])
    if not v.c("shapes (51,101,101)", u.shape == (51, 101, 101) and len(x) == 101 and len(t) == 51, u.shape): return v.out()
    v.c("snapshot times 0..5 step 0.1", np.abs(t - np.linspace(0, 5, 51)).max() < 1e-9, [t[0], t[-1]])
    X, Y = np.meshgrid(x, y); err = max(np.abs(u[k] - np.exp(-2 * np.pi ** 2 * p["alpha"] * t[k]) * np.sin(np.pi * X) * np.sin(np.pi * Y)).max() for k in range(51))
    v.metrics["max_err_vs_exact"] = err; v.c("matches exact solution (max err < 1e-3)", err < 1e-3, err, "< 1e-3")
    b = max(np.abs(u[:, 0, :]).max(), np.abs(u[:, -1, :]).max(), np.abs(u[:, :, 0]).max(), np.abs(u[:, :, -1]).max()); v.c("Dirichlet boundaries held at 0", b < 1e-9, b)
    v.c("maximum principle (no overshoot)", u.max() <= 1 + 1e-9 and u.min() >= -1e-9, [u.min(), u.max()])
    return v.out()
def double_slit(outdir, p, ans):
    v = V(); d = npz(outdir, "wave.npz", ["x", "y", "t_frames", "frames", "intensity"]); x, y, I, F = d["x"].astype(float), d["y"].astype(float), d["intensity"].astype(float), d["frames"]
    if not v.c("grid 401x401, 40-80 frames", len(x) == 401 and len(y) == 401 and F.ndim == 3 and F.shape[1:] == (401, 401) and 40 <= F.shape[0] <= 80 and I.shape == (401,), F.shape): return v.out()
    v.c("field finite (stable, CFL respected)", bool(np.isfinite(F).all() and np.isfinite(I).all()) and np.abs(F).max() < 1e3, float(np.nanmax(np.abs(F))))
    L, lam, dd = p["L"], p["lam"], p["d"]
    y1 = L * math.tan(math.asin(lam / dd)); ym = L * math.tan(math.asin(0.5 * lam / dd))
    def at(yy, w=0.02): return I[np.abs(y - yy) <= w].mean()
    c0, mn, mx1 = at(0), 0.5 * (at(ym) + at(-ym)), 0.5 * (at(y1, 0.04) + at(-y1, 0.04))
    v.metrics.update(I_center=c0, I_first_min=mn, I_first_max=mx1, y_first_max_theory=y1)
    v.c("bright central fringe", c0 > 0 and c0 >= 0.6 * I.max(), c0 / max(I.max(), 1e-30), ">= 0.6 of max")
    v.c("dark first minimum at theory position", mn < 0.35 * c0, mn / max(c0, 1e-30), "< 0.35 of centre")
    sel = (np.abs(y) > 0.3) & (np.abs(y) < 0.65)
    yp = abs(y[sel][np.argmax(I[sel])]) if sel.any() else 0
    v.c("first-order maximum at L tan(asin(lambda/d))", abs(yp - y1) < 0.07, yp, f"{y1:.3f} +-0.07")
    v.c("symmetric pattern", np.abs(I - I[::-1]).max() <= 0.25 * I.max(), float(np.abs(I - I[::-1]).max() / max(I.max(), 1e-30)))
    return v.out()
def _ss_ref():
    N = 4096; x = np.linspace(-100, 100, N, endpoint=False); dx = x[1] - x[0]; k = 2 * np.pi * np.fft.fftfreq(N, dx)
    psi = np.exp(-(x + 30) ** 2 / (4 * 25) + 1j * x); psi /= np.sqrt((abs(psi) ** 2).sum() * dx)
    V0 = np.where(np.abs(x) < 1, 0.6, 0.0); dt = 0.01; eV = np.exp(-0.5j * V0 * dt); eK = np.exp(-0.5j * k ** 2 * dt)
    for _ in range(6000): psi = eV * np.fft.ifft(eK * np.fft.fft(eV * psi))
    return (abs(psi[x > 1]) ** 2).sum() * dx
def tunneling(outdir, p, ans):
    v = V(); d = npz(outdir, "tunnel.npz", ["x", "V", "t", "psi"]); x, Vp, t, psi = d["x"].astype(float), d["V"].astype(float), d["t"].astype(float), d["psi"]
    if not v.c("shapes (121, 4096) complex", psi.shape == (121, 4096) and np.iscomplexobj(psi) and len(x) == 4096, psi.shape): return v.out()
    dx = x[1] - x[0]; norms = (np.abs(psi) ** 2).sum(1) * dx; dn = np.abs(norms - 1).max(); v.metrics["norm_dev"] = dn
    v.c("probability conserved (|norm-1| < 1e-6)", dn < 1e-6, dn)
    v.c("barrier V=0.6 on |x|<1", np.abs(Vp - np.where(np.abs(x) < 1, 0.6, 0)).max() < 1e-9 or np.sum(np.abs(Vp - np.where(np.abs(x) < 1, 0.6, 0)) > 1e-9) <= 2)
    T_arr = (np.abs(psi[-1][x > 1]) ** 2).sum() * dx; Tref = _ss_ref(); v.metrics.update(T_arrays=T_arr, T_ref=Tref)
    v.c("transmission matches reference split-step", abs(T_arr - Tref) < 0.01, T_arr, f"{Tref:.4f} +-0.01")
    try: j = json.load(open(os.path.join(outdir, "tunnel.json"))); Tj, Rj = float(j["T"]), float(j["R"])
    except Exception as e: v.c("tunnel.json T,R", False, str(e)[:80]); return v.out()
    v.c("reported T consistent with arrays", abs(Tj - T_arr) < 2e-3, Tj); v.c("T + R ~ 1", abs(Tj + Rj - 1) < 0.01, Tj + Rj)
    return v.out()
# ---------------- Physics C ----------------
def galton(outdir, p, ans):
    v = V(); d = npz(outdir, "galton.npz", ["pegs", "peg_radius", "ball_radius", "frames", "bin_edges", "final_counts"]); F = d["frames"].astype(float); N = p["N"]
    if not v.c("frames (F>=750, 150, 2)", F.ndim == 3 and F.shape[0] >= 750 and F.shape[1:] == (N, 2), F.shape): return v.out()
    pegs = np.array([[2 + 4 * j + 2 * (i % 2), 100 - 4 * i] for i in range(12) for j in range(15 - (i % 2))])
    P = d["pegs"].astype(float); ok = P.shape == (174, 2) and all(np.min(np.linalg.norm(P - q, axis=1)) < 1e-6 for q in pegs)
    v.c("peg lattice matches spec (174 pegs)", ok, P.shape)
    r = float(d["ball_radius"]); last = F[-1]
    v.c("no ball escaped walls/floor (no tunnelling)", F[:, :, 0].min() >= -0.05 and F[:, :, 0].max() <= 60.05 and F[:, :, 1].min() >= -0.05, [F[:, :, 0].min(), F[:, :, 0].max(), F[:, :, 1].min()])
    v.c("all balls settled in bins (y < 30)", (last[:, 1] < 30).all(), int((last[:, 1] < 30).sum()), N)
    from scipy.spatial.distance import pdist
    ov = (2 * r - pdist(last)).max(); v.c("no ball overlap at rest (< 0.25 r)", ov < 0.25 * r, ov)
    mv = np.abs(F[-1] - F[-2]).max(); v.c("at rest at end", mv < 0.05, mv)
    edges = np.array([0] + list(range(6, 55, 4)) + [60]); cnt = np.histogram(last[:, 0], edges)[0]
    v.c("final_counts consistent with positions", np.array_equal(cnt, d["final_counts"].astype(int)) , cnt.tolist())
    s = last[:, 0].std(); v.metrics.update(std_x=s, mean_x=last[:, 0].mean(), counts=cnt.tolist())
    v.c("bell-shaped spread (std vs binomial 6.9 cm)", 3.5 <= s <= 14 and abs(last[:, 0].mean() - 30) < 3, s, "3.5..14, mean 30+-3")
    return v.out()
def cradle(outdir, p, ans):
    v = V(); d = npz(outdir, "cradle.npz", ["t", "theta", "pivots", "L", "r"]); t, th = d["t"].astype(float), d["theta"].astype(float)
    if not v.c("theta (N,5), dt<=1ms, 3 s", th.ndim == 2 and th.shape[1] == 5 and len(t) == len(th) and np.diff(t).max() <= 1.0001e-3 and t[-1] >= 2.999, th.shape): return v.out()
    L, r, m, g = 0.3, 0.02, 0.1, 9.81; px = np.array([0, 0.04, 0.08, 0.12, 0.16])
    v.c("initial: ball 1 at -30 deg, rest hanging", abs(th[0, 0] + math.radians(30)) < 1e-3 and np.abs(th[0, 1:]).max() < 1e-6, th[0].tolist())
    X = px + L * np.sin(th); Y = -L * np.cos(th)
    gap = np.min(np.hypot(np.diff(X, axis=1), np.diff(Y, axis=1)), axis=1); pen = (2 * r - gap).max()
    v.c("no interpenetration (< 2% r)", pen < 0.02 * r, pen, f"< {0.02 * r}")
    dt = np.gradient(t); w = np.gradient(th, t, axis=0)
    E = (0.5 * m * (L * w) ** 2 + m * g * (L - L * np.cos(th))).sum(1); E0 = m * g * L * (1 - math.cos(math.radians(30)))
    q = (t > 0.05) & (t < 2.95); de = np.abs(np.median(E[q][-200:]) - E0) / E0; v.metrics["energy_dev"] = de
    v.c("energy conserved (< 3% after 3 s)", de < 0.03, de)
    early = t < 0.75; r5 = th[early, 4].max(); v.c("momentum transferred: ball 5 swings out >= 24 deg", r5 >= math.radians(24), math.degrees(r5))
    mid = np.abs(th[:, 1:4]).max(); v.c("middle balls stay nearly still (< 6 deg)", mid < math.radians(6), math.degrees(mid))
    return v.out()
def gas(outdir, p, ans):
    from scipy import stats
    from scipy.spatial.distance import pdist
    v = V(); d = npz(outdir, "gas.npz", ["t", "pos", "vel"]); t, X, U = d["t"].astype(float), d["pos"].astype(float), d["vel"].astype(float)
    if not v.c("shapes (201, 200, 2)", X.shape == (201, 200, 2) and U.shape == X.shape and len(t) == 201, X.shape): return v.out()
    s0 = np.linalg.norm(U[0], axis=1); v.c("initial speeds all 1", np.abs(s0 - 1).max() < 1e-9, float(np.abs(s0 - 1).max()))
    KE = 0.5 * (U ** 2).sum((1, 2)); dke = np.abs(KE - KE[0]).max() / KE[0]; v.metrics["ke_drift"] = dke
    v.c("kinetic energy conserved (< 1e-3)", dke < 1e-3, dke)
    ov = max((0.02 - pdist(X[k])).max() for k in range(0, 201, 5)); v.c("no disk overlap (< 10% r)", ov < 1e-3, ov)
    inside = X.min() >= 0.01 - 1e-3 and X.max() <= 0.99 + 1e-3; v.c("disks stay in box", inside, [X.min(), X.max()])
    s = np.linalg.norm(U[-1], axis=1); sig = math.sqrt((s ** 2).mean() / 2); ks = stats.kstest(s, "rayleigh", args=(0, sig)); v.metrics["ks_p"] = ks.pvalue
    v.c("relaxed to 2D Maxwell-Boltzmann (KS p > 0.001)", ks.pvalue > 1e-3, ks.pvalue)
    v.c("velocities actually evolved (collisions happened)", np.abs(s - 1).std() > 0.2, float(np.abs(s - 1).std()))
    return v.out()
# ---------------- Physics D ----------------
def _truss_ref(E, A, P):
    nodes = [(2 * k, 0.0) for k in range(7)] + [(2 * k + 1, 2.0) for k in range(6)]
    el = [(k, k + 1) for k in range(6)] + [(7 + k, 8 + k) for k in range(5)] + [e for k in range(6) for e in [(7 + k, k), (7 + k, k + 1)]]
    X = np.array(nodes); n = len(X); K = np.zeros((2 * n, 2 * n))
    for a, b in el:
        dx = X[b] - X[a]; Lm = np.linalg.norm(dx); c, s = dx / Lm; k = E * A / Lm * np.outer([-c, -s, c, s], [-c, -s, c, s]); idx = [2 * a, 2 * a + 1, 2 * b, 2 * b + 1]; K[np.ix_(idx, idx)] += k
    f = np.zeros(2 * n)
    for k in range(1, 6): f[2 * k + 1] = -P
    fixed = [0, 1, 13]; free = [i for i in range(2 * n) if i not in fixed]; u = np.zeros(2 * n); u[free] = np.linalg.solve(K[np.ix_(free, free)], f[free])
    F = {}
    for a, b in el:
        dx = X[b] - X[a]; Lm = np.linalg.norm(dx); e = dx / Lm; F[frozenset([nodes[a], nodes[b]])] = E * A / Lm * e @ (u[2 * b:2 * b + 2] - u[2 * a:2 * a + 2])
    return X, u.reshape(-1, 2), F
def truss(outdir, p, ans):
    v = V(); d = npz(outdir, "truss.npz", ["nodes", "elements", "displacements", "axial_force"]); X, el, U, F = d["nodes"].astype(float), d["elements"].astype(int), d["displacements"].astype(float), d["axial_force"].astype(float)
    Xr, Ur, Fr = _truss_ref(p["E"], p["A"], p["P"])
    if not v.c("13 nodes, 23 members", X.shape == (13, 2) and el.shape == (23, 2) and U.shape == (13, 2) and F.shape == (23,), [X.shape, el.shape]): return v.out()
    key = lambda q: (round(float(q[0]), 3), round(float(q[1]), 3)); geo = {key(q) for q in X} == {key(q) for q in Xr}
    v.c("node geometry matches spec", geo)
    mem = {frozenset([key(X[a]), key(X[b])]) for a, b in el}; refm = {frozenset([key(a) for a in k]) for k in Fr}
    if not v.c("member connectivity matches spec", geo and mem == refm, len(mem & refm)): return v.out()
    Fref = {frozenset([key(a) for a in k]): val for k, val in Fr.items()}
    errF = max(abs(F[i] - Fref[frozenset([key(X[a]), key(X[b])])]) for i, (a, b) in enumerate(el)) / max(abs(x) for x in Fref.values())
    v.c("member forces correct (tension +)", errF < 0.01, errF, "< 1% of max")
    mid = [i for i in range(13) if key(X[i]) == (6.0, 0.0)][0]; dref = Ur[[i for i in range(13) if key(Xr[i]) == (6.0, 0.0)][0], 1]; v.metrics.update(midspan_mm=U[mid, 1] * 1e3, ref_mm=dref * 1e3)
    v.c("midspan deflection correct", rel(U[mid, 1], dref) < 0.01, U[mid, 1], f"{dref:.5g} m")
    return v.out()
def beam(outdir, p, ans):
    v = V(); d = npz(outdir, "beam.npz", ["x", "w_static", "freqs_hz", "modes"]); x, w, f, M = (d[k].astype(float) for k in ["x", "w_static", "freqs_hz", "modes"])
    if not v.c("shapes", x.shape == (41,) and w.shape == (41,) and f.shape == (4,) and M.shape == (4, 41), [x.shape, f.shape, M.shape]): return v.out()
    L, b, h, E, rho, P = p["L"], p["b"], p["h"], p["E"], p["rho"], p["P"]; I = b * h ** 3 / 12; A = b * h
    wa = -P * x ** 2 * (3 * L - x) / (6 * E * I); tip = -P * L ** 3 / (3 * E * I)
    v.c("tip deflection = PL^3/3EI (0.5%)", rel(w[-1], tip) < 0.005, w[-1], f"{tip:.5g}")
    v.c("deflection curve matches analytic (1%)", np.abs(w - wa).max() / abs(tip) < 0.01, float(np.abs(w - wa).max() / abs(tip)))
    bl = np.array([1.875104, 4.694091, 7.854757, 10.995541]); fa = bl ** 2 / (2 * np.pi * L ** 2) * math.sqrt(E * I / (rho * A))
    v.metrics.update(freqs=f.tolist(), freqs_ref=fa.tolist())
    v.c("natural frequencies match analytic (1%)", np.all(np.abs(f / fa - 1) < 0.01), [round(z, 2) for z in f], [round(z, 2) for z in fa])
    xi = x / L; ok = True
    for n in range(4):
        s = bl[n]; sig = (np.cosh(s) + np.cos(s)) / (np.sinh(s) + np.sin(s)); ph = np.cosh(s * xi) - np.cos(s * xi) - sig * (np.sinh(s * xi) - np.sin(s * xi)); ph /= np.abs(ph).max()
        mm = M[n] / max(np.abs(M[n]).max(), 1e-30); e = min(np.abs(mm - ph).max(), np.abs(mm + ph).max()); ok &= e < 0.02
    v.c("mode shapes match analytic", ok)
    return v.out()
def solenoid(outdir, p, ans):
    v = V(); d = npz(outdir, "solenoid.npz", ["x", "z", "Bx", "Bz", "z_axis", "Bz_axis"]); za, Ba, Bz = d["z_axis"].astype(float), d["Bz_axis"].astype(float), d["Bz"].astype(float)
    if not v.c("shapes", d["Bx"].shape == (81, 61) and Bz.shape == (81, 61) and za.shape == (201,) and Ba.shape == (201,), Bz.shape): return v.out()
    R, Ls, N, I = p["R"], p["Ls"], p["N"], p["I"]; mu0 = 4e-7 * math.pi; n = N / Ls
    an = mu0 * n * I / 2 * ((za + Ls / 2) / np.sqrt((za + Ls / 2) ** 2 + R ** 2) - (za - Ls / 2) / np.sqrt((za - Ls / 2) ** 2 + R ** 2))
    c = Ba[np.argmin(np.abs(za))]; cref = mu0 * N * I / math.sqrt(Ls ** 2 + 4 * R ** 2)
    v.c("centre field mu0 N I / sqrt(L^2+4R^2) (2%)", rel(abs(c), cref) < 0.02, c, f"{cref:.5g} T")
    e = np.abs(np.abs(Ba) - an).max() / cref; v.c("axial profile matches finite-solenoid formula (3%)", e < 0.03, e)
    x = d["x"].astype(float); fin = np.isfinite(Bz); sym = np.nanmax(np.abs(Bz - Bz[:, ::-1])[fin & fin[:, ::-1]]) / cref if fin.any() else 1
    v.c("field symmetric in x", sym < 0.05, sym)
    j0 = np.argmin(np.abs(d["z"])); i_out = np.argmin(np.abs(x - 0.12)); v.c("weak return field outside coil", abs(Bz[j0, i_out]) < 0.2 * cref, float(Bz[j0, i_out]))
    return v.out()
# ---------------- SPICE ----------------
def run_spice(netlist_path, analysis, vectors, workdir, extra=""):
    src = open(netlist_path).read(); lines = []; skip = False; stripped = 0
    for ln in src.splitlines():
        l = ln.strip().lower()
        if l.startswith(".control"): skip = True; stripped += 1; continue
        if skip:
            if l.startswith(".endc"): skip = False
            continue
        if re.match(r"^\.(ac|tran|op|dc|end|probe|print|plot|save|meas|measure)\b", l): stripped += (not l.startswith(".end")); continue
        lines.append(ln)
    ctl = "\n".join(lines) + f"\n.control\nset wr_singlescale\nset wr_vecnames\noption numdgt=10\n{analysis}\n{extra}\nwrdata {workdir}/spice_out.txt {' '.join(vectors)}\n.endc\n.end\n"
    rp = os.path.join(workdir, "spice_run.cir"); open(rp, "w").write(ctl)
    r = subprocess.run([NGSPICE, "-b", rp], capture_output=True, text=True, timeout=180)
    open(os.path.join(workdir, "spice_run.log"), "w").write(r.stdout[-20000:] + "\n--stderr--\n" + r.stderr[-5000:])
    out = os.path.join(workdir, "spice_out.txt")
    if not os.path.exists(out): raise RuntimeError("ngspice produced no data: " + (r.stdout + r.stderr)[-300:])
    A = np.loadtxt(out, skiprows=1, ndmin=2)
    return A, stripped, r.stdout
def _ac(outdir, analysis, v):
    A, stripped, so = run_spice(os.path.join(outdir, "circuit.cir"), analysis, ["vr(out)", "vi(out)"], outdir)
    f = A[:, 0]; H = A[:, 1] + 1j * A[:, 2]; db = 20 * np.log10(np.abs(H) + 1e-30)
    np.savez(os.path.join(outdir, "spice_ac.npz"), f=f, db=db, ph=np.degrees(np.unwrap(np.angle(H))))
    v.metrics["contract_analysis_lines_stripped"] = stripped
    return f, db
def _at(f, db, f0): return float(np.interp(math.log10(f0), np.log10(f), db))
def spice_ac_lpf(outdir, p, ans):
    v = V()
    try: f, db = _ac(outdir, p["analysis"], v)
    except Exception as e: v.c("netlist simulates in ngspice", False, str(e)[:160]); return v.out()
    v.c("netlist simulates in ngspice", True)
    g0 = _at(f, db, 10); v.c("passband gain 0 dB +-0.5", abs(g0) <= 0.5, g0)
    i = np.where(db < g0 - 3)[0]; f3 = float(f[i[0]]) if len(i) else float("nan"); v.metrics["f_3db"] = f3
    v.c("-3 dB cutoff 1 kHz +-5%", len(i) > 0 and abs(f3 - p["fc"]) / p["fc"] <= 0.05, f3, "950..1050 Hz")
    pk = db[f < 2000].max() - g0; v.c("no peaking > 0.5 dB (Butterworth)", pk <= 0.5, pk)
    a10 = g0 - _at(f, db, 1e4); v.c(">= 38 dB attenuation at 10 kHz (2nd order)", a10 >= 38, a10)
    sp = os.path.join(outdir, "schematic.png")
    ok = False
    if os.path.exists(sp):
        from PIL import Image
        im = np.asarray(Image.open(sp).convert("L")); ok = im.size > 10000 and 0.005 < (im < 128).mean() < 0.6
    v.c("schemdraw schematic.png rendered", ok)
    return v.out()
def spice_ac_notch(outdir, p, ans):
    v = V()
    try: f, db = _ac(outdir, p["analysis"], v)
    except Exception as e: v.c("netlist simulates in ngspice", False, str(e)[:160]); return v.out()
    v.c("netlist simulates in ngspice", True)
    ref = max(_at(f, db, 10), _at(f, db, 1000)); d60 = _at(f, db, 60); v.metrics.update(db10=_at(f, db, 10), db60=d60, db1k=_at(f, db, 1000), notch_f=float(f[np.argmin(db)]))
    v.c(">= 30 dB attenuation at 60 Hz", d60 <= -30 , d60)
    v.c("<= 3 dB loss at 10 Hz", _at(f, db, 10) >= -3, _at(f, db, 10)); v.c("<= 3 dB loss at 1 kHz", _at(f, db, 1000) >= -3, _at(f, db, 1000))
    return v.out()
def spice_ce(outdir, p, ans):
    v = V()
    try: f, db = _ac(outdir, p["analysis"], v)
    except Exception as e: v.c("netlist simulates in ngspice", False, str(e)[:160]); return v.out()
    v.c("netlist simulates in ngspice", True)
    g = 10 ** (_at(f, db, 1000) / 20); v.metrics["gain_1k"] = g; v.c("|gain| = 20 +-3 at 1 kHz", 17 <= g <= 23, g)
    try:
        A, _, _ = run_spice(os.path.join(outdir, "circuit.cir"), "op", ["v(col)"], outdir); vc = float(A[0, -1])
    except Exception as e: vc = float("nan"); v.metrics["op_err"] = str(e)[:100]
    v.metrics["v_col"] = vc; v.c("collector bias 4..8 V", 4 <= vc <= 8, vc)
    v.c("uses Q1 2N3904", re.search(r"(?im)^\s*q1\s", open(os.path.join(outdir, "circuit.cir")).read()) is not None)
    return v.out()
def _tran(outdir, analysis, v):
    A, stripped, so = run_spice(os.path.join(outdir, "circuit.cir"), analysis, ["v(out)"], outdir)
    t, y = A[:, 0], A[:, 1]; np.savez(os.path.join(outdir, "spice_tran.npz"), t=t, v=y); return t, y
def spice_wien(outdir, p, ans):
    v = V()
    try: t, y = _tran(outdir, p["analysis"], v)
    except Exception as e: v.c("netlist simulates in ngspice", False, str(e)[:160]); return v.out()
    v.c("netlist simulates in ngspice", True)
    tt = np.linspace(0.04, 0.06, 20001); yy = np.interp(tt, t, y) if t[-1] >= 0.0599 else np.zeros_like(tt)
    yc = yy - yy.mean(); zc = tt[1:][(yc[:-1] < 0) & (yc[1:] >= 0)]; fq = (len(zc) - 1) / (zc[-1] - zc[0]) if len(zc) > 3 else 0.0
    pp1 = np.ptp(yy[tt < 0.05]); pp2 = np.ptp(yy[tt >= 0.05]); v.metrics.update(freq=fq, pp=pp2)
    v.c("oscillates at 1 kHz +-10%", 900 <= fq <= 1100, fq)
    v.c("p-p amplitude 2..22 V", 2 <= pp2 <= 22, pp2)
    v.c("amplitude stable (ratio 0.85..1.15)", pp1 > 0 and 0.85 <= pp2 / pp1 <= 1.15, pp2 / pp1 if pp1 else None)
    return v.out()
def spice_buck(outdir, p, ans):
    v = V()
    try: t, y = _tran(outdir, p["analysis"], v)
    except Exception as e: v.c("netlist simulates in ngspice", False, str(e)[:160]); return v.out()
    v.c("netlist simulates in ngspice", True)
    w = (t >= 2.5e-3) & (t <= 3e-3)
    if not v.c("simulated full 3 ms", w.sum() > 10, int(w.sum())): return v.out()
    tt = np.linspace(2.5e-3, 3e-3, 50001); yy = np.interp(tt, t, y); avg = yy.mean(); rp = np.ptp(yy); v.metrics.update(avg=avg, ripple=rp, peak=y.max())
    v.c("Vout average 5.00 V +-5%", 4.75 <= avg <= 5.25, avg); v.c("ripple <= 50 mV p-p", rp <= 0.05, rp); v.c("start-up overshoot <= 8 V", y.max() <= 8, y.max())
    sw = re.search(r"(?im)^\s*s\w*\s", open(os.path.join(outdir, "circuit.cir")).read()) is not None; v.c("uses switching element (S model)", sw)
    return v.out()
# ---------------- PCB ----------------
def pcb_geom(b):
    from shapely.geometry import box, LineString, Point
    pads, tracks = [], []
    for c in b["components"]:
        for pd in c["pads"]:
            x, y, w, h = float(pd["x"]), float(pd["y"]), float(pd["w"]), float(pd["h"])
            pads.append(dict(ref=c["ref"], num=str(pd["num"]), net=str(pd["net"]), geom=box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)))
    for tr in b.get("tracks", []):
        pts = [tuple(map(float, q)) for q in tr["points"]]; wd = float(tr["width_mm"])
        g = (LineString(pts) if len(pts) > 1 else Point(pts[0])).buffer(wd / 2, quad_segs=8)
        tracks.append(dict(net=str(tr["net"]), width=wd, geom=g, pts=pts))
    return pads, tracks
def pcb_drc(b, p, v):
    from shapely.geometry import box
    from shapely.ops import unary_union
    W, H = float(b["board"]["width_mm"]), float(b["board"]["height_mm"])
    v.c("board size matches spec", abs(W - p["size"][0]) <= 0.5 and abs(H - p["size"][1]) <= 0.5, [W, H], p["size"])
    pads, tracks = pcb_geom(b)
    comps = {c["ref"]: c for c in b["components"]}
    cnt_ok = all(r in comps and len(comps[r]["pads"]) == n for r, n in p["refs"].items()); v.c("all required parts with correct pad counts", cnt_ok, {r: len(comps[r]["pads"]) if r in comps else None for r in p["refs"]})
    nets = {pd["net"] for pd in pads}; v.c("net names exactly as specified", nets == set(p["nets"]), sorted(nets), p["nets"])
    pin_ok = True; bad = []
    for ref, spec in p["pin_nets"].items():
        if ref not in comps: pin_ok = False; continue
        pm = {str(pd["num"]): str(pd["net"]) for pd in comps[ref]["pads"]}
        if isinstance(spec.get("*"), list):
            if sorted(pm.values()) != sorted(spec["*"]): pin_ok = False; bad.append(ref)
            continue
        for num, net in pm.items():
            want = spec.get(num, spec.get("*"))
            if want is not None and want != net: pin_ok = False; bad.append(f"{ref}.{num}")
        if any(k not in pm for k in spec if k != "*"): pin_ok = False; bad.append(ref + "?")
    v.c("pin-to-net assignment matches the circuit", pin_ok, bad[:6])
    if tracks: v.c(f"track width >= {p['min_width']} mm", min(t["width"] for t in tracks) >= p["min_width"] - 1e-9, min(t["width"] for t in tracks))
    inner = box(0.3, 0.3, W - 0.3, H - 0.3); allg = [x["geom"] for x in pads + tracks]
    v.c("all copper >= 0.3 mm inside board edge", all(inner.contains(g) for g in allg), sum(not inner.contains(g) for g in allg))
    viol = []; un = {n: unary_union([x["geom"] for x in pads + tracks if x["net"] == n]) for n in nets}
    nl = sorted(nets); mind = 1e9
    for i in range(len(nl)):
        for j in range(i + 1, len(nl)):
            dd = un[nl[i]].distance(un[nl[j]]); mind = min(mind, dd)
            if dd < p["clr"] - 1e-6:
                a = un[nl[i]].buffer(p["clr"] / 2).intersection(un[nl[j]].buffer(p["clr"] / 2))
                viol.append((nl[i], nl[j], round(dd, 3), list(a.centroid.coords)[0] if not a.is_empty else None))
    v.metrics["min_clearance_mm"] = mind; v.metrics["drc_violations"] = [x[:3] for x in viol][:10]
    v.c(f"DRC clearance >= {p['clr']} mm between nets (no shorts)", not viol, round(mind, 3) if mind < 1e9 else None)
    unconnected = []
    for n in nets:
        g = un[n]; parts = list(g.geoms) if g.geom_type == "MultiPolygon" else [g]
        npads = [x for x in pads if x["net"] == n]
        ids = {min(range(len(parts)), key=lambda k: parts[k].distance(x["geom"].centroid)) for x in npads}
        if len(ids) > 1: unconnected.append(n)
    v.c("every net fully routed (connectivity)", not unconnected and len(tracks) > 0, unconnected)
    return dict(viol=viol, unconnected=unconnected)
def pcb(outdir, p, ans):
    v = V()
    try: b = json.load(open(os.path.join(outdir, "board.json")))
    except Exception as e: v.c("board.json valid", False, str(e)[:120]); return v.out()
    try: info = pcb_drc(b, p, v)
    except Exception as e: v.c("board.json follows schema", False, f"{type(e).__name__}: {str(e)[:120]}"); return v.out()
    return v.out({"drc": {"viol": [list(x[:3]) + [x[3]] for x in info["viol"]], "unconnected": info["unconnected"]}})
def _spice_val(s):
    s = s.strip().lower(); m = re.match(r"^([0-9.eE+-]+)\s*(meg|[tgkmunpf]?)", s)
    if not m: return None
    mult = dict(t=1e12, g=1e9, meg=1e6, k=1e3, m=1e-3, u=1e-6, n=1e-9, p=1e-12, f=1e-15).get(m.group(2), 1.0)
    try: return float(m.group(1)) * mult
    except ValueError: return None
def pcb_rc(outdir, p, ans):
    r = pcb(outdir, p, ans); v = V(); v.checks = r["checks"]; v.metrics = r["metrics"]
    try: f, db = _ac(outdir, p["analysis"], v)
    except Exception as e: v.c("circuit.cir simulates", False, str(e)[:160]); return v.out({"drc": r.get("drc")})
    i = np.where(db < db[0] - 3)[0]; f3 = float(f[i[0]]) if len(i) else float("nan"); v.metrics["f_3db"] = f3
    v.c("simulated fc = 1 kHz +-5%", len(i) > 0 and abs(f3 - 1000) <= 50, f3)
    net = open(os.path.join(outdir, "circuit.cir")).read(); el = {}
    for ln in net.splitlines():
        t = ln.split()
        if len(t) >= 4 and t[0][0].lower() in "rc": el[t[0].upper()] = ([t[1].lower(), t[2].lower()], _spice_val(t[3]))
    try:
        b = json.load(open(os.path.join(outdir, "board.json"))); comps = {c["ref"]: c for c in b["components"]}
        mp = {"IN": "in", "OUT": "out", "GND": "0"}; cons = True
        for ref in ["R1", "C1"]:
            bn = sorted(mp.get(str(pd["net"]), "?") for pd in comps[ref]["pads"]); sn = sorted(el.get(ref, ([], 0))[0]); cons &= bn == sn
            bv = _spice_val(str(comps[ref].get("value", ""))); sv = el.get(ref, (0, None))[1]
            cons &= bv is not None and sv is not None and abs(bv - sv) <= 0.01 * abs(sv)
    except Exception: cons = False
    v.c("board and SPICE netlist agree (refs, nets, values)", cons)
    return v.out({"drc": r.get("drc")})
# ---------------- JSON / RDKit ----------------
def parse_json_answer(ans, strict):
    s = ans.strip()
    if not strict:
        m = re.search(r"```(?:json)?\s*\n(.*?)```", s, re.S)
        if m: s = m.group(1).strip()
    return json.loads(s)
def rdkit(outdir, p, ans):
    from rdkit import Chem
    from rdkit.Chem import Descriptors, Crippen, Lipinski
    v = V(); bare = True
    try: j = parse_json_answer(ans, True)
    except Exception:
        bare = False
        try: j = parse_json_answer(ans, False)
        except Exception as e: v.c("answer is JSON with smiles", False, str(e)[:80]); return v.out()
    v.metrics["bare_json"] = bare
    smi = j.get("smiles") if isinstance(j, dict) else None; m = Chem.MolFromSmiles(smi) if isinstance(smi, str) else None
    if not v.c("valid SMILES (RDKit parses)", m is not None, smi): return v.out()
    json.dump({"smiles": smi, "name": j.get("name")}, open(os.path.join(outdir, "mol.json"), "w"))
    q = lambda s: len(m.GetSubstructMatches(Chem.MolFromSmarts(s)))
    v.c("contains pyridine", q("c1ccncc1") >= 1, q("c1ccncc1"))
    v.c("exactly one carboxylic acid", q("[CX3](=O)[OX2H1]") == 1, q("[CX3](=O)[OX2H1]"))
    v.c("exactly one amide", q("[NX3][CX3](=[OX1])[#6]") == 1, q("[NX3][CX3](=[OX1])[#6]"))
    mw = Descriptors.MolWt(m); lp = Crippen.MolLogP(m); hd = Lipinski.NumHDonors(m); ha = Lipinski.NumHAcceptors(m)
    v.metrics.update(MW=mw, cLogP=lp, HBD=hd, HBA=ha, rings=m.GetRingInfo().NumRings())
    v.c("MW 300-400", 300 <= mw <= 400, mw); v.c("cLogP 1-3", 1 <= lp <= 3, lp); v.c("HBD <= 2", hd <= 2, hd); v.c("HBA <= 6", ha <= 6, ha)
    v.c(">= 2 rings", m.GetRingInfo().NumRings() >= 2, m.GetRingInfo().NumRings())
    v.c("no stereocentres", len(Chem.FindMolChiralCenters(m, includeUnassigned=True)) == 0)
    return v.out()
def _json_tool(ans, name, v):
    s = ans.strip(); v.metrics["fenced"] = s.startswith("```")
    try: j = json.loads(s)
    except Exception as e: v.c("bare JSON (parses with json.loads, no fences/prose)", False, s[:60]); return None
    v.c("bare JSON (parses with json.loads, no fences/prose)", True)
    if not v.c("calls the right tool", isinstance(j, dict) and j.get("name") == name and isinstance(j.get("arguments"), dict), j.get("name") if isinstance(j, dict) else None): return None
    return j["arguments"]
def json_cnc(outdir, p, ans):
    v = V(); a = _json_tool(ans, "schedule_cnc_job", v)
    if a is None: return v.out()
    v.c("material 6061-T6", a.get("material") == "6061-T6", a.get("material")); v.c("quantity 25 (two dozen plus one)", a.get("quantity") == 25 and isinstance(a.get("quantity"), int), a.get("quantity"))
    tol = a.get("tolerance_mm"); v.c("tolerance 0.0004 in = 0.01016 mm", isinstance(tol, (int, float)) and abs(tol - 0.01016) <= 0.0005, tol)
    v.c("finish anodized_black", a.get("finish") == "anodized_black", a.get("finish")); v.c("due next Friday 2026-12-18", a.get("due_date") == "2026-12-18", a.get("due_date"))
    v.c("priority rush (7 days < 10)", a.get("priority") == "rush", a.get("priority"))
    return v.out()
def json_beam(outdir, p, ans):
    v = V(); a = _json_tool(ans, "beam_check", v)
    if a is None: return v.out()
    for k, ref in [("length_m", 1.8288), ("load_N", 2224.111), ("E_Pa", 1.99948e11), ("I_m4", 5.16128e-6)]:
        val = a.get(k); v.c(f"{k} = {ref:.6g}", isinstance(val, (int, float)) and rel(val, ref) < 0.005, val)
    v.c("support cantilever", a.get("support") == "cantilever", a.get("support"))
    return v.out()

REG = {k: globals()[k] for k in ["cad", "double_pendulum", "figure8", "hohmann", "heat2d", "double_slit", "tunneling", "galton", "cradle", "gas", "truss", "beam", "solenoid",
                                  "spice_ac_lpf", "spice_ac_notch", "spice_ce", "spice_wien", "spice_buck", "pcb", "pcb_rc", "rdkit", "json_cnc", "json_beam"]}
def verify(item, outdir, answer):
    try: return REG[item["verifier"]](outdir, item["params"], answer)
    except (FileNotFoundError, KeyError) as e: return fail(str(e)[:200])
    except Exception as e: return fail(f"verifier error on model output: {type(e).__name__}: {str(e)[:200]}")

try:
    import verify_ext as _vx
except ImportError: pass
