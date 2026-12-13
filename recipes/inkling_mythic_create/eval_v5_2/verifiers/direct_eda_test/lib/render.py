"""render.py: uniform, harness-side renderers (identical styling for stock and ours, so visuals differ only by what the model computed/built).
render(item, outdir, verdict) -> list of produced files (render.png [+ render.mp4])."""
import os, json, math, textwrap
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
BG = "#0d0a14"; FG = "#e8e3f0"; GOLD = "#e0b354"; MAG = "#d44f9c"; CYAN = "#4fc3d4"
W, H, DPI = 9.6, 7.2, 100
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "axes.edgecolor": "#55506a", "axes.labelcolor": FG, "xtick.color": FG, "ytick.color": FG, "text.color": FG, "font.size": 11})

def _writer(path, fps):
    import imageio.v2 as iio
    return iio.get_writer(path, fps=fps, codec="libx264", quality=7, macro_block_size=8, ffmpeg_log_level="error", output_params=["-pix_fmt", "yuv420p"])
def _grab(fig):
    fig.canvas.draw(); return np.asarray(fig.canvas.buffer_rgba())[:, :, :3].copy()
def animate(path, fig, update, n, fps=20, png=None, png_frame=-1):
    w = _writer(path, fps); last = None
    for k in range(n):
        update(k); fr = _grab(fig); w.append_data(fr)
        if png and (k == (png_frame % n)): from PIL import Image; Image.fromarray(fr).save(png)
    w.close(); plt.close(fig)

# ---------------- CAD (VTK offscreen) ----------------
def cad(outdir, p, verdict):
    import vtk
    files = [p["stl"]] + ([p["stl2"]] if p.get("stl2") else []); cols = [(0.88, 0.70, 0.33), (0.83, 0.31, 0.61), (0.31, 0.76, 0.83), (0.55, 0.75, 0.45), (0.9, 0.85, 0.7)]
    ren = vtk.vtkRenderer(); ren.SetBackground(0.05, 0.04, 0.08); ren.SetBackground2(0.16, 0.12, 0.22); ren.GradientBackgroundOn(); k = 0
    for f in files:
        rd = vtk.vtkSTLReader(); rd.SetFileName(os.path.join(outdir, f)); rd.Update()
        conn = vtk.vtkPolyDataConnectivityFilter(); conn.SetInputConnection(rd.GetOutputPort()); conn.SetExtractionModeToAllRegions(); conn.ColorRegionsOn(); conn.Update()
        nreg = conn.GetNumberOfExtractedRegions()
        for rgn in range(max(1, nreg if len(files) == 1 and nreg <= 8 else 1)):
            c2 = vtk.vtkPolyDataConnectivityFilter(); c2.SetInputConnection(rd.GetOutputPort())
            if nreg > 1 and len(files) == 1 and nreg <= 8: c2.SetExtractionModeToSpecifiedRegions(); c2.AddSpecifiedRegion(rgn)
            else: c2.SetExtractionModeToAllRegions()
            nm = vtk.vtkPolyDataNormals(); nm.SetInputConnection(c2.GetOutputPort()); nm.SetFeatureAngle(35)
            mp = vtk.vtkPolyDataMapper(); mp.SetInputConnection(nm.GetOutputPort()); mp.ScalarVisibilityOff()
            a = vtk.vtkActor(); a.SetMapper(mp); pr = a.GetProperty(); pr.SetColor(*cols[k % len(cols)]); pr.SetSpecular(0.35); pr.SetSpecularPower(30); pr.SetDiffuse(0.85); pr.SetAmbient(0.12)
            if len(files) > 1 and k == 1: pr.SetOpacity(0.55)
            ren.AddActor(a); k += 1
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(ren); rw.SetSize(960, 720); rw.SetMultiSamples(8)
    lt = vtk.vtkLight(); lt.SetLightTypeToCameraLight(); lt.SetPosition(1, 1, 2); ren.AddLight(lt)
    cam = ren.GetActiveCamera(); ren.ResetCamera(); cam.Elevation(-60); cam.Azimuth(30); cam.Elevation(35); cam.OrthogonalizeViewUp()
    cam.SetViewUp(0, 0, 1); ren.ResetCamera(); cam.Zoom(1.25)
    def shot():
        rw.Render(); f = vtk.vtkWindowToImageFilter(); f.SetInput(rw); f.ReadFrontBufferOff(); f.Update(); im = f.GetOutput(); x, y, _ = im.GetDimensions()
        from vtk.util.numpy_support import vtk_to_numpy
        return np.flipud(vtk_to_numpy(im.GetPointData().GetScalars()).reshape(y, x, -1)[:, :, :3]).copy()
    from PIL import Image
    Image.fromarray(shot()).save(os.path.join(outdir, "render.png"))
    w = _writer(os.path.join(outdir, "render.mp4"), 24)
    for i in range(72): cam.Azimuth(5); w.append_data(shot())
    w.close(); return ["render.png", "render.mp4"]

# ---------------- physics ----------------
def pendulum(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "pendulum.npz")); t1, t2 = d["theta1"], d["theta2"]
    x1, y1 = np.sin(t1), -np.cos(t1); x2, y2 = x1 + np.sin(t2), y1 - np.cos(t2)
    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI); ax.set_xlim(-2.2, 2.2); ax.set_ylim(-2.2, 1.1); ax.set_aspect("equal"); ax.axis("off")
    trail, = ax.plot([], [], color=MAG, lw=1.2, alpha=0.7); rod, = ax.plot([], [], color=FG, lw=2.5); bobs = ax.scatter([0, 0], [0, 0], s=[220, 220], c=[GOLD, CYAN], zorder=5)
    tx = ax.text(-2.1, 1.0, "", fontsize=12)
    idx = np.arange(0, len(t1), 10)
    def up(k):
        i = idx[k]; j0 = max(0, i - 300); trail.set_data(x2[j0:i + 1], y2[j0:i + 1]); rod.set_data([0, x1[i], x2[i]], [0, y1[i], y2[i]]); bobs.set_offsets([[x1[i], y1[i]], [x2[i], y2[i]]]); tx.set_text(f"t = {d['t'][i]:5.2f} s")
    animate(os.path.join(outdir, "render.mp4"), fig, up, len(idx), 20, os.path.join(outdir, "render.png"), int(len(idx) * 0.6)); return ["render.png", "render.mp4"]
def threebody(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "threebody.npz")); X = d["pos"]; n = len(X); idx = np.linspace(0, n - 1, 150).astype(int)
    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI); ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-1.4, 1.4); ax.set_ylim(-0.75, 0.75)
    cols = [GOLD, MAG, CYAN]; tr = [ax.plot([], [], color=c, lw=1.6, alpha=0.8)[0] for c in cols]; sc = ax.scatter(X[0, :, 0], X[0, :, 1], s=160, c=cols, zorder=5)
    def up(k):
        i = idx[k]
        for b in range(3): tr[b].set_data(X[:i + 1, b, 0], X[:i + 1, b, 1])
        sc.set_offsets(X[i])
    animate(os.path.join(outdir, "render.mp4"), fig, up, len(idx), 25, os.path.join(outdir, "render.png")); return ["render.png", "render.mp4"]
def orbit(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "hohmann.npz")); R = d["r"] / 1e3; n = len(R); idx = np.linspace(0, n - 1, 180).astype(int)
    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI); ax.set_aspect("equal"); ax.axis("off"); L = 46000; ax.set_xlim(-L * 1.33, L * 1.33); ax.set_ylim(-L, L)
    ax.add_patch(plt.Circle((0, 0), 6371, color="#2f6fd0")); th = np.linspace(0, 2 * np.pi, 400)
    for rr in (7000, 42164): ax.plot(rr * np.cos(th), rr * np.sin(th), ls="--", lw=0.8, color="#6a6480")
    tr, = ax.plot([], [], color=GOLD, lw=1.8); sat = ax.scatter([R[0, 0]], [R[0, 1]], s=60, c=MAG, zorder=5)
    def up(k): i = idx[k]; tr.set_data(R[:i + 1, 0], R[:i + 1, 1]); sat.set_offsets([R[i]])
    animate(os.path.join(outdir, "render.mp4"), fig, up, len(idx), 25, os.path.join(outdir, "render.png")); return ["render.png", "render.mp4"]
def field(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "heat.npz")); u = d["u"]; t = d["t"]
    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI); im = ax.imshow(u[0], origin="lower", extent=[0, 1, 0, 1], cmap="inferno", vmin=0, vmax=1); fig.colorbar(im, ax=ax, fraction=0.04)
    tx = ax.set_title("")
    def up(k): im.set_data(u[k]); tx.set_text(f"2D heat diffusion   t = {t[k]:.1f}   peak = {u[k].max():.3f}")
    animate(os.path.join(outdir, "render.mp4"), fig, up, len(u), 12, os.path.join(outdir, "render.png"), 20); return ["render.png", "render.mp4"]
def field_wave(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "wave.npz")); F = d["frames"]; y = d["y"]; I = d["intensity"]; tf = d["t_frames"]
    xx = d["x"]; vm = float(np.percentile(np.abs(F[-1][:, xx > 0.6]), 99.5)) or 1.0
    fig = plt.figure(figsize=(W, H), dpi=DPI); ax = fig.add_axes([0.07, 0.08, 0.6, 0.85]); ax2 = fig.add_axes([0.72, 0.08, 0.25, 0.85])
    im = ax.imshow(F[0], origin="lower", extent=[0, 2, -1, 1], cmap="twilight_shifted", vmin=-vm, vmax=vm); ax.axvline(0.5, color=FG, lw=2); ax.axvline(1.8, color=GOLD, lw=1, ls=":")
    ax2.plot(I / max(I.max(), 1e-30), y, color=GOLD); L, lam, dd = p["L"], p["lam"], p["d"]
    for m in (-1, 1): ax2.axhline(L * math.tan(math.asin(m * lam / dd)), color=MAG, ls="--", lw=1)
    ax2.set_ylim(-1, 1); ax2.set_title("screen intensity\n(dashed: theory 1st order)", fontsize=10); tx = ax.set_title("")
    def up(k): im.set_data(F[k]); tx.set_text(f"double-slit FDTD   t = {tf[k]:.2f}")
    animate(os.path.join(outdir, "render.mp4"), fig, up, len(F), 15, os.path.join(outdir, "render.png")); return ["render.png", "render.mp4"]
def wave1d(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "tunnel.npz")); x = d["x"]; psi = d["psi"]; V = d["V"]; t = d["t"]
    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI); ymax = float((np.abs(psi) ** 2).max()) * 1.15
    ax.fill_between(x, 0, V / max(V.max(), 1e-9) * ymax * 0.9, color="#55506a", alpha=0.6, label="barrier V=0.6")
    pr, = ax.plot([], [], color=GOLD, lw=2, label="|psi|^2"); re_, = ax.plot([], [], color=CYAN, lw=0.8, alpha=0.6, label="Re psi (scaled)")
    ax.set_xlim(-80, 80); ax.set_ylim(-ymax * 0.6, ymax); ax.legend(loc="upper right", facecolor=BG); tx = ax.set_title("")
    def up(k): pr.set_data(x, np.abs(psi[k]) ** 2); re_.set_data(x, psi[k].real * math.sqrt(ymax) * 0.5); tx.set_text(f"quantum tunnelling (split-step)   t = {t[k]:.1f}")
    animate(os.path.join(outdir, "render.mp4"), fig, up, len(psi), 15, os.path.join(outdir, "render.png")); return ["render.png", "render.mp4"]
def particles(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "galton.npz")); F = d["frames"]; P = d["pegs"]; rb = float(d["ball_radius"]); rp = float(d["peg_radius"])
    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI); ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-2, 62); ax.set_ylim(-2, 114)
    for q in P: ax.add_patch(plt.Circle(q, rp, color="#8a84a0"))
    for xd in range(6, 55, 4): ax.plot([xd, xd], [0, 30], color="#8a84a0", lw=1.5)
    ax.plot([0, 0, 60, 60], [114, 0, 0, 114], color=FG, lw=2)
    s = (rb * 72 / 116 * H * DPI / 72 * 0.95) ** 2 * 0.9
    sc = ax.scatter(F[0, :, 0], F[0, :, 1], s=s, c=np.linspace(0, 1, F.shape[1]), cmap="plasma", zorder=5)
    idx = np.arange(0, len(F), 2)
    def up(k): sc.set_offsets(F[idx[k]])
    animate(os.path.join(outdir, "render.mp4"), fig, up, len(idx), 30, os.path.join(outdir, "render.png")); return ["render.png", "render.mp4"]
def cradle(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "cradle.npz")); t, th = d["t"], d["theta"]; L, r = 0.3, 0.02; px = np.array([0, 0.04, 0.08, 0.12, 0.16])
    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI); ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-0.25, 0.41); ax.set_ylim(-0.4, 0.06); ax.plot([-0.05, 0.21], [0, 0], color=FG, lw=4)
    rods = [ax.plot([], [], color="#aaa4c0", lw=1)[0] for _ in range(5)]; balls = [plt.Circle((0, 0), r, color=GOLD, ec=FG) for _ in range(5)]; [ax.add_patch(b) for b in balls]
    tx = ax.text(-0.24, 0.03, ""); idx = np.searchsorted(t, np.arange(0, t[-1], 1 / 60))
    def up(k):
        i = idx[k]
        for b in range(5): x, y = px[b] + L * math.sin(th[i, b]), -L * math.cos(th[i, b]); rods[b].set_data([px[b], x], [0, y]); balls[b].center = (x, y)
        tx.set_text(f"t = {t[i]:.2f} s  (real time)")
    animate(os.path.join(outdir, "render.mp4"), fig, up, len(idx), 60, os.path.join(outdir, "render.png"), int(len(idx) * 0.12)); return ["render.png", "render.mp4"]
def gas(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "gas.npz")); X, U, t = d["pos"], d["vel"], d["t"]
    fig = plt.figure(figsize=(W, H), dpi=DPI); ax = fig.add_axes([0.03, 0.08, 0.55, 0.85]); ax2 = fig.add_axes([0.66, 0.12, 0.31, 0.75])
    ax.set_aspect("equal"); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.set_xticks([]); ax.set_yticks([])
    s = (0.01 * 0.85 * H * DPI * 72 / DPI) ** 2 * 3.1
    sc = ax.scatter(X[0, :, 0], X[0, :, 1], s=s, c=np.linalg.norm(U[0], axis=1), cmap="plasma", vmin=0, vmax=2.5)
    sig = math.sqrt((np.linalg.norm(U[-1], axis=1) ** 2).mean() / 2); vv = np.linspace(0, 3, 200)
    bins = np.linspace(0, 3, 25); tx = ax.set_title("")
    def up(k):
        sp = np.linalg.norm(U[k], axis=1); sc.set_offsets(X[k]); sc.set_array(sp); ax2.cla(); ax2.hist(sp, bins, density=True, color=CYAN, alpha=0.8)
        ax2.plot(vv, vv / sig ** 2 * np.exp(-vv ** 2 / (2 * sig ** 2)), color=GOLD, lw=2); ax2.set_ylim(0, 2.0); ax2.set_title("speed distribution vs 2D Maxwell", fontsize=10); tx.set_text(f"hard-disk gas  t = {t[k]:.1f}")
    animate(os.path.join(outdir, "render.mp4"), fig, up, len(t), 20, os.path.join(outdir, "render.png")); return ["render.png", "render.mp4"]
def truss(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "truss.npz")); X, el, U, F = d["nodes"], d["elements"].astype(int), d["displacements"], d["axial_force"]
    sc = 0.6 / max(np.abs(U).max(), 1e-12); fm = max(np.abs(F).max(), 1e-9); cm = plt.get_cmap("coolwarm")
    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI); ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-1, 13); ax.set_ylim(-3.5, 4)
    lines = [ax.plot([], [], lw=5, color=cm(0.5 + 0.5 * F[i] / fm), solid_capstyle="round")[0] for i in range(len(el))]
    for i, (a, b) in enumerate(el): ax.plot(X[[a, b], 0], X[[a, b], 1], color="#55506a", lw=1, ls=":")
    nod = ax.scatter(X[:, 0], X[:, 1], s=30, c=FG, zorder=5); ax.text(0, 3.5, f"member force: red = tension, blue = compression (max {fm / 1e3:.1f} kN); deflection x{sc:.0f}", fontsize=11)
    def up(k):
        a = math.sin(math.pi * k / 39) if k < 40 else 1.0; Y = X + a * sc * U
        for i, (p1, p2) in enumerate(el): lines[i].set_data(Y[[p1, p2], 0], Y[[p1, p2], 1])
        nod.set_offsets(Y)
    animate(os.path.join(outdir, "render.mp4"), fig, up, 40, 20, os.path.join(outdir, "render.png"), 20); return ["render.png", "render.mp4"]
def beam(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "beam.npz")); x, M, f, w = d["x"], d["modes"], d["freqs_hz"], d["w_static"]
    fig, axs = plt.subplots(5, 1, figsize=(W, H), dpi=DPI, sharex=True); fig.subplots_adjust(hspace=0.5, top=0.95, bottom=0.06)
    axs[0].plot(x, w * 1e3, color=GOLD, lw=2); axs[0].set_title(f"static tip deflection {w[-1] * 1e3:.3f} mm (1 kN)", fontsize=10)
    ln = []
    for n in range(4):
        axs[n + 1].set_ylim(-1.2, 1.2); axs[n + 1].axhline(0, color="#55506a", lw=0.8); ln.append(axs[n + 1].plot(x, M[n], color=[GOLD, MAG, CYAN, "#9be564"][n], lw=2)[0]); axs[n + 1].set_title(f"mode {n + 1}: {f[n]:.2f} Hz", fontsize=10)
    def up(k):
        for n in range(4): ln[n].set_ydata(M[n] / max(np.abs(M[n]).max(), 1e-30) * math.cos(2 * math.pi * k / 30 * (n + 1)))
    animate(os.path.join(outdir, "render.mp4"), fig, up, 60, 20, os.path.join(outdir, "render.png"), 0); return ["render.png", "render.mp4"]
def solenoid(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "solenoid.npz")); x, z, Bx, Bz = d["x"], d["z"], np.nan_to_num(d["Bx"]), np.nan_to_num(d["Bz"])
    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI); Bm = np.hypot(Bx, Bz) + 1e-12
    im = ax.imshow(np.log10(Bm), origin="lower", extent=[x[0], x[-1], z[0], z[-1]], cmap="magma", aspect="auto"); fig.colorbar(im, ax=ax, label="log10 |B| (T)")
    ax.streamplot(x, z, Bx, Bz, color="#e8e3f0", density=1.6, linewidth=0.7, arrowsize=0.8)
    for zz in np.linspace(-0.1, 0.1, 21): ax.plot([-0.05, 0.05], [zz, zz], "o", ms=3, color=GOLD)
    ax.set_xlabel("x (m)"); ax.set_ylabel("z (m)"); ax.set_title("finite solenoid: Biot-Savart field lines (y = 0 plane)")
    fig.savefig(os.path.join(outdir, "render.png")); plt.close(fig); return ["render.png"]
def bode(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "spice_ac.npz")); f, db, ph = d["f"], d["db"], d["ph"]; sch = os.path.join(outdir, "schematic.png")
    has = os.path.exists(sch)
    fig = plt.figure(figsize=(W, H), dpi=DPI)
    a1 = fig.add_axes([0.09, 0.56 if not has else 0.62, 0.86, 0.36 if not has else 0.32]); a2 = fig.add_axes([0.09, 0.08 if not has else 0.36, 0.86, 0.36 if not has else 0.2], sharex=a1)
    a1.semilogx(f, db, color=GOLD, lw=2); a1.grid(True, which="both", color="#2a2540"); a1.set_ylabel("|H| (dB)"); a1.set_ylim(max(db.min(), -100) - 5, db.max() + 5)
    a2.semilogx(f, ph, color=CYAN, lw=1.5); a2.grid(True, which="both", color="#2a2540"); a2.set_ylabel("phase (deg)"); a2.set_xlabel("frequency (Hz)")
    if p.get("fc"): a1.axvline(p["fc"], color=MAG, ls="--", lw=1); a1.axhline(-3, color=MAG, ls=":", lw=1)
    a1.set_title("ngspice AC sweep (Bode)")
    if has:
        from PIL import Image
        a3 = fig.add_axes([0.1, 0.0, 0.8, 0.3]); im = Image.open(sch).convert("RGB"); a3.imshow(im); a3.axis("off")
    fig.savefig(os.path.join(outdir, "render.png")); plt.close(fig); return ["render.png"]
def scope(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "spice_tran.npz")); t, y = d["t"], d["v"]
    fig, axs = plt.subplots(2, 1, figsize=(W, H), dpi=DPI); fig.subplots_adjust(hspace=0.35)
    for a in axs: a.set_facecolor("#03140a"); a.grid(True, color="#1d4d2a")
    axs[0].plot(t * 1e3, y, color="#46f07a", lw=0.8); axs[0].set_title("ngspice transient V(out), full run"); axs[0].set_xlabel("ms")
    w = t >= t[-1] - (3e-3 if t[-1] > 0.01 else 50e-6); axs[1].plot(t[w] * 1e3, y[w], color="#46f07a", lw=1.2); axs[1].set_title("zoom: end of run"); axs[1].set_xlabel("ms")
    fig.savefig(os.path.join(outdir, "render.png")); plt.close(fig); return ["render.png"]
def pcb(outdir, p, verdict):
    import sys; sys.path.insert(0, os.path.dirname(__file__)); from verify import pcb_geom
    b = json.load(open(os.path.join(outdir, "board.json"))); Wb, Hb = float(b["board"]["width_mm"]), float(b["board"]["height_mm"]); pads, tracks = pcb_geom(b)
    has_ac = os.path.exists(os.path.join(outdir, "spice_ac.npz"))
    fig = plt.figure(figsize=(W, H), dpi=DPI); ax = fig.add_axes([0.04, 0.3 if has_ac else 0.05, 0.92, 0.65 if has_ac else 0.9])
    ax.set_aspect("equal"); ax.add_patch(plt.Rectangle((0, 0), Wb, Hb, color="#0f5a2c", ec="#d6c48a", lw=2))
    from shapely.geometry import Polygon
    def fill(g, **kw):
        for poly in (g.geoms if hasattr(g, "geoms") else [g]):
            if poly.is_empty: continue
            xs, ys = poly.exterior.xy; ax.fill(xs, ys, **kw)
    for t in tracks: fill(t["geom"], color="#c98a3a", alpha=0.95, lw=0)
    for pd in pads: fill(pd["geom"], color="#e6d9a6", lw=0)
    for c in b["components"]: ax.text(float(c.get("x", 0)), float(c.get("y", 0)), c["ref"], color="white", fontsize=9, ha="center", va="center", fontweight="bold", alpha=0.9)
    for s in b.get("silkscreen", []):
        try: ax.text(float(s["x"]), float(s["y"]), str(s["text"]), color="#f4f4f4", fontsize=8, ha="center", va="center", alpha=0.85)
        except Exception: pass
    drc = (verdict or {}).get("drc") or {}
    for vv in drc.get("viol", []):
        if vv[3]: ax.add_patch(plt.Circle(vv[3], 0.8, fill=False, ec="red", lw=2.5))
    for n in drc.get("unconnected", []):
        ps = [pd["geom"].centroid for pd in pads if pd["net"] == n]
        for a, c in zip(ps[:-1], ps[1:]): ax.plot([a.x, c.x], [a.y, c.y], ls="--", color="#ff5050", lw=1.2)
    ax.set_xlim(-1, Wb + 1); ax.set_ylim(-1, Hb + 1); ax.set_title("PCB top copper (gold) + DRC: red circles = clearance violations, red dashes = unrouted", fontsize=10)
    if has_ac:
        d = np.load(os.path.join(outdir, "spice_ac.npz")); a2 = fig.add_axes([0.1, 0.06, 0.85, 0.18]); a2.semilogx(d["f"], d["db"], color=GOLD); a2.axvline(1000, color=MAG, ls="--"); a2.set_ylabel("dB"); a2.grid(True, color="#2a2540"); a2.set_title("ngspice sim of the board netlist", fontsize=9)
    fig.savefig(os.path.join(outdir, "render.png")); plt.close(fig); return ["render.png"]
def mol(outdir, p, verdict):
    from rdkit import Chem
    from rdkit.Chem import Draw
    j = json.load(open(os.path.join(outdir, "mol.json"))); m = Chem.MolFromSmiles(j["smiles"])
    hl = set()
    for s in ["c1ccncc1", "[CX3](=O)[OX2H1]", "[NX3][CX3](=[OX1])[#6]"]:
        for t in m.GetSubstructMatches(Chem.MolFromSmarts(s)): hl |= set(t)
    img = Draw.MolToImage(m, size=(960, 620), highlightAtoms=list(hl))
    from PIL import Image, ImageDraw
    can = Image.new("RGB", (960, 720), "white"); can.paste(img, (0, 0)); dr = ImageDraw.Draw(can); mt = (verdict or {}).get("metrics", {})
    dr.text((20, 640), f"{j.get('name', '')}   {j['smiles']}"[:140], fill="black"); dr.text((20, 670), "  ".join(f"{k}={mt[k]:.2f}" if isinstance(mt.get(k), float) else f"{k}={mt.get(k)}" for k in ["MW", "cLogP", "HBD", "HBA", "rings"] if k in mt), fill="black")
    can.save(os.path.join(outdir, "render.png")); return ["render.png"]
def json_card(outdir, p, verdict, answer=""):
    fig = plt.figure(figsize=(W, H), dpi=DPI); fig.text(0.04, 0.95, "raw final answer (exactly as emitted):", fontsize=12, color=GOLD, va="top")
    txt = "\n".join(textwrap.fill(l, 95) for l in (answer or "").splitlines()[:30])
    fig.text(0.04, 0.9, txt or "(empty)", family="monospace", fontsize=9, va="top")
    fig.savefig(os.path.join(outdir, "render.png")); plt.close(fig); return ["render.png"]
REG = dict(cad=cad, pendulum=pendulum, threebody=threebody, orbit=orbit, field=field, field_wave=field_wave, wave1d=wave1d, particles=particles, cradle=cradle, gas=gas, truss=truss, beam=beam, solenoid=solenoid, bode=bode, scope=scope, pcb=pcb, mol=mol)
def render(item, outdir, verdict, answer=""):
    if item["render"] == "json": return json_card(outdir, item["params"], verdict, answer)
    import render_ext
    if item["render"] in render_ext.REG_EXT: return render_ext.REG_EXT[item["render"]](outdir, item["params"], verdict)
    return REG[item["render"]](outdir, item["params"], verdict)
