#!/usr/bin/env python3
"""Local-only media for wins: fractal zoom MP4s, gameplay MP4s, simulation MP4s, stills. Usage: make_media.py tag:id:seed ..."""
import io, os, sys, json, shutil, subprocess, tempfile, glob, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import html_verify as HV
FF = "/usr/bin/ffmpeg"
def enc(frames_dir, out, fps=30):
    subprocess.run([FF, "-y", "-loglevel", "error", "-framerate", str(fps), "-i", f"{frames_dir}/%05d.png", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", out], check=True)
def browser(p, video_dir=None):
    br = p.chromium.launch(executable_path=HV.CHROME, args=HV.ARGS); kw = dict(viewport=dict(width=1280, height=800))
    if video_dir: kw.update(record_video_dir=video_dir, record_video_size=dict(width=1280, height=800))
    cx = br.new_context(**kw); return br, cx, cx.new_page()
def fractal_zoom(html, out, still, n=110, f=1.07):
    from playwright.sync_api import sync_playwright
    td = tempfile.mkdtemp()
    with sync_playwright() as p:
        br, cx, pg = browser(p); pg.goto("file://" + html); pg.wait_for_timeout(3000)
        box = pg.evaluate("(()=>{let b=null,a=0;for(const c of document.querySelectorAll('canvas')){const r=c.getBoundingClientRect();if(r.width*r.height>a){a=r.width*r.height;b=r}}return [b.x,b.y,b.width,b.height]})()")
        clip = dict(x=max(0, box[0]), y=max(0, box[1]), width=min(box[2], 1280), height=min(box[3], 800))
        pg.screenshot(path=still, clip=clip)
        for k in range(n):
            png = pg.screenshot(clip=clip); open(f"{td}/{k:05d}.png", "wb").write(png)
            a = np.asarray(Image.open(io.BytesIO(png)).convert("L")).astype(float); h, w = a.shape
            from scipy.ndimage import uniform_filter, laplace
            lap = np.abs(laplace(a)); lap[a < 8] = 0; det = uniform_filter(lap, 9) * (uniform_filter((a < 8).astype(float), 31) > 0.02)
            y0, y1, x0, x1 = int(h * .3), int(h * .7), int(w * .3), int(w * .7); sub = det[y0:y1, x0:x1]
            if sub.max() <= 0: sub = uniform_filter(lap, 9)[y0:y1, x0:x1]
            yy, xx = np.unravel_index(np.argmax(sub), sub.shape)
            tx, ty = x0 + xx, y0 + yy; px, py = tx, ty  # zoomAt keeps this detail point fixed on screen
            pg.evaluate(f"app.zoomAt({px},{py},{f})"); pg.wait_for_timeout(350)
        cx.close(); br.close()
    enc(td, out, 24); shutil.rmtree(td)
PLAY = {  # (key, hold_ms) scripted inputs
    "g1_lunar_lander": [("ArrowRight", 150), ("ArrowUp", 900), ("", 600), ("ArrowLeft", 300), ("ArrowUp", 1200), ("", 500), ("ArrowUp", 1500), ("", 400), ("ArrowUp", 1000), ("", 2500)],
    "g2_asteroids": [("Space", 50), ("ArrowLeft", 300), ("Space", 50), ("ArrowUp", 400), ("Space", 50), ("ArrowRight", 500), ("Space", 50), ("Space", 50), ("ArrowUp", 300), ("ArrowLeft", 600), ("Space", 50), ("Space", 50), ("", 800)] * 2,
    "g3_breakout": [("Space", 50), ("ArrowRight", 500), ("ArrowLeft", 900), ("ArrowRight", 700), ("ArrowLeft", 400), ("ArrowRight", 900), ("ArrowLeft", 800)] * 2,
    "g4_tetris": [("ArrowLeft", 50), ("ArrowLeft", 50), ("ArrowUp", 50), ("", 300), ("Space", 50), ("ArrowRight", 50), ("ArrowRight", 50), ("ArrowRight", 50), ("", 300), ("Space", 50), ("ArrowUp", 50), ("", 400), ("Space", 50), ("ArrowLeft", 50), ("", 600), ("ArrowDown", 400)] * 3,
    "g5_snake": [("", 500), ("ArrowUp", 50), ("", 500), ("ArrowRight", 50), ("", 600), ("ArrowDown", 50), ("", 700), ("ArrowRight", 50), ("", 500), ("ArrowUp", 50), ("", 600), ("ArrowLeft", 50), ("", 500)] * 2,
    "g6_arena_shooter": [("Space", 50), ("ArrowLeft", 400), ("Space", 50), ("Space", 50), ("ArrowRight", 700), ("Space", 50), ("ArrowUp", 300), ("Space", 50), ("ArrowLeft", 500), ("Space", 50), ("ArrowDown", 300), ("Space", 50)] * 3,
}
def game_play(html, out, still, tid):
    import time
    from playwright.sync_api import sync_playwright
    td = tempfile.mkdtemp(); n = 0
    with sync_playwright() as p:
        br, cx, pg = browser(p); pg.goto("file://" + html); pg.wait_for_timeout(800)
        box = pg.evaluate("(()=>{let b=null,a=0;for(const c of document.querySelectorAll('canvas')){const r=c.getBoundingClientRect();if(r.width*r.height>a){a=r.width*r.height;b=r}}return [b.x,b.y,b.width,b.height]})()")
        clip = dict(x=max(0, box[0]), y=max(0, box[1]), width=min(box[2], 1280), height=min(box[3], 800)); t0 = time.time()
        for k, ms in PLAY[tid]:
            if k: pg.keyboard.down(k)
            te = time.time() + max(ms, 60) / 1000
            while time.time() < te: open(f"{td}/{n:05d}.png", "wb").write(pg.screenshot(clip=clip)); n += 1
            if k: pg.keyboard.up(k)
        fps = max(5, round(n / (time.time() - t0))); shutil.copy(f"{td}/{n // 2:05d}.png", still)
        cx.close(); br.close()
    enc(td, out, fps); shutil.rmtree(td)
def sim_anim(snp, out, tid):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    a = np.load(snp); td = tempfile.mkdtemp(); T = len(a); idx = np.linspace(0, T - 1, min(T, 120)).astype(int)
    fig = plt.figure(figsize=(9.6, 5.4), dpi=100); fig.patch.set_facecolor("#0b0f16")
    for k, i in enumerate(idx):
        fig.clf(); ax = fig.add_subplot(111); ax.set_facecolor("#0b0f16"); ax.tick_params(colors="#98a6b8")
        x = a[i]
        if a.ndim == 3 and a.shape[1] > 8 and a.shape[2] > 8:
            v = np.percentile(np.abs(a[-1]), 99) or 1; ax.imshow(x, origin="lower", cmap="RdBu_r" if tid != "m2_cahn_hilliard" else "coolwarm", vmin=-v, vmax=v); ax.set_xticks([]); ax.set_yticks([])
        elif a.ndim == 3 and a.shape[2] == 2:
            if a.shape[1] <= 3:
                for b in range(a.shape[1]): ax.plot(a[:i + 1, b, 0], a[:i + 1, b, 1], lw=1.2); ax.plot(*x[b], "o", ms=10)
                ax.set_xlim(a[..., 0].min() - .2, a[..., 0].max() + .2); ax.set_ylim(a[..., 1].min() - .2, a[..., 1].max() + .2); ax.set_aspect("equal")
            else:
                ax.scatter(x[:, 0], x[:, 1], s=30, c="#4cf"); ax.set_aspect("equal"); ax.set_xlim(x.min() - 0.5, x.max() + 0.5); ax.set_ylim(x.min() - 0.5, x.max() + 0.5)
        elif a.ndim == 2 and a.shape[1] == 4 and tid.startswith("p2"):
            ax.plot([0, x[0], x[2]], [0, x[1], x[3]], "-o", color="#e0b354", lw=3, ms=12); ax.plot(a[max(0, i - 40):i + 1, 2], a[max(0, i - 40):i + 1, 3], color="#4cf", lw=1)
            ax.set_xlim(-2.2, 2.2); ax.set_ylim(-2.2, 2.2); ax.set_aspect("equal")
        elif a.ndim == 2 and a.shape[1] <= 16:
            ax.bar(range(1, a.shape[1] + 1), x, color="#e0b354"); ax.set_ylim(0, a.max() * 1.05); ax.set_xlabel("mode", color="#98a6b8")
        else:
            ax.plot(x, color="#4cf", lw=1.2); ax.set_ylim(a.min() * 1.05, a.max() * 1.05)
        ax.set_title(f"{tid}  frame {i + 1}/{T}", color="#e8edf4"); fig.savefig(f"{td}/{k:05d}.png", facecolor=fig.get_facecolor())
    plt.close(fig); enc(td, out, max(4, round(len(idx) / 6))); shutil.rmtree(td)
if __name__ == "__main__":
    items = {json.loads(l)["id"]: json.loads(l) for l in open(HERE + "/prompts.jsonl")}
    os.makedirs(HERE + "/media", exist_ok=True); os.makedirs(HERE + "/artifacts", exist_ok=True)
    for a in sys.argv[1:]:
        tag, tid, seed = a.split(":"); root = sys.argv and (HERE + "/results_gold" if tag == "gold" else HERE + "/results"); d = f"{root}/{tag}/{tid}/s{seed}"; base = f"{tag}_{tid}_s{seed}"
        if tid[0] in "fg":
            html = os.path.abspath(f"{d}/artifact.html"); shutil.copy(html, f"{HERE}/artifacts/{base}.html")
            (fractal_zoom(html, f"{HERE}/media/{base}_zoom.mp4", f"{d}/still.png") if tid[0] == "f" else game_play(html, f"{HERE}/media/{base}_gameplay.mp4", f"{d}/still.png", tid))
        elif os.path.exists(f"{d}/work/snapshots.npy"): sim_anim(f"{d}/work/snapshots.npy", f"{HERE}/media/{base}_sim.mp4", tid)
        print("media done", a, flush=True)
def still_html(html, out):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br, cx, pg = browser(p); pg.goto("file://" + html); pg.wait_for_timeout(3000)
        box = pg.evaluate("(()=>{let b=null,a=0;for(const c of document.querySelectorAll('canvas')){const r=c.getBoundingClientRect();if(r.width*r.height>a){a=r.width*r.height;b=r}}return b?[b.x,b.y,b.width,b.height]:null})()")
        if box and box[2] > 50 and box[3] > 50: pg.screenshot(path=out, clip=dict(x=max(0, box[0]), y=max(0, box[1]), width=min(box[2], 1280), height=min(box[3], 800)))
        else: pg.screenshot(path=out)
        cx.close(); br.close()
