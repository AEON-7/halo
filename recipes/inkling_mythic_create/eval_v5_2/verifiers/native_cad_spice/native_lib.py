"""Native-format verifiers + renderers for the 6 CAD/SPICE prompts (CadQuery `result` / raw ngspice netlist).  Runs under venv_showcase python."""
import os, re, json, math, subprocess, shutil, signal, resource, time, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.join(HERE, "venv_showcase", "bin", "python")
NGSPICE = "/home/box/.local/bin/ngspice"

# ------------------------------------------------------------------ text helpers
def blocks(text, langs):
    pat = r"```(?:%s)?[ \t]*\r?\n(.*?)```" % "|".join(langs)
    return re.findall(pat, text, re.S | re.I)
def _limits(mem_gb, cpu_s):
    def f():
        os.setsid(); resource.setrlimit(resource.RLIMIT_AS, (mem_gb << 30, mem_gb << 30)); resource.setrlimit(resource.RLIMIT_CPU, (cpu_s, cpu_s + 5))
        resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 30, 1 << 30))
    return f
def sandbox(cmd, cwd, timeout, env=None):
    env = env or {"PATH": os.path.dirname(PY) + ":/usr/bin:/bin:/home/box/.local/bin", "HOME": cwd, "OMP_NUM_THREADS": "2", "LANG": "C.UTF-8"}
    cmd = (["unshare", "-rn"] if shutil.which("unshare") else []) + cmd
    t0 = time.time()
    p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, preexec_fn=_limits(6, timeout * 2))
    try: so, se = p.communicate(timeout=timeout); to = False
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL); so, se = p.communicate(); to = True
    return dict(rc=p.returncode, timeout=to, secs=round(time.time() - t0, 1), stdout=so or "", stderr=se or "")

# ------------------------------------------------------------------ CAD
CAD_HARNESS = r'''
import json, sys, traceback
out = {"ok": False}
try:
    ns = {"__name__": "__main__"}
    exec(compile(open("solution.py").read(), "solution.py", "exec"), ns)
    import cadquery as cq
    if "result" not in ns: raise NameError("no variable named `result`")
    r = ns["result"]; out["has_result"] = True
    if isinstance(r, cq.Workplane):
        vals = r.vals()
        sh = vals[0] if len(vals) == 1 else cq.Compound.makeCompound([v for v in vals if hasattr(v, "wrapped")])
    elif isinstance(r, cq.Assembly): sh = r.toCompound()
    else: sh = r
    sol = sh.Solids()
    out.update(n_solids=len(sol), valid=bool(sh.isValid()), volume=float(sh.Volume()))
    bb = sh.BoundingBox(); out["bbox_min"] = [bb.xmin, bb.ymin, bb.zmin]; out["bbox_max"] = [bb.xmax, bb.ymax, bb.zmax]
    probes = json.load(open("probes.json")); res = []
    s0 = max(sol, key=lambda s: s.Volume()) if sol else sh
    for x, y, z, want in probes:
        try: got = bool(s0.isInside(cq.Vector(x, y, z), 1e-4))
        except Exception as e: got = None
        res.append([x, y, z, want, got])
    out["probes"] = res
    cq.exporters.export(cq.Workplane(obj=sh), "result.stl", tolerance=0.02, angularTolerance=0.1); out["ok"] = True
except Exception:
    out["error"] = traceback.format_exc()[-1500:]
json.dump(out, open("metrics.json", "w"))
'''
def cad_gold_volume(item):
    return item["params"].get("vol")

def verify_cad(item, final, work):
    P = item["params"]; checks = []
    def c(name, ok, value=None, target=None): checks.append(dict(name=name, ok=bool(ok), value=value, target=target))
    bl = blocks(final, ["python", "py"]); code = max(bl, key=len) if bl else None
    c("one python code block present", code is not None)
    ex = None; m = {}
    if code:
        open(os.path.join(work, "solution.py"), "w").write(code); open(os.path.join(work, "harness.py"), "w").write(CAD_HARNESS)
        json.dump([p for p in P["probes"]], open(os.path.join(work, "probes.json"), "w"))
        ex = sandbox([PY, "harness.py"], work, 180)
        try: m = json.load(open(os.path.join(work, "metrics.json")))
        except Exception: m = {}
        open(os.path.join(work, "exec.log"), "w").write(f"rc={ex['rc']} timeout={ex['timeout']} secs={ex['secs']}\n--stderr--\n{ex['stderr'][-3000:]}\n--metrics--\n{json.dumps(m)[:3000]}")
        c("code runs, `result` defined (CadQuery)", m.get("ok") and not ex["timeout"], (m.get("error") or "")[-200:] or f"{ex['secs']} s", "rc=0")
    if m.get("ok"):
        c("valid solid (isValid)", m["valid"]); c("single connected solid", m["n_solids"] == 1, f"{m['n_solids']} solids", "1")
        bb = [m["bbox_max"][i] - m["bbox_min"][i] for i in range(3)]
        c("bounding box size within +/-1.5 mm", all(abs(bb[i] - P["bbox"][i]) <= 1.5 for i in range(3)), [round(x, 2) for x in bb], P["bbox"])
        c("rests on Z=0 / correct position (bbox min +/-1.5 mm)", all(abs(m["bbox_min"][i] - P["bbox_min"][i]) <= 1.5 for i in range(3)), [round(x, 2) for x in m["bbox_min"]], P["bbox_min"])
        c("volume within +/-3 % of reference", abs(m["volume"] - P["vol"]) / P["vol"] <= 0.03, round(m["volume"], 1), round(P["vol"], 1))
        pr = m["probes"]; bad = [p for p in pr if p[4] != bool(p[3])]
        c("feature probes (holes/keyway/rib/solid points)", not bad, f"{len(pr) - len(bad)}/{len(pr)}", f"{len(pr)}/{len(pr)}")
    else:
        for nm in ("valid solid (isValid)", "single connected solid", "bounding box size within +/-1.5 mm", "rests on Z=0 / correct position (bbox min +/-1.5 mm)", "volume within +/-3 % of reference", "feature probes (holes/keyway/rib/solid points)"):
            c(nm, False, "no geometry")
    ok = all(x["ok"] for x in checks)
    return dict(pass_=ok, pass_core=ok, checks=checks, metrics=m, exec=None if ex is None else {k: ex[k] for k in ("rc", "timeout", "secs")}, stl=os.path.join(work, "result.stl") if m.get("ok") else None)

# ------------------------------------------------------------------ SPICE
CTRL_RE = re.compile(r"^\s*\.control\b.*?^\s*\.endc\b[^\n]*\n?", re.S | re.M | re.I)
DROP_RE = re.compile(r"^\s*\.(op|ac|tran|dc|noise|tf|four|meas\w*|print|plot|probe|save|end|option\w*|width|control|endc|run|write|temp)\b", re.I)
def spice_val(s):
    m = re.match(r"^\s*([-+]?[0-9]*\.?[0-9]+(?:e[-+]?[0-9]+)?)\s*(meg|mil|[tgkmunpfa])?", s.strip(), re.I)
    if not m: return None
    v = float(m.group(1)); sfx = (m.group(2) or "").lower()
    return v * {"t": 1e12, "g": 1e9, "meg": 1e6, "k": 1e3, "": 1, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15, "a": 1e-18, "mil": 25.4e-6}[sfx]
def strip_netlist(nl):
    body = CTRL_RE.sub("", nl)
    lines = [l for l in body.splitlines() if not DROP_RE.match(l)]
    return "\n".join(lines).strip() + "\n"
def _elem(nl, name):
    for l in nl.splitlines():
        t = l.split()
        if t and t[0].lower() == name.lower(): return t
    return None
def _val_of(nl, name, nth=-1):
    t = _elem(nl, name)
    if not t: return None
    for tok in t[1:]:
        if "=" in tok: continue
    cand = [x for x in t[1:] if "=" not in x]
    return spice_val(cand[nth]) if cand else None
def _model_param(nl, mname, par):
    for l in nl.splitlines():
        if re.match(r"^\s*\.model\s+" + re.escape(mname) + r"\b", l, re.I):
            m = re.search(par + r"\s*=\s*([^\s)]+)", l, re.I)
            if m: return spice_val(m.group(1))
    return None
def _kv(nl, name, key):
    t = _elem(nl, name)
    if not t: return None
    for tok in t:
        m = re.match(key + r"=(.*)", tok, re.I)
        if m: return spice_val(m.group(1))
def ng_run(netlist, work, name, timeout=60):
    fn = os.path.join(work, name + ".cir"); open(fn, "w").write(netlist)
    r = sandbox([NGSPICE, "-b", name + ".cir"], work, timeout)
    open(os.path.join(work, name + ".log"), "w").write(r["stdout"] + "\n--stderr--\n" + r["stderr"])
    return r
def parse_print(out, key):
    m = re.findall(r"^\s*" + re.escape(key) + r"\s*=\s*([-+0-9.eE]+)", out, re.M | re.I)
    return float(m[-1]) if m else None

ANALYSIS = {
 "nmos": ("op\nlet vd_h = v(d)\nlet id_h = @m1[id]\nprint vd_h id_h\nac lin 1 10k 10k\nlet gain_h = mag(v(out))/mag(v(in))\nprint gain_h\n", ["vd_h", "id_h", "gain_h"]),
 "bjt": ("op\nlet vce_h = v(col)-v(em)\nlet ic_h = @q1[ic]\nprint vce_h ic_h\nac lin 1 1k 1k\nlet av_h = mag(v(out))/mag(v(in))\nprint av_h\n", ["vce_h", "ic_h", "av_h"]),
 "sk": ("ac dec 400 50 500k\nwrdata sk_h.txt vdb(out)\n", []),
}
def verify_spice(item, final, work):
    kind = item["params"]["kind"]; checks = []
    def c(name, ok, value=None, target=None, core=True): checks.append(dict(name=name, ok=bool(ok), value=value, target=target, core=core))
    bl = blocks(final, ["spice", "ngspice", "cir", "sp", "spice3"]); nl = None
    cand = [b for b in bl if re.search(r"^\s*\.end\b", b, re.I | re.M)] or bl
    nl = max(cand, key=len) if cand else None
    c("one ```spice netlist block present", nl is not None)
    m = {}; own = None
    if nl:
        nlines = [l for l in nl.splitlines() if l.strip()]
        c("native format: .control ... .endc present", bool(re.search(r"^\s*\.control\b", nl, re.I | re.M) and re.search(r"^\s*\.endc\b", nl, re.I | re.M)))
        c("native format: closed by .end", bool(nlines) and nlines[-1].strip().lower() == ".end")
        own = ng_run(nl, work, "own")
        txt = own["stdout"] + "\n".join(l for l in own["stderr"].splitlines() if not re.search(r"code model|couldn't be loaded|\.cm\b", l))
        c("netlist runs in ngspice (rc 0, no Error)", own["rc"] == 0 and not own["timeout"] and not re.search(r"(?im)^\s*(error|fatal)|\berror:|\bfatal\b|no such vector|unknown subckt|could not find", txt), f"rc={own['rc']}", "clean run")
        base = strip_netlist(nl); ana, names = ANALYSIS[kind]
        hnl = base + ".control\n" + ana + ".endc\n.end\n"
        h = ng_run(hnl, work, "harness"); hout = h["stdout"]
        if kind in ("nmos", "bjt"):
            for k in names: m[k] = parse_print(hout, k)
        else:
            try:
                d = np.loadtxt(os.path.join(work, "sk_h.txt")); f, db = d[:, 0], d[:, 1]
                m["f"] = f.tolist(); m["db"] = db.tolist()
            except Exception: pass
        m["harness_rc"] = h["rc"]; m["own_stdout_tail"] = own["stdout"][-1500:]
        # component fidelity (the given parts must be kept)
        if kind == "nmos":
            fid = (abs((_val_of(base, "RD") or 0) - 4.7e3) < 1 and abs((_val_of(base, "RL") or 0) - 10e3) < 1 and abs((_kv(base, "M1", "w") or 0) - 200e-6) < 1e-9
                   and abs((_kv(base, "M1", "l") or 0) - 10e-6) < 1e-9 and abs((_model_param(base, "NMOD", "vto") or 0) - 1.0) < 1e-6 and abs((_model_param(base, "NMOD", "kp") or 0) - 50e-6) < 1e-9
                   and abs((_model_param(base, "NMOD", "lambda") or 0) - 0.02) < 1e-6)
            c("given parts kept (VDD, RD, RL, M1 W/L, model)", fid and "vdd" in base.lower())
            vd, idd, g = m.get("vd_h"), m.get("id_h"), m.get("gain_h")
            c("quiescent ID = 1.0 mA +/-15 %", idd is not None and abs(idd - 1e-3) <= 0.15e-3, None if idd is None else f"{idd*1e3:.3f} mA", "1.00 mA")
            c("drain node ~7.3 V (+/-0.8 V)", vd is not None and abs(vd - 7.3) <= 0.8, vd, "7.3 V")
            c("midband gain |Av| = 4.3 +/-0.6 @ 10 kHz", g is not None and abs(g - 4.3) <= 0.6, g, "4.3")
            tru = dict(vd=vd, gain=g); names2 = {"vd": "vd", "gain": "gain"}
        elif kind == "bjt":
            fid = (abs((_val_of(base, "RC") or 0) - 3.3e3) < 1 and abs((_val_of(base, "RL") or 0) - 10e3) < 1 and abs((_model_param(base, "QN", "bf") or 0) - 180) < 1e-6 and abs((_model_param(base, "QN", "is") or 0) - 2e-14) < 1e-18 and abs((_model_param(base, "QN", "vaf") or 0) - 90) < 1e-6)
            c("given parts kept (VCC, RC, RL, Q1 model)", fid and "vcc" in base.lower())
            v, ic, g = m.get("vce_h"), m.get("ic_h"), m.get("av_h")
            c("quiescent VCE = 6.0 V +/-0.6", v is not None and abs(v - 6.0) <= 0.6, v, "6.0 V")
            c("midband gain |Av| = 20 +/-3 @ 1 kHz", g is not None and abs(g - 20) <= 3, g, "20")
            c("transistor active (IC 0.5-5 mA)", ic is not None and 0.5e-3 <= ic <= 5e-3, ic, "0.5-5 mA")
            tru = dict(vce_q=v, av_mid=g)
        else:
            fid = (abs((_val_of(base, "R1") or 0) - 10e3) < 1 and abs((_val_of(base, "R2") or 0) - 10e3) < 1)
            e1 = _elem(base, "E1"); fid2 = bool(e1) and len(e1) >= 6 and e1[1].lower() == "out" and e1[3].lower() == "pos" and abs(spice_val(e1[5]) - 1) < 1e-9
            c("given parts kept (R1=R2=10k, E1 unity VCVS to out)", fid and fid2)
            tru = {}
            if "f" in m:
                f = np.array(m["f"]); db = np.array(m["db"]); pb = db[0]
                rel = db - pb; idx = np.where(rel <= -3.0)[0]
                fc = None
                if len(idx) and idx[0] > 0:
                    i = idx[0]; fc = float(10 ** np.interp(-3.0, [rel[i], rel[i - 1]], [math.log10(f[i]), math.log10(f[i - 1])]))
                g50 = float(np.interp(math.log10(5e4), np.log10(f), db)); pk = float(db.max())
                m.update(pb=float(pb), fc=fc, g50=g50, peak=pk); tru = dict(gain_db=float(pb), fc=fc)
                c("passband gain 0 dB +/-0.1", abs(pb) <= 0.1, round(pb, 3), "0 dB")
                c("-3 dB cutoff 5 kHz +/-4 %", fc is not None and abs(fc - 5e3) / 5e3 <= 0.04, None if fc is None else round(fc, 1), "5000 Hz")
                c("Butterworth: no peaking (<=0.3 dB)", pk - pb <= 0.3, round(pk - pb, 3), "<=0.3 dB")
                c("2nd-order roll-off: -40 dB +/-1.5 @ 50 kHz", abs(g50 - pb + 40) <= 1.5, round(g50 - pb, 2), "-40 dB")
            else:
                for nm in ("passband gain 0 dB +/-0.1", "-3 dB cutoff 5 kHz +/-4 %", "Butterworth: no peaking (<=0.3 dB)", "2nd-order roll-off: -40 dB +/-1.5 @ 50 kHz"): c(nm, False, "ac sweep failed")
        # printed-names / printed-values (strict, native 'print result' behaviour)
        want = {"nmos": ["vd", "gain"], "bjt": ["vce_q", "av_mid"], "sk": ["gain_db", "fc"]}[kind]
        pv = {k: parse_print(own["stdout"], k) for k in want}
        c("own run prints the requested quantities by name", all(v is not None for v in pv.values()), {k: v for k, v in pv.items()}, want, core=False)
        okv = True
        for k in want:
            t = tru.get(k); p = pv.get(k)
            if t is None or p is None: okv = False; continue
            if k in ("gain_db",): okv &= abs(p - t) <= 0.5
            else: okv &= abs(p - t) <= 0.15 * abs(t) + 1e-9
        c("printed values agree with independent re-analysis (+/-15 %)", okv, None, None, core=False)
        m.pop("f", None); m.pop("db", None)
    else:
        for nm in ("native format: .control ... .endc present", "native format: closed by .end", "netlist runs in ngspice (rc 0, no Error)", "given parts kept", "spec metric 1", "spec metric 2"): c(nm, False, "no netlist")
    core = all(x["ok"] for x in checks if x["core"])
    return dict(pass_=all(x["ok"] for x in checks), pass_core=core, checks=checks, metrics=m, netlist=nl)

# ------------------------------------------------------------------ renders
def render_cad(stl, png, title=""):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    from PIL import Image, ImageDraw, ImageFont
    rd = vtk.vtkSTLReader(); rd.SetFileName(stl); rd.Update()
    nm = vtk.vtkPolyDataNormals(); nm.SetInputConnection(rd.GetOutputPort()); nm.SetFeatureAngle(35); nm.SplittingOn()
    fe = vtk.vtkFeatureEdges(); fe.SetInputConnection(rd.GetOutputPort()); fe.BoundaryEdgesOff(); fe.NonManifoldEdgesOff(); fe.FeatureEdgesOn(); fe.SetFeatureAngle(40)
    def shot(az, el, parallel, size):
        ren = vtk.vtkRenderer(); ren.SetBackground(0.05, 0.04, 0.08); ren.SetBackground2(0.16, 0.12, 0.22); ren.GradientBackgroundOn()
        mp = vtk.vtkPolyDataMapper(); mp.SetInputConnection(nm.GetOutputPort()); mp.ScalarVisibilityOff()
        mp.SetResolveCoincidentTopologyToPolygonOffset()
        a = vtk.vtkActor(); a.SetMapper(mp); pr = a.GetProperty(); pr.SetColor(0.88, 0.70, 0.33); pr.SetSpecular(0.4); pr.SetSpecularPower(35); pr.SetDiffuse(0.85); pr.SetAmbient(0.14); ren.AddActor(a)
        em = vtk.vtkPolyDataMapper(); em.SetInputConnection(fe.GetOutputPort()); em.ScalarVisibilityOff(); ea = vtk.vtkActor(); ea.SetMapper(em); ea.GetProperty().SetColor(0.12, 0.09, 0.05); ea.GetProperty().SetLineWidth(1.4); ren.AddActor(ea)
        rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(ren); rw.SetSize(*size); rw.SetMultiSamples(8)
        lt = vtk.vtkLight(); lt.SetLightTypeToCameraLight(); lt.SetPosition(1, 1, 2); ren.AddLight(lt)
        cam = ren.GetActiveCamera(); ren.ResetCamera(); cam.SetViewUp(0, 0, 1)
        b = rd.GetOutput().GetBounds(); cx, cy, cz = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2; d = 4 * max(b[1] - b[0], b[3] - b[2], b[5] - b[4])
        az, el = math.radians(az), math.radians(el)
        cam.SetFocalPoint(cx, cy, cz); cam.SetPosition(cx + d * math.cos(el) * math.cos(az), cy + d * math.cos(el) * math.sin(az), cz + d * math.sin(el))
        if abs(el) > 1.5: cam.SetViewUp(0, 1, 0)
        cam.SetParallelProjection(bool(parallel)); ren.ResetCamera(); cam.Zoom(1.2 if not parallel else 1.1)
        rw.Render(); f = vtk.vtkWindowToImageFilter(); f.SetInput(rw); f.ReadFrontBufferOff(); f.Update(); im = f.GetOutput(); x, y, _ = im.GetDimensions()
        return Image.fromarray(np.flipud(vtk_to_numpy(im.GetPointData().GetScalars()).reshape(y, x, -1)[:, :, :3]).copy())
    big = shot(-50, 28, False, (1100, 880)); s1 = shot(-90, 0, True, (550, 430)); s2 = shot(0, 90, True, (550, 430)); s3 = shot(0, 0, True, (550, 430)) if False else shot(-90 + 90, 0, True, (550, 430))
    W = Image.new("RGB", (1100 + 550, 880), (13, 10, 20)); W.paste(big, (0, 0)); W.paste(s1, (1100, 0)); W.paste(s2, (1100, 440)); 
    d = ImageDraw.Draw(W)
    try: ft = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
    except Exception: ft = None
    for (x, y, t) in ((1110, 6, "front (ortho)"), (1110, 446, "top (ortho)"), (10, 6, "iso")): d.text((x, y), t, fill=(224, 179, 84), font=ft)
    W.save(png); return png

def render_spice(item, rec_metrics, nl, work, png):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    BG, GOLD = "#0d0a14", "#e0b354"
    kind = item["params"]["kind"]
    fig, ax = plt.subplots(1, 1, figsize=(9, 5.6), facecolor=BG); ax.set_facecolor("#16111f")
    for s in ax.spines.values(): s.set_color("#4a4060")
    ax.tick_params(colors="#c9c2d8"); ax.xaxis.label.set_color("#c9c2d8"); ax.yaxis.label.set_color("#c9c2d8"); ax.title.set_color(GOLD)
    if kind == "sk":
        d = np.loadtxt(os.path.join(work, "sk_h.txt")); ax.semilogx(d[:, 0], d[:, 1], color=GOLD, lw=2.2)
        ax.axvline(5e3, color="#7a6fa0", ls="--"); ax.axhline(-3, color="#7a6fa0", ls=":"); ax.set_xlabel("frequency (Hz)"); ax.set_ylabel("|Vout/Vin| (dB)"); ax.set_ylim(-80, 5)
        ax.set_title("Sallen-Key low-pass - harness re-simulation of the model's netlist"); ax.grid(alpha=.18)
        mm = rec_metrics; ax.text(0.02, 0.05, f"passband {mm.get('pb', float('nan')):+.2f} dB   fc {mm.get('fc') or float('nan'):.0f} Hz   @50k {mm.get('g50', float('nan')):.1f} dB", transform=ax.transAxes, color="#e8e2f4", fontsize=11)
    else:
        # frequency response around the midband for context (gain vs f), via harness ac sweep
        base = strip_netlist(nl); out = "out"
        hn = base + ".control\nac dec 50 10 10Meg\nwrdata bode_h.txt vdb(out)\n.endc\n.end\n"
        ng_run(hn, work, "bode")
        try:
            d = np.loadtxt(os.path.join(work, "bode_h.txt")); ax.semilogx(d[:, 0], d[:, 1], color=GOLD, lw=2.2)
        except Exception: pass
        f0 = 1e4 if kind == "nmos" else 1e3; ax.axvline(f0, color="#7a6fa0", ls="--")
        ax.set_xlabel("frequency (Hz)"); ax.set_ylabel("|Vout/Vin| (dB)"); ax.grid(alpha=.18)
        if kind == "nmos": ax.set_title("NMOS common-source amplifier - ac response (harness re-simulation)"); txt = f"ID {rec_metrics.get('id_h', float('nan'))*1e3:.3f} mA   VD {rec_metrics.get('vd_h', float('nan')):.2f} V   |Av|@10k {rec_metrics.get('gain_h', float('nan')):.2f}"
        else: ax.set_title("BJT common-emitter amplifier - ac response (harness re-simulation)"); txt = f"VCE {rec_metrics.get('vce_h', float('nan')):.2f} V   IC {rec_metrics.get('ic_h', float('nan'))*1e3:.2f} mA   |Av|@1k {rec_metrics.get('av_h', float('nan')):.1f}"
        ax.text(0.02, 0.05, txt, transform=ax.transAxes, color="#e8e2f4", fontsize=11)
    fig.tight_layout(); fig.savefig(png, dpi=140, facecolor=BG); plt.close(fig); return png
