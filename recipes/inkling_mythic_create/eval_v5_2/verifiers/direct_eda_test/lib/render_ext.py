"""render_ext.py: harness-side renderers for the spotlight probe (identical styling for stock and ours)."""
import os, json, math, textwrap, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import render as R
from render import plt, animate, W, H, DPI, BG, FG, GOLD, MAG, CYAN

def pcb(outdir, p, verdict):
    from verify import pcb_geom
    from matplotlib.patches import Rectangle, FancyBboxPatch, Circle
    b = json.load(open(os.path.join(outdir, "board.json"))); Wb, Hb = float(b["board"]["width_mm"]), float(b["board"]["height_mm"]); pads, tracks = pcb_geom(b)
    fig = plt.figure(figsize=(W, H), dpi=DPI); ax = fig.add_axes([0.02, 0.1, 0.96, 0.84]); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(FancyBboxPatch((0, 0), Wb, Hb, boxstyle="round,pad=0,rounding_size=1.2", fc="#0b4a26", ec="#e8d89c", lw=2.2))
    ax.add_patch(Rectangle((0.3, 0.3), Wb - 0.6, Hb - 0.6, fc="none", ec="#0f6a35", lw=0.6, ls=":"))
    def fill(g, **kw):
        for poly in (g.geoms if hasattr(g, "geoms") else [g]):
            if poly.is_empty: continue
            xs, ys = poly.exterior.xy; ax.fill(xs, ys, **kw)
    for t in tracks: fill(t["geom"], color="#d79a3c", lw=0, zorder=3)
    for c in b["components"]:
        ps = [pd for pd in pads if pd["ref"] == c["ref"]]
        if ps:
            x0 = min(pd["geom"].bounds[0] for pd in ps) - 0.35; x1 = max(pd["geom"].bounds[2] for pd in ps) + 0.35; y0 = min(pd["geom"].bounds[1] for pd in ps) - 0.35; y1 = max(pd["geom"].bounds[3] for pd in ps) + 0.35
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="none", ec="#f2f2f2", lw=0.9, zorder=4)); ax.text((x0 + x1) / 2, y1 + 0.5, c["ref"], color="#ffffff", fontsize=6.5, ha="center", va="bottom", fontweight="bold", zorder=6)
    for pd in pads: fill(pd["geom"], color="#f1e3a8", lw=0, zorder=5)
    drc = (verdict or {}).get("drc") or {}
    for vv in drc.get("viol", []):
        if vv[3]: ax.add_patch(Circle(vv[3], 1.0, fill=False, ec="#ff2a2a", lw=2.5, zorder=9))
    for n in drc.get("unconnected", []):
        ps = [pd["geom"].centroid for pd in pads if pd["net"] == n]
        for a, c in zip(ps[:-1], ps[1:]): ax.plot([a.x, c.x], [a.y, c.y], ls="--", color="#ff5050", lw=1.2, zorder=8)
    ax.set_xlim(-1, Wb + 1); ax.set_ylim(-1, Hb + 1)
    nets = len({pd["net"] for pd in pads}); mt = (verdict or {}).get("metrics", {})
    fig.text(0.5, 0.045, f"{len(b['components'])} components   {len(pads)} pads   {nets} nets   {len(tracks)} track segments   min clearance {mt.get('min_clearance_mm', float('nan')):.2f} mm   (red = DRC violation / dashed = unrouted)", ha="center", fontsize=8.5, color=FG)
    fig.savefig(os.path.join(outdir, "render.png")); plt.close(fig); return ["render.png"]

def field_beam(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "beam.npz")); F = d["frames"]; I = d["intensity"].astype(float); tf = d["t_frames"]
    fig = plt.figure(figsize=(W, H), dpi=DPI); ax = fig.add_axes([0.06, 0.08, 0.62, 0.86]); ax2 = fig.add_axes([0.74, 0.08, 0.22, 0.86], projection="polar")
    vm = float(np.percentile(np.abs(F[-1][:, 100:]), 99.5)) or 1.0
    im = ax.imshow(F[0], origin="lower", extent=[0, 2, -1, 1], cmap="twilight_shifted", vmin=-vm, vmax=vm)
    th = np.radians(np.linspace(-60, 60, 241)); from scipy.ndimage import map_coordinates
    prof = map_coordinates(I, [(0.8 * np.sin(th) + 1) / 0.005, (0.2 + 0.8 * np.cos(th)) / 0.005], order=1); prof = prof / max(prof.max(), 1e-30)
    ax2.plot(th, prof, color=GOLD, lw=2); ax2.set_thetamin(-60); ax2.set_thetamax(60); ax2.set_title("far-field pattern (R=0.8)\\ndashed: +25 deg target", fontsize=8); ax2.axvline(np.radians(25), color=MAG, ls="--"); ax2.set_yticklabels([])
    tx = ax.set_title("")
    def up(k): im.set_data(F[k]); tx.set_text(f"8-element phased array, steered +25 deg   t = {tf[k]:.2f}")
    animate(os.path.join(outdir, "render.mp4"), fig, up, len(F), 15, os.path.join(outdir, "render.png")); return ["render.png", "render.mp4"]

def field_gs(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "gs.npz")); Fv = d["v_frames"]
    fig, ax = plt.subplots(figsize=(W, H), dpi=DPI); im = ax.imshow(Fv[0], cmap="magma", vmin=0, vmax=max(float(Fv.max()), 0.3), interpolation="bilinear"); ax.axis("off"); tx = ax.set_title("")
    def up(k): im.set_data(Fv[k]); tx.set_text(f"Gray-Scott  v(x,y)   step {100 * (k + 1)}")
    animate(os.path.join(outdir, "render.mp4"), fig, up, len(Fv), 12, os.path.join(outdir, "render.png")); return ["render.png", "render.mp4"]

def plot_kinetics(outdir, p, verdict):
    d = np.load(os.path.join(outdir, "kinetics.npz")); t, y = d["t"], d["y"]; names = ["S", "E1", "C1", "I", "E2", "C2", "P"]; cols = [GOLD, "#8c7ae6", "#6c5ce7", MAG, "#55efc4", "#00b894", CYAN]
    fig, ax = plt.subplots(2, 1, figsize=(W, H), dpi=DPI, gridspec_kw={"height_ratios": [3, 2]}); fig.subplots_adjust(hspace=0.3)
    for i in (0, 3, 6): ax[0].plot(t, y[:, i], lw=2.4, color=cols[i], label=names[i])
    ax[0].legend(); ax[0].grid(True, color="#2a2540"); ax[0].set_title("two-enzyme cascade: substrate S -> intermediate I -> product P"); ax[0].set_ylabel("concentration")
    for i in (1, 2, 4, 5): ax[1].plot(t, y[:, i], lw=1.6, color=cols[i], label=names[i])
    ax[1].legend(ncol=4, fontsize=8); ax[1].grid(True, color="#2a2540"); ax[1].set_xlabel("time"); ax[1].set_ylabel("enzyme species")
    fig.savefig(os.path.join(outdir, "render.png")); plt.close(fig); return ["render.png"]

def mol_grid(outdir, p, verdict):
    from rdkit import Chem
    from rdkit.Chem import Draw
    from PIL import Image
    hits = json.load(open(os.path.join(outdir, "hits.json"))); sc = Chem.MolFromSmarts("c[CX3](=O)[NX3]"); ms, lg, hl = [], [], []
    for h in hits[:12]:
        m = Chem.MolFromSmiles(h["smiles"])
        if m is None: continue
        ms.append(m); lg.append(f"{h['name']}  MW {h['mw']:.0f} logP {h['logp']:.1f}"); hl.append(list(m.GetSubstructMatch(sc)))
    img = Draw.MolsToGridImage(ms, molsPerRow=4, subImgSize=(300, 250), legends=lg, highlightAtomLists=hl)
    can = Image.new("RGB", (960, 720), "white"); img = img.convert("RGB"); img.thumbnail((960, 720)); can.paste(img, (0, 0)); can.save(os.path.join(outdir, "render.png")); return ["render.png"]

def plot_xrd(outdir, p, verdict):
    J = json.load(open(os.path.join(outdir, "xrd.json"))); fig, axs = plt.subplots(3, 1, figsize=(W, H), dpi=DPI, sharex=True); fig.subplots_adjust(hspace=0.25); xs = np.linspace(20, 120, 2000)
    for ax, (nm, col, title) in zip(axs, [("Fe", GOLD, "alpha-Fe (BCC)"), ("Cu", CYAN, "Cu (FCC)"), ("Si", MAG, "Si (diamond cubic)")]):
        pk = J.get(nm, []); y = np.zeros_like(xs)
        for q in pk:
            try: y += float(q["rel_intensity"]) * np.exp(-0.5 * ((xs - float(q["two_theta"])) / 0.35) ** 2)
            except Exception: pass
        ax.fill_between(xs, y, color=col, alpha=0.35); ax.plot(xs, y, color=col, lw=1.5); ax.set_ylabel(title, fontsize=9); ax.grid(True, color="#2a2540")
        for q in pk:
            try: ax.text(float(q["two_theta"]), float(q["rel_intensity"]) + 3, str(q["N"]), fontsize=7, ha="center")
            except Exception: pass
    axs[-1].set_xlabel("2theta (deg), Cu K-alpha; labels = N = h^2+k^2+l^2"); fig.savefig(os.path.join(outdir, "render.png")); plt.close(fig); return ["render.png"]

def math_card(outdir, p, verdict):
    import sympy as sp
    J = json.load(open(os.path.join(outdir, "answers.json"))); fig = plt.figure(figsize=(W, H), dpi=DPI)
    truth = {"A": ("sum 1/(n^2 (n+1)^2)", sp.pi ** 2 / 3 - 3), "B": ("int_0^1 ln(1+x)/(1+x^2)", sp.pi * sp.log(2) / 8), "C": ("int_0^(pi/2) x cot x", sp.pi * sp.log(2) / 2), "D": ("lim (tan sin x - sin tan x)/x^7", sp.Rational(1, 30))}
    fig.text(0.04, 0.93, "exact values: model answer vs truth", fontsize=14, color=GOLD, va="top"); y = 0.80
    for k, (lab, t) in truth.items():
        try: ex = str(J[k]["exact"]); ok = abs(float(sp.N(sp.sympify(ex, locals={"pi": sp.pi, "log": sp.log}) - t, 30))) < 1e-15
        except Exception: ex, ok = "<unparseable>", False
        fig.text(0.04, y, f"{k}  {lab}", fontsize=11, color=FG); fig.text(0.04, y - 0.06, f"model: {ex[:60]}     truth: {sp.sstr(t)}", fontsize=10, family="monospace", color="#66ff99" if ok else "#ff6666"); y -= 0.19
    fig.savefig(os.path.join(outdir, "render.png")); plt.close(fig); return ["render.png"]

REG_EXT = dict(pcb=pcb, field_beam=field_beam, field_gs=field_gs, plot_kinetics=plot_kinetics, mol_grid=mol_grid, plot_xrd=plot_xrd, math_card=math_card)
