"""Pre-committed verifier for the Python tasks (physics p*, materials m*, crypto c*). Local only."""
import json, os, re, sys, subprocess, math, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PY = os.environ.get("MYTHIC_PY", sys.executable)
TIMEOUT = dict(p=45, m=45, c=30)
BANNED = ["cryptography", "Crypto", "Cryptodome", "ecdsa", "coincurve", "sympy", "gmpy2", "reedsolo", "galois", "fpylll", "olll", "phe", "secp256k1", "tinyec", "fastecdsa"]

def chk(checks, name, ok, value=""):
    checks.append(dict(name=name, ok=bool(ok), value=str(value)[:200])); return ok
def close(x, ref, rel=None, ab=None):
    try: x = float(x)
    except Exception: return False
    if not math.isfinite(x): return False
    tol = max(rel * abs(ref) if rel else 0, ab or 0); return abs(x - ref) <= tol
def run_py(code, work, tid):
    os.makedirs(work, exist_ok=True); open(os.path.join(work, "main.py"), "w").write(code)
    env = dict(os.environ, MPLBACKEND="Agg", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1", PYTHONHASHSEED="0")
    try:
        r = subprocess.run([PY, "main.py"], cwd=work, capture_output=True, text=True, timeout=TIMEOUT[tid[0]], env=env)
        out, err, rc = r.stdout, r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        out, err, rc = (e.stdout or b"").decode(errors="ignore") if isinstance(e.stdout, bytes) else (e.stdout or ""), "TIMEOUT", -9
    open(os.path.join(work, "exec.log"), "w").write(f"rc={rc}\n--stdout--\n{out[-4000:]}\n--stderr--\n{err[-4000:]}")
    res = None
    for line in out.splitlines()[::-1]:
        if line.startswith("RESULT:"):
            try: res = json.loads(line[7:].strip())
            except Exception: res = None
            break
    return rc, res, err
def snaps(work, mindim):
    p = os.path.join(work, "snapshots.npy")
    if not os.path.exists(p): return None
    try:
        a = np.load(p, allow_pickle=False); return a if a.ndim >= mindim and a.shape[0] >= 20 and np.all(np.isfinite(a)) else None
    except Exception: return None
def figure_ok(work):
    p = os.path.join(work, "figure.png")
    try:
        from PIL import Image; im = Image.open(p); return im.size[0] >= 200 and im.size[1] >= 150
    except Exception: return False

# ---------------- per-task checks: (res, work, checks) ----------------
def p1(r, w, c):
    chk(c, "u_min on vertical centreline = -0.2109 +/- 0.02 (Ghia Re=100)", close(r.get("u_min"), -0.2109, ab=0.02), r.get("u_min"))
    chk(c, "y of u_min = 0.4531 +/- 0.06", close(r.get("y_u_min"), 0.4531, ab=0.06), r.get("y_u_min"))
    chk(c, "v_max on horizontal centreline = 0.1753 +/- 0.02 at x = 0.2344 +/- 0.06", close(r.get("v_max"), 0.1753, ab=0.02) and close(r.get("x_v_max"), 0.2344, ab=0.06), (r.get("v_max"), r.get("x_v_max")))
    chk(c, "v_min = -0.2453 +/- 0.025 at x = 0.8047 +/- 0.06", close(r.get("v_min"), -0.2453, ab=0.025) and close(r.get("x_v_min"), 0.8047, ab=0.06), (r.get("v_min"), r.get("x_v_min")))
    s = snaps(w, 3); chk(c, "snapshots.npy: >=20 2-D vorticity frames", s is not None and s.ndim == 3, None if s is None else s.shape)
def p2(r, w, c):
    chk(c, "energy_initial = 14.715 J (+/-1e-6 rel)", close(r.get("energy_initial"), 14.715, rel=1e-6), r.get("energy_initial"))
    chk(c, "theta1(5 s), theta2(5 s) match reference (+/-2e-3 rad, unwrapped)", close(r.get("theta1_t5"), -2.0769407, ab=2e-3) and close(r.get("theta2_t5"), -1.5971164, ab=2e-3), (r.get("theta1_t5"), r.get("theta2_t5")))
    chk(c, "energy_drift < 1e-5 over 20 s", close(r.get("energy_drift"), 0, ab=1e-5), r.get("energy_drift"))
    v = r.get("sep_t10"); chk(c, "sep_t10 within one decade of reference 1.42e-3 (chaotic growth from 1e-8)", isinstance(v, (int, float)) and v > 0 and abs(math.log10(v) - math.log10(1.4178e-3)) <= 1, v)
    s = snaps(w, 2); chk(c, "snapshots.npy: >=20 frames of (x1,y1,x2,y2)", s is not None and s.shape[-1] == 4 and np.allclose(np.hypot(s[:, 0], s[:, 1]), 1, atol=1e-6), None if s is None else s.shape)
def p3(r, w, c):
    chk(c, "reflected energy fraction R = 1/9 +/- 0.011", close(r.get("R"), 1 / 9, ab=0.011), r.get("R"))
    chk(c, "transmitted energy fraction T = 8/9 +/- 0.015", close(r.get("T"), 8 / 9, ab=0.015), r.get("T"))
    chk(c, "R + T = 1 +/- 0.02 (energy conserved)", close((r.get("R") or 0) + (r.get("T") or 0), 1, ab=0.02))
    s = snaps(w, 2); chk(c, "snapshots.npy: >=20 frames of Ez(x)", s is not None and s.ndim == 2 and s.shape[1] >= 200, None if s is None else s.shape)
def p4(r, w, c):
    chk(c, "energy_initial = -1.287142 +/- 1e-4", close(r.get("energy_initial"), -1.2871420, ab=1e-4), r.get("energy_initial"))
    chk(c, "max_rel_energy_error < 5e-6 (symplectic, dt=1e-3)", close(r.get("max_rel_energy_error"), 0, ab=5e-6), r.get("max_rel_energy_error"))
    chk(c, "return_distance after one period < 1e-3", close(r.get("return_distance"), 0, ab=1e-3), r.get("return_distance"))
    chk(c, "max_abs_angular_momentum < 1e-8", close(r.get("max_abs_angular_momentum"), 0, ab=1e-8), r.get("max_abs_angular_momentum"))
    s = snaps(w, 3); x0 = np.array([[0.97000436, -0.24308753], [-0.97000436, 0.24308753], [0, 0]])
    chk(c, "snapshots.npy: (T,3,2) positions, first frame = initial condition, last frame near it", s is not None and s.shape[1:] == (3, 2) and np.allclose(s[0], x0, atol=1e-3) and np.allclose(s[-1], x0, atol=0.1), None if s is None else s.shape)
def p5(r, w, c):
    chk(c, "norm_initial = 4 +/- 1e-3", close(r.get("norm_initial"), 4.0, ab=1e-3), r.get("norm_initial"))
    chk(c, "norm_rel_change < 1e-6, hamiltonian_rel_change < 1e-3", close(r.get("norm_rel_change"), 0, ab=1e-6) and close(r.get("hamiltonian_rel_change"), 0, ab=1e-3), (r.get("norm_rel_change"), r.get("hamiltonian_rel_change")))
    pk = r.get("peaks_final"); ok = isinstance(pk, list) and len(pk) == 2 and all(isinstance(v, (int, float)) for v in pk)
    chk(c, "two solitons emerge at x = -10.70, +10.70 (+/-0.3)", ok and close(sorted(pk)[0], -10.703, ab=0.3) and close(sorted(pk)[1], 10.703, ab=0.3), pk)
    chk(c, "peak_amp_final = 1.00 +/- 0.03 (shape preserved)", close(r.get("peak_amp_final"), 1.0, ab=0.03), r.get("peak_amp_final"))
    s = snaps(w, 2); chk(c, "snapshots.npy: >=20 frames of |psi(x)| (1024 points)", s is not None and s.ndim == 2 and s.shape[1] == 1024 and np.all(s >= 0), None if s is None else s.shape)
def p6(r, w, c):
    chk(c, "energy_initial = 0.0747133 (+/-1e-4 rel)", close(r.get("energy_initial"), 0.07471328, rel=1e-4), r.get("energy_initial"))
    chk(c, "max_rel_energy_error < 1e-3", close(r.get("max_rel_energy_error"), 0, ab=1e-3), r.get("max_rel_energy_error"))
    chk(c, "min_mode1_fraction = 0.054 +/- 0.03", close(r.get("min_mode1_fraction"), 0.0537, ab=0.03), r.get("min_mode1_fraction"))
    chk(c, "recurrence_time = 9627 +/- 4%", close(r.get("recurrence_time"), 9627, rel=0.04), r.get("recurrence_time"))
    chk(c, "recurrence_max_fraction = 0.981 +/- 0.03", close(r.get("recurrence_max_fraction"), 0.9809, ab=0.03), r.get("recurrence_max_fraction"))
    s = snaps(w, 2); chk(c, "snapshots.npy: >=20 frames of first-8 mode energies", s is not None and s.ndim == 2 and s.shape[1] == 8, None if s is None else s.shape)
def m1(r, w, c):
    chk(c, "E(Gamma) = 3t = 8.1 eV, E(M) = t = 2.7 eV, E(K) = 0 (+/-0.01)", close(r.get("E_Gamma"), 8.1, ab=0.01) and close(r.get("E_M"), 2.7, ab=0.01) and close(r.get("E_K"), 0, ab=0.01), (r.get("E_Gamma"), r.get("E_M"), r.get("E_K")))
    chk(c, "Dirac velocity vF = 8.74e5 m/s (+/-2%)", close(r.get("vF_m_per_s"), 8.737e5, rel=0.02), r.get("vF_m_per_s"))
    chk(c, "bandwidth = 6t = 16.2 eV", close(r.get("bandwidth"), 16.2, ab=0.02), r.get("bandwidth"))
CH0 = 0.1 * np.random.default_rng(0).uniform(-1, 1, (128, 128))
def ch_F(c):
    gx = (np.roll(c, -1, 1) - np.roll(c, 1, 1)) / 2; gy = (np.roll(c, -1, 0) - np.roll(c, 1, 0)) / 2
    return float(np.sum(0.25 * (c ** 2 - 1) ** 2 + 0.5 * (gx ** 2 + gy ** 2)))
def ch_L(c):
    S = np.abs(np.fft.fft2(c - c.mean())) ** 2; k = 2 * np.pi * np.fft.fftfreq(128); K = np.sqrt(k[:, None] ** 2 + k[None, :] ** 2)
    return float(2 * np.pi / (np.sum(K * S) / np.sum(S)))
def m2(r, w, c):
    s = snaps(w, 3); ok = s is not None and s.shape[1:] == (128, 128)
    chk(c, "snapshots.npy: >=20 frames of 128x128 c-field", ok, None if s is None else s.shape)
    if not ok:
        for n in ("first frame is the specified initial condition", "mass conserved", "free energy non-increasing", "phase separation", "coarsening"): chk(c, n, False, "no snapshots")
        return
    chk(c, "first frame equals the specified seeded initial condition (|d| < 1e-9)", float(np.abs(s[0] - CH0).max()) < 1e-9, float(np.abs(s[0] - CH0).max()))
    m = s.reshape(len(s), -1).mean(1); chk(c, "mass conserved across frames (|d mean| < 1e-8)", float(np.abs(m - m[0]).max()) < 1e-8, float(np.abs(m - m[0]).max()))
    F = np.array([ch_F(x) for x in s]); chk(c, "free energy (recomputed by verifier) non-increasing and drops >50%", bool(np.all(np.diff(F) <= 1e-6 * abs(F[0]))) and F[-1] < 0.5 * F[0], f"{F[0]:.1f}->{F[-1]:.1f}")
    chk(c, "phase separation: >=50% of final cells have |c| > 0.8", float(np.mean(np.abs(s[-1]) > 0.8)) >= 0.5, float(np.mean(np.abs(s[-1]) > 0.8)))
    L1, L2 = ch_L(s[len(s) // 4]), ch_L(s[-1]); chk(c, "coarsening: domain length grows >=1.3x from 25% to end", L2 >= 1.3 * L1, f"{L1:.2f}->{L2:.2f}")
    chk(c, "reported mass_final / F_final consistent with snapshots (mass 1e-6, F 25%)", close(r.get("mass_final"), float(m[-1]), ab=1e-6) and close(r.get("F_final"), F[-1], rel=0.25), (r.get("mass_final"), r.get("F_final"), F[-1]))
def m3(r, w, c):
    ref = [[0.0, 0.618034], [0.816497, 1.110139], [1.560211, 1.618034]]; br = r.get("branches")
    ok = isinstance(br, list) and len(br) == 3 and all(isinstance(b, list) and len(b) == 2 for b in br)
    chk(c, "branch [min,max] for acoustic/optical1/optical2 match reference (+/-0.005)", ok and all(close(br[i][j], ref[i][j], ab=0.005) for i in range(3) for j in range(2)), br)
    chk(c, "gap1 = 0.1985, gap2 = 0.4501 (+/-0.005)", close(r.get("gap1"), 0.198463, ab=0.005) and close(r.get("gap2"), 0.450072, ab=0.005), (r.get("gap1"), r.get("gap2")))
    chk(c, "sound velocity = sqrt(1/18) = 0.2357 (+/-1%)", close(r.get("sound_velocity"), 0.235702, rel=0.01), r.get("sound_velocity"))
def m4(r, w, c):
    ref = dict(B_voigt=137.0667, B_reuss=137.0667, G_voigt=54.64, G_reuss=40.0339, B_hill=137.0667, G_hill=47.3369, E_hill=127.3504, poisson_hill=0.34515, zener_A=3.20851, universal_AU=1.82422, E_100=66.6888, E_110=130.3376, E_111=191.1497)
    chk(c, "Voigt/Reuss/Hill bulk & shear moduli (+/-0.3%)", all(close(r.get(k), ref[k], rel=3e-3) for k in ("B_voigt", "B_reuss", "G_voigt", "G_reuss", "B_hill", "G_hill")), {k: r.get(k) for k in ("G_voigt", "G_reuss", "G_hill")})
    chk(c, "Hill Young's modulus and Poisson ratio (+/-0.3%)", close(r.get("E_hill"), ref["E_hill"], rel=3e-3) and close(r.get("poisson_hill"), ref["poisson_hill"], rel=3e-3), (r.get("E_hill"), r.get("poisson_hill")))
    chk(c, "Zener A and universal anisotropy A^U (+/-0.3%)", close(r.get("zener_A"), ref["zener_A"], rel=3e-3) and close(r.get("universal_AU"), ref["universal_AU"], rel=3e-3), (r.get("zener_A"), r.get("universal_AU")))
    chk(c, "directional Young's moduli E[100], E[110], E[111] (+/-0.3%)", all(close(r.get(k), ref[k], rel=3e-3) for k in ("E_100", "E_110", "E_111")), (r.get("E_100"), r.get("E_110"), r.get("E_111")))
def m5(r, w, c):
    L = math.sqrt(196 / 0.7); chk(c, "box_length = sqrt(196/0.7) = 16.733", close(r.get("box_length"), L, ab=1e-4), r.get("box_length"))
    s = snaps(w, 3); ok = s is not None and s.shape[1:] == (196, 2)
    chk(c, "snapshots.npy: >=20 frames of 196 2-D positions", ok, None if s is None else s.shape)
    if not ok:
        for n in ("no overlaps", "g(r) peak", "g(r)->1", "reported peak consistent"): chk(c, n, False, "no snapshots")
        return
    iu = np.triu_indices(196, 1); h = np.zeros(150); rmin = 9
    for p in s[-20:]:
        d = p[:, None, :] - p[None, :, :]; d -= L * np.round(d / L); rr = np.sqrt((d ** 2).sum(-1))[iu]; rmin = min(rmin, rr.min()); h += np.histogram(rr, bins=150, range=(0, L / 2))[0]
    e = np.linspace(0, L / 2, 151); rc = 0.5 * (e[1:] + e[:-1]); g = h / (20 * 98 * np.pi * (e[1:] ** 2 - e[:-1] ** 2) * 196 / L ** 2); i = int(np.argmax(g))
    chk(c, "no particle overlaps (min pair distance > 0.75 sigma)", rmin > 0.75, f"{rmin:.3f}")
    chk(c, "verifier-recomputed g(r): first peak at r in [1.0, 1.2], height in [1.8, 4.5]", 1.0 <= rc[i] <= 1.2 and 1.8 <= g[i] <= 4.5, f"r={rc[i]:.3f} g={g[i]:.2f}")
    tail = g[(rc > 3.0)]; chk(c, "g(r) -> 1 at large r (mean over r>3 in [0.9, 1.1])", 0.9 <= tail.mean() <= 1.1, f"{tail.mean():.3f}")
    chk(c, "reported g_peak_r / g_peak_height consistent with snapshots (+/-0.08, +/-25%)", close(r.get("g_peak_r"), rc[i], ab=0.08) and close(r.get("g_peak_height"), g[i], rel=0.25), (r.get("g_peak_r"), r.get("g_peak_height"), round(float(g[i]), 2)))
def m6(r, w, c):
    chk(c, "Tc = Omega/(2R) = 1202.72 K (+/-0.5 K)", close(r.get("Tc"), 1202.7236, ab=0.5), r.get("Tc"))
    def pair(k, ref):
        v = r.get(k); return isinstance(v, list) and len(v) == 2 and close(min(v), ref, ab=2e-3) and close(max(v), 1 - ref, ab=2e-3)
    chk(c, "binodal at 900 K and 1100 K (+/-0.002)", pair("binodal_900", 0.1112494) and pair("binodal_1100", 0.2556812), (r.get("binodal_900"), r.get("binodal_1100")))
    chk(c, "spinodal at 900 K and 1100 K (+/-0.002)", pair("spinodal_900", 0.2491523) and pair("spinodal_1100", 0.3538758), (r.get("spinodal_900"), r.get("spinodal_1100")))
def hx(v):
    try:
        if isinstance(v, bool): return None
        if isinstance(v, str): v = v.strip().lower(); return int(v, 16) if v.startswith("0x") or re.fullmatch(r"[0-9a-f]*[a-f][0-9a-f]*", v) else int(v)
        return int(v) if isinstance(v, int) else None
    except Exception: return None
def c1(r, w, c):
    chk(c, "2G x-coordinate correct", hx(r.get("G2_x")) == 0xc6047f9441ed7d6d3045406e95c07cd85c778e4b8cef3ca7abac09b95c709ee5, r.get("G2_x"))
    chk(c, "public key A (x, y) correct", hx(r.get("pubA_x")) == 0xbdaacd4005b749220f16a830dc7d985e83033a31f4ccb682660b6a94944d5730 and hx(r.get("pubA_y")) == 0xe3e8867893e03a7553dfc4f317d9a7caa890d3c49a43ae4ad12b7e67b6323e53, r.get("pubA_x"))
    chk(c, "public key B x correct", hx(r.get("pubB_x")) == 0xd0599f248935d64d502707bf881972d3ef2182ab0daedef2f7f6f0534a694444, r.get("pubB_x"))
    chk(c, "ECDH shared secret x correct", hx(r.get("shared_x")) == 0xb5a043d54d95427c9432366699072114fca81f6a6e9f665fa3287ca8290a66be, r.get("shared_x"))
    chk(c, "n*G = point at infinity reported true", r.get("nG_is_infinity") is True, r.get("nG_is_infinity"))
SH = {"1": 277777776677777777667777777766, "2": 543209875454320987545432098752, "3": 919753085341975308534197530848, "4": 1407407406340740740634074074054, "5": 2006172838450617283845061728370}
def c2(r, w, c):
    s = r.get("shares"); chk(c, "all 5 shares exact", isinstance(s, dict) and all(hx(s.get(k)) == v if isinstance(s.get(k), int) else (str(s.get(k)) == str(v)) for k, v in SH.items()), s)
    chk(c, "secret recovered from shares {2,4,5} and {1,3,5}", str(r.get("recovered_245")) == "123456789012345678901234567890" and str(r.get("recovered_135")) == "123456789012345678901234567890", (r.get("recovered_245"), r.get("recovered_135")))
    chk(c, "2-share interpolation (x=1,4) gives the specified wrong value", str(r.get("two_share_guess_14")) == "170141183361703798521810760394896451397", r.get("two_share_guess_14"))
def c3(r, w, c):
    chk(c, "systematic codeword (message + 8 parity bytes) exact", str(r.get("codeword_hex", "")).lower() == "4672616374616c206c696768742c203230323621fceab39d9645e332", r.get("codeword_hex"))
    chk(c, "corrupted word exact", str(r.get("corrupted_hex", "")).lower() == "46723b6374616ce36c696768743d203230323621fceab39d96bae332", r.get("corrupted_hex"))
    chk(c, "decoder locates the 4 error positions", sorted(r.get("error_positions") or []) == [2, 7, 13, 25] if isinstance(r.get("error_positions"), list) else False, r.get("error_positions"))
    chk(c, "decoder recovers the exact message", str(r.get("recovered_message_hex", "")).lower() == "4672616374616c206c696768742c203230323621", r.get("recovered_message_hex"))
def c4(r, w, c):
    q1 = 2147496341; p1 = 2 * q1 + 1; q2 = 549755913719; p2 = 2 * q2 + 1
    x1, x2 = r.get("x1"), r.get("x2")
    chk(c, "instance 1: 4^x1 = h1 (mod p1)", isinstance(x1, int) and pow(4, x1, p1) == pow(4, 1234567891, p1), x1)
    chk(c, "instance 2: 9^x2 = h2 (mod p2)", isinstance(x2, int) and pow(9, x2, p2) == pow(9, 314159265358, p2), x2)
def c5(r, w, c):
    ref = dict(n=1000036000099, lam=166672333344, mu=899921148031, c1=537214055511124016484256, c2=800843213929159919639981, c_sum=719003368378326834382211, dec_sum=1761242, dec_scaled=2969694)
    chk(c, "n, lambda, mu exact", all(hx(r.get(k)) == ref[k] for k in ("n", "lam", "mu")), {k: r.get(k) for k in ("n", "lam", "mu")})
    chk(c, "ciphertexts c1, c2 exact (given r1, r2)", hx(r.get("c1")) == ref["c1"] and hx(r.get("c2")) == ref["c2"], (r.get("c1"), r.get("c2")))
    chk(c, "homomorphic sum: c1*c2 mod n^2 exact and decrypts to m1+m2", hx(r.get("c_sum")) == ref["c_sum"] and hx(r.get("dec_sum")) == ref["dec_sum"], (r.get("c_sum"), r.get("dec_sum")))
    chk(c, "scalar homomorphism: Dec(c1^7) = 7*m1", hx(r.get("dec_scaled")) == ref["dec_scaled"], r.get("dec_scaled"))
LLL_IN = [[105, 821, 404, 328], [881, 667, 644, 927], [181, 483, 87, 500], [893, 834, 732, 441]]
def c6(r, w, c):
    from fractions import Fraction as Fr
    B = r.get("reduced_basis"); ok = isinstance(B, list) and len(B) == 4 and all(isinstance(v, list) and len(v) == 4 and all(isinstance(x, int) for x in v) for v in B)
    chk(c, "reduced_basis is a 4x4 integer matrix", ok, B)
    if not ok:
        for n in ("same lattice", "size-reduced", "Lovasz", "short first vector"): chk(c, n, False, "bad basis")
        return
    import numpy as _np
    A = _np.array(LLL_IN, dtype=object); Bm = _np.array(B, dtype=object)
    def det(M):
        M = [[Fr(x) for x in row] for row in M]; n = len(M); d = Fr(1)
        for i in range(n):
            p = next((k for k in range(i, n) if M[k][i] != 0), None)
            if p is None: return Fr(0)
            if p != i: M[i], M[p] = M[p], M[i]; d = -d
            d *= M[i][i]
            for k in range(i + 1, n):
                f = M[k][i] / M[i][i]; M[k] = [a - f * b for a, b in zip(M[k], M[i])]
        return d
    dA, dB = det(LLL_IN), det(B)
    def solve(M, v):  # coefficients x with x*M = v
        T = [list(map(Fr, col)) for col in zip(*M)]; n = 4; aug = [T[i] + [Fr(v[i])] for i in range(n)]
        for i in range(n):
            p = next(k for k in range(i, n) if aug[k][i] != 0); aug[i], aug[p] = aug[p], aug[i]
            for k in range(n):
                if k != i: f = aug[k][i] / aug[i][i]; aug[k] = [a - f * b for a, b in zip(aug[k], aug[i])]
        return [aug[i][n] / aug[i][i] for i in range(n)]
    same = abs(dA) == abs(dB) and dB != 0 and all(all(x.denominator == 1 for x in solve(LLL_IN, b)) for b in B)
    chk(c, "same lattice: every output vector is an integer combination of the input and |det| preserved", same, f"detA={dA} detB={dB}")
    Bs = []; mu = [[Fr(0)] * 4 for _ in range(4)]
    for i, b in enumerate(B):
        v = [Fr(x) for x in b]
        for j in range(i):
            mu[i][j] = sum(Fr(x) * y for x, y in zip(b, Bs[j])) / sum(y * y for y in Bs[j]); v = [a - mu[i][j] * cc for a, cc in zip(v, Bs[j])]
        Bs.append(v)
    chk(c, "size-reduced: |mu_ij| <= 1/2", all(abs(mu[i][j]) <= Fr(1, 2) for i in range(4) for j in range(i)))
    n2 = lambda v: sum(x * x for x in v)
    chk(c, "Lovasz condition holds with delta = 3/4", all(n2(Bs[k]) >= (Fr(3, 4) - mu[k][k - 1] ** 2) * n2(Bs[k - 1]) for k in range(1, 4)))
    chk(c, "first vector norm^2 <= 250093 (LLL-quality short vector) and reported first_norm_sq matches", n2(B[0]) <= 250093 and r.get("first_norm_sq") == n2(B[0]), (n2(B[0]), r.get("first_norm_sq")))
CHECKS = dict(p1_lid_cavity=p1, p2_double_pendulum=p2, p3_fdtd_slab=p3, p4_figure_eight=p4, p5_nlse_solitons=p5, p6_fput=p6,
              m1_graphene_tb=m1, m2_cahn_hilliard=m2, m3_triatomic_chain=m3, m4_cubic_elastic=m4, m5_lj_rdf=m5, m6_regular_solution=m6,
              c1_ecdh=c1, c2_shamir=c2, c3_reed_solomon=c3, c4_pollard_rho=c4, c5_paillier=c5, c6_lll=c6)
def verify_py(code, work, tid):
    checks = []
    bad = [m for m in BANNED if re.search(rf"^\s*(import|from)\s+{m}\b", code, re.M)]
    if tid.startswith("c"): chk(checks, "no third-party crypto / number-theory libraries imported", not bad, bad)
    rc, res, err = run_py(code, work, tid)
    chk(checks, f"script runs to completion (exit 0, <= {TIMEOUT[tid[0]]} s)", rc == 0, err.strip().splitlines()[-1][:150] if err.strip() else f"rc={rc}")
    chk(checks, "prints a parseable final 'RESULT: {json}' line", isinstance(res, dict))
    res = res if isinstance(res, dict) else {}
    try: CHECKS[tid](res, work, checks)
    except Exception as e: chk(checks, "task checks evaluated", False, f"{type(e).__name__}: {e}")
    if tid[0] in "pm": chk(checks, "figure.png saved (>= 200x150)", figure_ok(work))
    return checks
