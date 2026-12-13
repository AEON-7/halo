"""Pre-committed strict 3D-printable STL verifier for the 32 CAD parts (runs under venv_showcase python)."""
import os, re, json, math, subprocess, shutil, signal, resource, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.join(HERE, "venv_showcase", "bin", "python")
TIMEOUT = 30
BBOX_TOL = lambda d: max(1.0, 0.03 * abs(d))      # +/- max(1.0 mm, 3 %)
VOL_TOL = 0.15                                   # +/- 15 % of gold volume
def blocks(text):
    return re.findall(r"```(?:python|py|Python)?[ \t]*\r?\n(.*?)```", text, re.S)
def _limits(mem_gb, cpu_s):
    def f():
        os.setsid(); resource.setrlimit(resource.RLIMIT_AS, (mem_gb << 30, mem_gb << 30)); resource.setrlimit(resource.RLIMIT_CPU, (cpu_s, cpu_s + 5))
        resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 30, 1 << 30))
    return f
def sandbox(cmd, cwd, timeout):
    env = {"PATH": os.path.dirname(PY) + ":/usr/bin:/bin", "HOME": cwd, "OMP_NUM_THREADS": "2", "LANG": "C.UTF-8", "MPLBACKEND": "Agg"}
    cmd = (["unshare", "-rn"] if shutil.which("unshare") else []) + cmd
    t0 = time.time()
    p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, preexec_fn=_limits(6, timeout * 2))
    try: so, se = p.communicate(timeout=timeout); to = False
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL); so, se = p.communicate(); to = True
    return dict(rc=p.returncode, timeout=to, secs=round(time.time() - t0, 1), stdout=so or "", stderr=se or "")
HARNESS = r'''
import json, traceback
out = {"ok": False}
try:
    ns = {"__name__": "__main__"}
    exec(compile(open("solution.py").read(), "solution.py", "exec"), ns)
    import cadquery as cq
    if "result" not in ns: raise NameError("no variable named `result`")
    r = ns["result"]
    if isinstance(r, cq.Workplane):
        vals = [v for v in r.vals() if isinstance(v, cq.Shape)]
        if not vals: raise ValueError("`result` Workplane holds no shape")
        sh = vals[0] if len(vals) == 1 else cq.Compound.makeCompound(vals)
    elif isinstance(r, cq.Shape): sh = r
    else: raise TypeError("`result` is %s, not cq.Workplane / cq.Shape" % type(r).__name__)
    sol = sh.Solids()
    out.update(n_solids=len(sol), valid=bool(sh.isValid()), volume=float(sh.Volume()))
    bb = sh.BoundingBox(); out["bbox_min"] = [bb.xmin, bb.ymin, bb.zmin]; out["bbox_max"] = [bb.xmax, bb.ymax, bb.zmax]
    s0 = max(sol, key=lambda s: s.Volume()) if sol else sh
    res = []
    for x, y, z, want in json.load(open("probes.json")):
        try: got = bool(s0.isInside(cq.Vector(x, y, z), 1e-4))
        except Exception: got = None
        res.append([x, y, z, want, got])
    out["probes"] = res
    cq.exporters.export(cq.Workplane(obj=sh), "result.stl", tolerance=0.02, angularTolerance=0.1)
    import trimesh
    m = trimesh.load("result.stl", force="mesh"); m.merge_vertices(digits_vertex=5); m.update_faces(m.nondegenerate_faces())   # weld tessellator near-duplicates (<1e-5 mm)
    out["stl_watertight"] = bool(m.is_watertight); out["stl_winding"] = bool(m.is_winding_consistent); out["stl_volume"] = float(m.volume); out["stl_faces"] = int(len(m.faces))
    out["ok"] = True
except Exception:
    out["error"] = traceback.format_exc()[-1500:]
json.dump(out, open("metrics.json", "w"))
'''
NAMES = ["one python code block present", "runs in <=30 s and defines `result` (Workplane/Shape)", "single solid", "valid B-rep (isValid)", "positive volume",
         "STL exports watertight + manifold (trimesh)", "bounding box dx,dy,dz within max(1 mm, 3 %)", "placement: bbox min corner within max(1 mm, 3 %)",
         "volume within +/-15 % of gold", "feature probes (holes / slots / pockets / fins / solid points)"]
def verify(item, final, work):
    P = item["params"]; checks = []
    def c(name, ok, value=None, target=None): checks.append(dict(name=name, ok=bool(ok), value=value, target=target))
    bl = blocks(final); code = max(bl, key=len) if bl else None
    c(NAMES[0], code is not None)
    m = {}; ex = None
    if code:
        open(os.path.join(work, "solution.py"), "w").write(code); open(os.path.join(work, "harness.py"), "w").write(HARNESS)
        json.dump(P["probes"], open(os.path.join(work, "probes.json"), "w"))
        ex = sandbox([PY, "harness.py"], work, TIMEOUT)
        try: m = json.load(open(os.path.join(work, "metrics.json")))
        except Exception: m = {}
        err = (m.get("error") or "").strip().splitlines()
        open(os.path.join(work, "exec.log"), "w").write(f"rc={ex['rc']} timeout={ex['timeout']} secs={ex['secs']}\n--stdout--\n{ex['stdout'][-3000:]}\n--stderr--\n{ex['stderr'][-3000:]}\n--harness error--\n{m.get('error','')}\n")
        c(NAMES[1], m.get("ok") and not ex["timeout"], ("timeout" if ex["timeout"] else (err[-1][:160] if err else f"{ex['secs']} s")), "rc=0")
    if m.get("ok"):
        c(NAMES[2], m["n_solids"] == 1, f"{m['n_solids']} solids", "1")
        c(NAMES[3], m["valid"]); c(NAMES[4], m["volume"] > 0, round(m["volume"], 1))
        c(NAMES[5], m["stl_watertight"] and m["stl_winding"] and m["stl_volume"] > 0, f"watertight={m['stl_watertight']} winding={m['stl_winding']}")
        bb = [m["bbox_max"][i] - m["bbox_min"][i] for i in range(3)]
        c(NAMES[6], all(abs(bb[i] - P["bbox"][i]) <= BBOX_TOL(P["bbox"][i]) for i in range(3)), [round(x, 2) for x in bb], P["bbox"])
        c(NAMES[7], all(abs(m["bbox_min"][i] - P["bbox_min"][i]) <= BBOX_TOL(P["bbox"][i]) for i in range(3)), [round(x, 2) for x in m["bbox_min"]], P["bbox_min"])
        c(NAMES[8], abs(m["volume"] - P["vol"]) / P["vol"] <= VOL_TOL, round(m["volume"], 1), round(P["vol"], 1))
        pr = m["probes"]; bad = [p for p in pr if p[4] != bool(p[3])]
        c(NAMES[9], not bad, f"{len(pr) - len(bad)}/{len(pr)}" + (f" wrong at {[(p[0], p[1], p[2]) for p in bad][:3]}" if bad else ""), f"{len(pr)}/{len(pr)}")
    else:
        for nm in NAMES[2:]: c(nm, False, "no geometry")
    return dict(pass_=all(x["ok"] for x in checks), checks=checks, metrics={k: v for k, v in m.items() if k != "probes"}, exec=None if ex is None else {k: ex[k] for k in ("rc", "timeout", "secs")},
                stl=os.path.join(work, "result.stl") if m.get("ok") and os.path.exists(os.path.join(work, "result.stl")) else None)

def render(stl, png, big=(1100, 880), small=(550, 440), label=True):
    import vtk
    from vtk.util.numpy_support import vtk_to_numpy
    from PIL import Image, ImageDraw, ImageFont
    rd = vtk.vtkSTLReader(); rd.SetFileName(stl); rd.Update()
    nm = vtk.vtkPolyDataNormals(); nm.SetInputConnection(rd.GetOutputPort()); nm.SetFeatureAngle(35); nm.SplittingOn()
    fe = vtk.vtkFeatureEdges(); fe.SetInputConnection(rd.GetOutputPort()); fe.BoundaryEdgesOff(); fe.NonManifoldEdgesOff(); fe.FeatureEdgesOn(); fe.SetFeatureAngle(40)
    def shot(az, el, parallel, size):
        ren = vtk.vtkRenderer(); ren.SetBackground(0.05, 0.04, 0.08); ren.SetBackground2(0.16, 0.12, 0.22); ren.GradientBackgroundOn()
        mp = vtk.vtkPolyDataMapper(); mp.SetInputConnection(nm.GetOutputPort()); mp.ScalarVisibilityOff()
        a = vtk.vtkActor(); a.SetMapper(mp); pr = a.GetProperty(); pr.SetColor(0.88, 0.70, 0.33); pr.SetSpecular(0.4); pr.SetSpecularPower(35); pr.SetDiffuse(0.85); pr.SetAmbient(0.16); ren.AddActor(a)
        em = vtk.vtkPolyDataMapper(); em.SetInputConnection(fe.GetOutputPort()); em.ScalarVisibilityOff(); ea = vtk.vtkActor(); ea.SetMapper(em); ea.GetProperty().SetColor(0.12, 0.09, 0.05); ea.GetProperty().SetLineWidth(1.4); ren.AddActor(ea)
        rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(ren); rw.SetSize(*size); rw.SetMultiSamples(8)
        for pos in ((1, -1, 2), (-1, 1, 0.5)):
            lt = vtk.vtkLight(); lt.SetLightTypeToCameraLight(); lt.SetPosition(*pos); lt.SetIntensity(0.8 if pos[2] > 1 else 0.35); ren.AddLight(lt)
        cam = ren.GetActiveCamera(); b = rd.GetOutput().GetBounds(); cx, cy, cz = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2; d = 4 * max(b[1] - b[0], b[3] - b[2], b[5] - b[4])
        a_, e_ = math.radians(az), math.radians(el)
        cam.SetFocalPoint(cx, cy, cz); cam.SetPosition(cx + d * math.cos(e_) * math.cos(a_), cy + d * math.cos(e_) * math.sin(a_), cz + d * math.sin(e_))
        cam.SetViewUp(0, 1, 0) if el > 85 else cam.SetViewUp(0, 0, 1)
        cam.SetParallelProjection(bool(parallel)); ren.ResetCamera(); cam.Zoom(1.15 if not parallel else 1.05)
        rw.Render(); f = vtk.vtkWindowToImageFilter(); f.SetInput(rw); f.ReadFrontBufferOff(); f.Update(); im = f.GetOutput(); x, y, _ = im.GetDimensions()
        return Image.fromarray(np.flipud(vtk_to_numpy(im.GetPointData().GetScalars()).reshape(y, x, -1)[:, :, :3]).copy())
    W = Image.new("RGB", (big[0] + small[0], big[1]), (13, 10, 20))
    W.paste(shot(-55, 30, False, big), (0, 0)); W.paste(shot(-90, 0, True, small), (big[0], 0)); W.paste(shot(0, 90, True, small), (big[0], big[1] // 2))
    if label:
        d = ImageDraw.Draw(W); ft = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20)
        for (x, y, t) in ((big[0] + 10, 6, "front (ortho)"), (big[0] + 10, big[1] // 2 + 6, "top (ortho)"), (10, 6, "iso")): d.text((x, y), t, fill=(224, 179, 84), font=ft)
    W.save(png); return png
