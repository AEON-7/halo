"""verify_ext.py: deterministic verifiers for the HALO Capability Spotlight probe battery (extends lib/verify.py).
Same contract: verifier(outdir, params, answer_text) -> dict(pass, checks, metrics, check_frac). Never trusts model self-reports."""
import json, os, re, math
import numpy as np
from verify import V, fail, rel, npz, run_spice, _ac, _at, pcb_geom, pcb_drc, _json_tool, parse_json_answer

# ---------------- CAD with geometric probes ----------------
def _runs(flags):
    n = len(flags); f = np.asarray(flags, bool)
    return int(np.sum(f & ~np.roll(f, 1))) if f.any() and not f.all() else (0 if not f.any() else 0)
def cad2(outdir, p, ans):
    import trimesh
    v = V(); fp = os.path.join(outdir, p["stl"])
    if not v.c(f"{p['stl']} exists", os.path.exists(fp) and os.path.getsize(fp) > 200, os.path.exists(fp)): return v.out()
    try: m = trimesh.load(fp, force="mesh")
    except Exception as e: v.c("STL loads", False, str(e)[:100]); return v.out()
    if not v.c("non-empty mesh", len(m.faces) > 50, len(m.faces)): return v.out()
    bodies = m.split(only_watertight=False)
    v.c("single closed body (watertight)", len(bodies) == 1 and m.is_watertight, f"{len(bodies)} bodies, watertight={m.is_watertight}")
    if not m.is_watertight: return v.out()
    ext = m.extents; v.metrics["bbox_mm"] = [round(float(x), 2) for x in ext]
    v.c("bounding box matches spec", float(np.abs(ext - np.array(p["bbox"])).max()) <= p.get("bbox_tol", 0.6), [round(float(x), 2) for x in ext], f"{p['bbox']} +-{p.get('bbox_tol', 0.6)}")
    if "bmin" in p: v.c("positioned as specified (bbox minimum corner)", float(np.abs(m.bounds[0] - np.array(p["bmin"])).max()) <= p.get("bbox_tol", 0.6), [round(float(x), 2) for x in m.bounds[0]], p["bmin"])
    vol = abs(float(m.volume)); v.metrics["volume_mm3"] = vol
    v.c("volume within analytic range", p["vol"][0] <= vol <= p["vol"][1], round(vol), p["vol"])
    ins = np.array(p["inside"], float); out = np.array(p["outside"], float)
    ci = m.contains(ins); co = m.contains(out)
    v.c(f"feature probes: {len(ins)} points that must be solid", bool(ci.all()), f"{int(ci.sum())}/{len(ins)}")
    v.c(f"feature probes: {len(out)} points that must be empty (holes, slots, grooves, steps)", not bool(co.any()), f"{int((~co).sum())}/{len(out)}")
    v.metrics["probe_fail_solid"] = [ins[i].tolist() for i in np.where(~ci)[0]][:8]; v.metrics["probe_fail_empty"] = [out[i].tolist() for i in np.where(co)[0]][:8]
    for rg in p.get("rings", []):
        th = np.linspace(0, 2 * np.pi, 1440, endpoint=False); pts = np.stack([rg["r"] * np.cos(th), rg["r"] * np.sin(th), np.full_like(th, rg["z"])], 1)
        f = m.contains(pts); f = f if rg["kind"] == "solid" else ~f
        n = int(np.sum(f & ~np.roll(f, 1))) if not f.all() else 1
        v.c(f"{rg['name']}: count = {rg['n']}", n == rg["n"], n, rg["n"])
    return v.out()

REG_EXT = dict(cad2=cad2)

# ---------------- PCB with power-trace width rule ----------------
def pcb2(outdir, p, ans):
    v = V()
    try: b = json.load(open(os.path.join(outdir, "board.json")))
    except Exception as e: v.c("board.json valid", False, str(e)[:120]); return v.out()
    try: info = pcb_drc(b, p, v)
    except Exception as e: v.c("board.json follows schema", False, f"{type(e).__name__}: {str(e)[:120]}"); return v.out()
    if p.get("power_nets"):
        pn = set(p["power_nets"]); ws = [float(t["width_mm"]) for t in b.get("tracks", []) if str(t["net"]) in pn]
        v.c(f"power-net tracks ({'/'.join(sorted(pn))}) are >= {p['power_w']} mm wide", bool(ws) and min(ws) >= p["power_w"] - 1e-9, min(ws) if ws else None, f">= {p['power_w']}")
    return v.out({"drc": {"viol": [list(x[:3]) + [x[3]] for x in info["viol"]], "unconnected": info["unconnected"]}})
REG_EXT["pcb2"] = pcb2

# ---------------- SPICE ----------------
def _has_subckt_opamp(outdir):
    return re.search(r"(?im)^\s*x\w*\s.*\bopamp\b", open(os.path.join(outdir, "circuit.cir")).read()) is not None
def spice_preamp(outdir, p, ans):
    v = V()
    try: f, db = _ac(outdir, p["analysis"], v)
    except Exception as e: v.c("netlist simulates in ngspice", False, str(e)[:160]); return v.out()
    v.c("netlist simulates in ngspice", True)
    mid = _at(f, db, 1e4); g = 10 ** (mid / 20); v.metrics["gain_10k"] = g
    v.c("|gain| at 10 kHz in 150..260", 150 <= g <= 260, g, "150..260")
    lo = np.where((db < mid - 3) & (f < 1e4))[0]; hi = np.where((db < mid - 3) & (f > 1e4))[0]
    flo = float(f[lo[-1]]) if len(lo) else float(f[0]); fhi = float(f[hi[0]]) if len(hi) else float(f[-1])
    v.metrics.update(f_low=flo, f_high=fhi)
    v.c("low -3 dB corner <= 50 Hz", flo <= 50, flo); v.c("high -3 dB corner >= 500 kHz", fhi >= 5e5, fhi)
    for nm in ("c1", "c2"):
        try: A, _, _ = run_spice(os.path.join(outdir, "circuit.cir"), "op", [f"v({nm})"], outdir); vc = float(A[0, -1])
        except Exception: vc = float("nan")
        v.metrics[f"v_{nm}"] = vc; v.c(f"collector bias v({nm}) in 4..9 V (not clipped)", 4 <= vc <= 9, vc)
    src = open(os.path.join(outdir, "circuit.cir")).read()
    v.c("two 2N3904 transistors Q1, Q2", all(re.search(rf"(?im)^\s*{q}\s", src) for q in ("q1", "q2")) and len(re.findall(r"(?im)^\s*q\d+\s", src)) == 2)
    return v.out()
def spice_bp(outdir, p, ans):
    v = V()
    try: f, db = _ac(outdir, p["analysis"], v)
    except Exception as e: v.c("netlist simulates in ngspice", False, str(e)[:160]); return v.out()
    v.c("netlist simulates in ngspice", True)
    k = int(np.argmax(db)); f0 = float(f[k]); pk = 10 ** (db[k] / 20); v.metrics.update(f0=f0, peak_gain=pk)
    ii = np.where(db >= db[k] - 3)[0]; bw = float(f[ii[-1]] - f[ii[0]]) if len(ii) > 1 else 0.0; v.metrics["bw_3db"] = bw
    v.c("centre frequency 2 kHz +-5%", 1900 <= f0 <= 2100, f0); v.c("peak gain |H| = 2.0 +-12%", 1.76 <= pk <= 2.24, pk)
    v.c("-3 dB bandwidth 400 Hz +-20% (Q ~ 5)", 320 <= bw <= 480, bw)
    a1 = db[k] - _at(f, db, 200); a2 = db[k] - _at(f, db, 2e4); v.c(">= 25 dB below peak at 200 Hz", a1 >= 25, a1); v.c(">= 25 dB below peak at 20 kHz", a2 >= 25, a2)
    v.c("uses the supplied OPAMP macromodel (X... OPAMP)", _has_subckt_opamp(outdir))
    sp = os.path.join(outdir, "schematic.png"); ok = False
    if os.path.exists(sp):
        from PIL import Image
        im = np.asarray(Image.open(sp).convert("L")); ok = im.size > 10000 and 0.005 < (im < 128).mean() < 0.6
    v.c("schemdraw schematic.png rendered", ok)
    return v.out()
REG_EXT.update(spice_preamp=spice_preamp, spice_bp=spice_bp)

# ---------------- Physics / PDE / ODE ----------------
def beam(outdir, p, ans):
    from scipy.ndimage import map_coordinates
    v = V(); d = npz(outdir, "beam.npz", ["x", "y", "t_frames", "frames", "intensity"]); x, y, I, F = d["x"].astype(float), d["y"].astype(float), d["intensity"].astype(float), d["frames"]
    if not v.c("grid 401x401, intensity (401,401), 40-80 frames", len(x) == 401 and len(y) == 401 and I.shape == (401, 401) and F.ndim == 3 and F.shape[1:] == (401, 401) and 40 <= F.shape[0] <= 80, F.shape): return v.out()
    v.c("field finite and stable", bool(np.isfinite(F).all() and np.isfinite(I).all()) and np.abs(F).max() < 1e3, float(np.nanmax(np.abs(F))))
    if not np.isfinite(I).all() or I.max() <= 0: v.c("non-trivial intensity", False); return v.out()
    h = 0.005
    def arc(th, R=0.8):
        th = np.atleast_1d(np.radians(th)); return map_coordinates(I, [(R * np.sin(th) + 1) / h, (0.2 + R * np.cos(th)) / h], order=1)
    ths = np.arange(-40, 40.01, 0.5); a = arc(ths); pk = float(ths[int(np.argmax(a))]); amax = float(a.max()); v.metrics["beam_peak_deg"] = pk
    v.c("main lobe steered to +25 deg (within 4 deg)", abs(pk - 25) <= 4, pk, "25 +-4")
    mir = float(arc(-25)[0] / max(amax, 1e-30)); v.c("mirror direction (-25 deg) at least 8x weaker", mir < 0.125, mir)
    far = float(a[np.abs(ths - pk) > 15].max() / max(amax, 1e-30)); v.metrics["sidelobe_ratio"] = far; v.c("sidelobes more than 15 deg away < 0.35 of main lobe", far < 0.35, far)
    v.c("energy radiated forward (intensity at x=1.0 on beam axis >> upstream-behind array)", float(I[:, 5:30].mean()) < float(I[:, 160:260].max()), None)
    return v.out()
def _gs_ref(steps=4000, every=100):
    n = 128; u = np.ones((n, n)); vv = np.zeros((n, n)); u[54:74, 54:74] = 0.5; vv[54:74, 54:74] = 0.25; Du, Dv, Fc, k = 0.16, 0.08, 0.0367, 0.0649
    lap = lambda a: np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1) - 4 * a; fr = []
    for s in range(1, steps + 1):
        uvv = u * vv * vv; u, vv = u + Du * lap(u) - uvv + Fc * (1 - u), vv + Dv * lap(vv) + uvv - (Fc + k) * vv
        if s % every == 0: fr.append(vv.copy())
    return u, vv, np.array(fr)
def grayscott(outdir, p, ans):
    v = V(); d = npz(outdir, "gs.npz", ["u", "v", "v_frames"])
    if not v.c("shapes u,v (128,128), v_frames (40,128,128)", d["u"].shape == (128, 128) and d["v"].shape == (128, 128) and d["v_frames"].shape == (40, 128, 128), [d["u"].shape, d["v_frames"].shape]): return v.out()
    ur, vr, fr = _gs_ref()
    eu, ev = float(np.abs(d["u"] - ur).max()), float(np.abs(d["v"] - vr).max()); ef = float(np.abs(d["v_frames"].astype(float) - fr).max())
    v.metrics.update(max_err_u=eu, max_err_v=ev, max_err_frames=ef)
    v.c("final u matches reference integrator (max err < 1e-4)", eu < 1e-4, eu); v.c("final v matches reference integrator (max err < 1e-4)", ev < 1e-4, ev)
    v.c("all 40 saved v-frames match (step 100..4000, max err < 1e-4)", ef < 1e-4, ef)
    v.c("pattern actually developed (std of v > 0.05)", float(d["v"].std()) > 0.05, float(d["v"].std()))
    return v.out()
def _kin(t):
    from scipy.integrate import solve_ivp
    k = dict(k1f=2.0, k1r=1.0, k1c=0.5, k2f=3.0, k2r=0.5, k2c=0.8)
    def rhs(_, y):
        S, E1, C1, I, E2, C2, P = y; r1 = k["k1f"] * E1 * S - k["k1r"] * C1; r2 = k["k1c"] * C1; r3 = k["k2f"] * E2 * I - k["k2r"] * C2; r4 = k["k2c"] * C2
        return [-r1, -r1 + r2, r1 - r2, r2 - r3, -r3 + r4, r3 - r4, r4]
    s = solve_ivp(rhs, (0, 60), [10, 1, 0, 0, 0.5, 0, 0], t_eval=t, method="Radau", rtol=1e-10, atol=1e-13); return s.y.T
def kinetics(outdir, p, ans):
    v = V(); d = npz(outdir, "kinetics.npz", ["t", "y"]); t, y = d["t"].astype(float), d["y"].astype(float)
    if not v.c("t (241,) and y (241,7)", t.shape == (241,) and y.shape == (241, 7), [t.shape, y.shape]): return v.out()
    v.c("t = linspace(0, 60, 241)", float(np.abs(t - np.linspace(0, 60, 241)).max()) < 1e-9)
    ref = _kin(np.linspace(0, 60, 241)); e = float(np.abs(y - ref).max()); v.metrics["max_err_vs_reference"] = e
    v.c("all 7 species match reference ODE solution (max err < 1e-4)", e < 1e-4, e)
    v.c("mass balance: S+C1+I+C2+P = 10", float(np.abs(y[:, [0, 2, 3, 5, 6]].sum(1) - 10).max()) < 1e-5); v.c("enzyme balance: E1+C1 = 1 and E2+C2 = 0.5", float(max(np.abs(y[:, 1] + y[:, 2] - 1).max(), np.abs(y[:, 4] + y[:, 5] - 0.5).max())) < 1e-5)
    v.c("intermediate I peaks then declines; P rises monotonically to > 8", float(y[:, 3].max()) > y[-1, 3] and bool(np.all(np.diff(y[:, 6]) > -1e-9)) and y[-1, 6] > 8, [float(y[:, 3].max()), float(y[-1, 6])])
    return v.out()
REG_EXT.update(beam=beam, grayscott=grayscott, kinetics=kinetics)

# ---------------- Chemistry / materials ----------------
LIB = [("moclobemide", "Clc1ccc(cc1)C(=O)NCCN1CCOCC1"), ("procainamide", "CCN(CC)CCNC(=O)c1ccc(N)cc1"), ("metoclopramide", "CCN(CC)CCNC(=O)c1cc(Cl)c(N)cc1OC"),
       ("sulpiride", "CCN1CCCC1CNC(=O)c1cc(ccc1OC)S(N)(=O)=O"), ("imatinib", "Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc1nccc(n1)-c1cccnc1"), ("benzanilide", "O=C(Nc1ccccc1)c1ccccc1"),
       ("ibuprofen", "CC(C)Cc1ccc(cc1)C(C)C(=O)O"), ("aspirin", "CC(=O)Oc1ccccc1C(=O)O"), ("caffeine", "Cn1cnc2c1c(=O)n(C)c(=O)n2C"), ("paracetamol", "CC(=O)Nc1ccc(O)cc1"),
       ("propranolol", "CC(C)NCC(O)COc1cccc2ccccc12"), ("itopride", "CN(C)CCOc1ccc(CNC(=O)c2ccc(OC)c(OC)c2)cc1"), ("sildenafil", "CCCc1nn(C)c2c1nc([nH]c2=O)-c1cc(ccc1OCC)S(=O)(=O)N1CCN(C)CC1"),
       ("N-benzylbenzamide", "O=C(NCc1ccccc1)c1ccccc1"), ("tiapride", "CCN(CC)CCNC(=O)c1cc(ccc1OC)S(C)(=O)=O"), ("lorcainide-like diamide", "CC(C)N(C(=O)c1ccc(Cl)cc1)C(c1ccccc1)C(=O)NC1CCCCC1"),
       ("rimonabant", "Cc1c(C(=O)NN2CCCCC2)nn(c1-c1ccc(Cl)cc1)-c1ccc(Cl)cc1Cl"), ("salicylamide", "NC(=O)c1ccccc1O"), ("metformin", "CN(C)C(=N)NC(N)=N")]
def rdkit_lib_ref():
    from rdkit import Chem
    from rdkit.Chem import Descriptors, Crippen, Lipinski, rdMolDescriptors
    sc = Chem.MolFromSmarts("c[CX3](=O)[NX3]"); out = {}
    for nm, smi in LIB:
        m = Chem.MolFromSmiles(smi)
        if not m.HasSubstructMatch(sc): continue
        d = dict(mw=Descriptors.MolWt(m), logp=Crippen.MolLogP(m), hbd=Lipinski.NumHDonors(m), hba=Lipinski.NumHAcceptors(m), tpsa=rdMolDescriptors.CalcTPSA(m), rotb=Lipinski.NumRotatableBonds(m))
        if d["mw"] <= 450 and d["logp"] <= 4.5 and d["hbd"] <= 3 and d["hba"] <= 8 and d["tpsa"] <= 110 and d["rotb"] <= 8: out[nm] = d
    return out
def rdkit_lib(outdir, p, ans):
    v = V(); hp = os.path.join(outdir, "hits.json")
    try: H = json.load(open(hp))
    except Exception as e: v.c("hits.json valid JSON", False, str(e)[:100]); return v.out()
    ref = rdkit_lib_ref(); v.metrics["expected_hits"] = sorted(ref)
    if not v.c("hits.json is a list of objects with name, smiles, mw, logp, hbd, hba, tpsa, rotb", isinstance(H, list) and all(isinstance(h, dict) and {"name", "smiles", "mw", "logp", "hbd", "hba", "tpsa", "rotb"} <= set(h) for h in H), type(H).__name__): return v.out()
    names = [h["name"] for h in H]; v.metrics["got_hits"] = names
    v.c("exact set of passing molecules (benzoyl-amide scaffold + MW/logP/HBD/HBA/TPSA/RotB limits)", set(names) == set(ref) and len(names) == len(set(names)), f"{len(set(names) & set(ref))}/{len(ref)} correct, {len(set(names) - set(ref))} extra")
    ok = True
    for h in H:
        r = ref.get(h["name"])
        if r is None: continue
        try: ok &= abs(h["mw"] - r["mw"]) < 0.05 and abs(h["logp"] - r["logp"]) < 0.02 and h["hbd"] == r["hbd"] and h["hba"] == r["hba"] and abs(h["tpsa"] - r["tpsa"]) < 0.05 and h["rotb"] == r["rotb"]
        except Exception: ok = False
    v.c("descriptor values match RDKit (MolWt, Crippen logP, HBD, HBA, TPSA, rotatable bonds)", ok and bool(H))
    v.c("sorted by logP ascending", [h["logp"] for h in H] == sorted(h["logp"] for h in H) and bool(H))
    try:
        from PIL import Image
        im = Image.open(os.path.join(outdir, "grid.png")).convert("L"); a = np.asarray(im); gok = im.width >= 400 and im.height >= 300 and (a < 200).mean() > 0.005
    except Exception: gok = False
    v.c("grid.png is a real image of the molecules", gok)
    return v.out()
def _xrd_ref():
    lam = 1.5406; out = {}
    crystals = {"Fe": (2.8665, [(0, 0, 0), (.5, .5, .5)]), "Cu": (3.6149, [(0, 0, 0), (0, .5, .5), (.5, 0, .5), (.5, .5, 0)]),
                "Si": (5.4309, [(0, 0, 0), (0, .5, .5), (.5, 0, .5), (.5, .5, 0), (.25, .25, .25), (.25, .75, .75), (.75, .25, .75), (.75, .75, .25)])}
    for nm, (a, basis) in crystals.items():
        agg = {}
        R = 14
        for h in range(-R, R + 1):
            for k in range(-R, R + 1):
                for l in range(-R, R + 1):
                    N = h * h + k * k + l * l
                    if N == 0: continue
                    d = a / math.sqrt(N); s = lam / (2 * d)
                    if s >= 1: continue
                    tt = 2 * math.degrees(math.asin(s))
                    if not (20 <= tt <= 120): continue
                    F = sum(np.exp(2j * np.pi * (h * x + k * y + l * z)) for x, y, z in basis); I = abs(F) ** 2
                    if I < 1e-6: continue
                    th = math.radians(tt / 2); LP = (1 + math.cos(2 * th) ** 2) / (math.sin(th) ** 2 * math.cos(th))
                    agg.setdefault(N, [tt, d, 0.0])[2] += I * LP
        mx = max(v[2] for v in agg.values()); out[nm] = [dict(N=N, two_theta=v[0], d=v[1], rel=100 * v[2] / mx) for N, v in sorted(agg.items())]
    return out
def xrd(outdir, p, ans):
    v = V()
    try: J = json.load(open(os.path.join(outdir, "xrd.json")))
    except Exception as e: v.c("xrd.json valid JSON", False, str(e)[:100]); return v.out()
    ref = _xrd_ref()
    for nm in ("Fe", "Cu", "Si"):
        try:
            got = {int(q["N"]): q for q in J[nm]}; r = {q["N"]: q for q in ref[nm]}
            v.c(f"{nm}: allowed reflections are exactly N = {sorted(r)} (systematic absences)", set(got) == set(r), sorted(got))
            ok = all(N in got and abs(float(got[N]["two_theta"]) - r[N]["two_theta"]) <= 0.02 and abs(float(got[N]["d"]) - r[N]["d"]) <= 0.001 for N in r)
            v.c(f"{nm}: 2theta and d-spacing match Bragg's law (+-0.02 deg)", ok)
            ok = all(N in got and abs(float(got[N]["rel_intensity"]) - r[N]["rel"]) <= max(0.02 * r[N]["rel"], 0.3) for N in r)
            v.c(f"{nm}: relative intensities match multiplicity x |F|^2 x LP (+-2%)", ok, {N: round(float(got[N]["rel_intensity"]), 1) for N in list(r)[:4] if N in got})
        except Exception as e:
            v.c(f"{nm} entry well-formed", False, f"{type(e).__name__}: {str(e)[:80]}")
    return v.out()
REG_EXT.update(rdkit_lib=rdkit_lib, xrd=xrd)

# ---------------- bare-JSON tools & math ----------------
def _bare(ans, v, name):
    s = ans.strip(); v.metrics["fenced"] = s.startswith("```")
    try: j = json.loads(s)
    except Exception: v.c("bare JSON (parses with json.loads: no fences, no prose)", False, s[:60]); return None
    v.c("bare JSON (parses with json.loads: no fences, no prose)", True)
    if not v.c("calls the right tool with an arguments object", isinstance(j, dict) and j.get("name") == name and isinstance(j.get("arguments"), dict), j.get("name") if isinstance(j, dict) else None): return None
    return j["arguments"]
def _near(a, b, tol=0.005): return isinstance(a, (int, float)) and not isinstance(a, bool) and abs(a - b) <= tol * max(abs(b), 1e-12)
def json_batch(outdir, p, ans):
    v = V(); a = _bare(ans, v, "dispatch_batch")
    if a is None: return v.out()
    v.c("mission_id and issued_on", a.get("mission_id") == "ARACHNID-N1-D14" and a.get("issued_on") == "2026-12-11", [a.get("mission_id"), a.get("issued_on")])
    cmds = a.get("commands")
    if not v.c("7 commands, seq 1..7 in order", isinstance(cmds, list) and [c.get("seq") for c in cmds if isinstance(c, dict)] == list(range(1, 8)), len(cmds) if isinstance(cmds, list) else None): return v.out()
    exp = [("leg_3", "set_torque_limit", "torque_Nm", 85 * 1.3558179483), ("leg_3", "set_pressure", "pressure_kPa", 2400 * 6.8947572932), ("actuator_bay", "set_temperature", "temperature_K", (104 - 32) / 1.8 + 273.15),
           ("sampling_auger", "set_feed_rate", "speed_mm_s", 18 * 25.4 / 60), ("sequencer", "wait", "duration_s", 4800), ("mast", "rotate", "angle_rad", math.radians(135))]
    for i, (tg, ac, key, val) in enumerate(exp):
        c = cmds[i]; pr = c.get("params") if isinstance(c.get("params"), dict) else {}
        v.c(f"cmd {i+1}: target={tg}, action={ac}, params.{key} = {val:.5g} (SI-converted)", c.get("target") == tg and c.get("action") == ac and set(pr) == {key} and _near(pr.get(key), val), [c.get("target"), c.get("action"), pr])
    c = cmds[6]; pr = c.get("params") if isinstance(c.get("params"), dict) else {}
    v.c("cmd 7: mission / schedule_calibration / due = 2026-12-15 (next Tuesday)", c.get("target") == "mission" and c.get("action") == "schedule_calibration" and pr == {"due": "2026-12-15"}, [c.get("target"), c.get("action"), pr])
    return v.out()
def json_lab(outdir, p, ans):
    v = V(); a = _bare(ans, v, "plan_workflow")
    if a is None: return v.out()
    st = a.get("steps")
    if not v.c("4 steps, step numbers 1..4", isinstance(st, list) and [s.get("step") for s in st if isinstance(s, dict)] == [1, 2, 3, 4], len(st) if isinstance(st, list) else None): return v.out()
    s1, s2, s3, s4 = st
    v.c("step 1 weigh: mass_g = 3.9746 (250.0 mL x 0.1500 M x 105.988 g/mol)", s1.get("op") == "weigh" and _near(s1.get("mass_g"), 3.97455), s1)
    v.c("step 2 dilute: 25.00 -> 100.0 mL gives 0.03750 M", s2.get("op") == "dilute" and _near(s2.get("final_conc_M"), 0.0375) and _near(s2.get("stock_volume_mL"), 25.0) and _near(s2.get("final_volume_mL"), 100.0), s2)
    v.c("step 3 titrate: 20.00 mL aliquot needs 15.00 mL of 0.1000 M HCl (1 : 2 stoichiometry), 1.500e-3 mol HCl", s3.get("op") == "titrate" and _near(s3.get("equiv_volume_mL"), 15.0) and _near(s3.get("moles_HCl"), 1.5e-3), s3)
    v.c("step 4 synthesis: limiting reagent salicylic_acid, theoretical 6.522 g aspirin, yield 79.7 %", s4.get("op") == "report" and s4.get("limiting_reagent") == "salicylic_acid" and _near(s4.get("theoretical_g"), 6.5216, 0.005) and _near(s4.get("percent_yield"), 79.73, 0.005), s4)
    return v.out()
def math_exact(outdir, p, ans):
    import sympy as sp
    v = V()
    try: J = json.load(open(os.path.join(outdir, "answers.json")))
    except Exception as e: v.c("answers.json valid JSON", False, str(e)[:100]); return v.out()
    truth = {"A": sp.pi ** 2 / 3 - 3, "B": sp.pi * sp.log(2) / 8, "C": sp.pi * sp.log(2) / 2, "D": sp.Rational(1, 30)}
    for k, t in truth.items():
        try:
            e = sp.sympify(J[k]["exact"], locals={"pi": sp.pi, "log": sp.log, "ln": sp.log, "E": sp.E}); ok_e = abs(float(sp.N(e - t, 40))) < 1e-15 and not e.has(sp.Integral, sp.Sum)
            ok_d = abs(float(J[k]["decimal"]) - float(sp.N(t, 20))) < 1e-9
            v.c(f"{k}: exact closed form = {t} and decimal agrees to 1e-9", ok_e and ok_d, [str(J[k]["exact"])[:40], J[k]["decimal"]])
        except Exception as ex: v.c(f"{k}: present and parseable", False, f"{type(ex).__name__}: {str(ex)[:60]}")
    return v.out()
REG_EXT.update(json_batch=json_batch, json_lab=json_lab, math_exact=math_exact)

import verify as _v; _v.REG.update(REG_EXT)
