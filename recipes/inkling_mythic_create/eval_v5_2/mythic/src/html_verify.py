"""Pre-committed headless-Chrome verifier for the fractal (f*) and game (g*) tasks. Local only."""
import io, json, math, os, time, numpy as np
from PIL import Image
CHROME = os.environ.get("CHROME_PATH") or ("/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None)   # None -> Playwright's own Chromium
ARGS = ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--disable-gpu-sandbox", "--no-sandbox"]
VW, VH = 1000, 700

# ---------- reference math (Python, same definitions as the prompts) ----------
def mandel(cr, ci, mi):
    x = y = 0.0
    for n in range(1, mi + 1):
        x, y = x * x - y * y + cr, 2 * x * y + ci
        if x * x + y * y > 4: return n
    return mi
def julia(zr, zi, c, mi):
    x, y = zr, zi
    for n in range(1, mi + 1):
        x, y = x * x - y * y + c[0], 2 * x * y + c[1]
        if x * x + y * y > 4: return n
    return mi
def ship(cr, ci, mi):
    x = y = 0.0
    for n in range(1, mi + 1):
        ax, ay = abs(x), abs(y); x, y = ax * ax - ay * ay + cr, 2 * ax * ay + ci
        if x * x + y * y > 4: return n
    return mi
def newton(x, y, d):
    z = complex(x, y)
    for _ in range(100):
        dz = d * z ** (d - 1)
        if abs(dz) < 1e-15: return -1
        z = z - (z ** d - 1) / dz
        for k in range(d):
            if abs(z - complex(math.cos(2 * math.pi * k / d), math.sin(2 * math.pi * k / d))) < 1e-6: return k
    return -1
def lyap(a, b, seq):
    x = 0.5; s = 0.0
    for n in range(1200):
        r = a if seq[n % len(seq)] == "A" else b
        if n >= 200: s += math.log(abs(r * (1 - 2 * x)))
        x = r * x * (1 - x)
    return s / 1000
def bulb(x, y, z, p=8, mi=20):
    v = (0.0, 0.0, 0.0)
    for _ in range(mi):
        r = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
        if r > 0:
            th = math.acos(v[2] / r) * p; ph = math.atan2(v[1], v[0]) * p; rn = r ** p
            n = (rn * math.sin(th) * math.cos(ph), rn * math.sin(th) * math.sin(ph), rn * math.cos(th))
        else: n = (0.0, 0.0, 0.0)
        v = (n[0] + x, n[1] + y, n[2] + z)
        if math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) > 2: return False
    return True
MPTS = [(1.0, 0.0), (0.3, 0.5), (-0.75, 0.1), (-1.5, 0.05), (0.25, 0.55), (-0.1, 0.9), (0.4, -0.3), (-2.1, 0.0)]
JC = (-0.8, 0.156); JPTS = [(0.3, 0.3), (0.5, 0.2), (-0.3, 0.6), (1.2, -0.1), (0.1, -0.15), (-0.2, 0.1)]
SPTS = [(-1.75, -0.03), (-0.5, -0.5), (0.3, 0.2), (-1.0, 0.5), (-1.8, -0.05), (0.5, -0.9)]
NPTS3 = [(1.5, 0.2), (-1.0, 1.5), (-1.0, -1.5), (0.6, 0.05)]; NPTS5 = [(1.4, 0.1), (0.4, 1.2), (-1.2, 0.8), (-1.1, -0.8), (0.35, -1.3)]
LPTS_AB = [(3.2, 3.7), (2.5, 3.5), (3.9, 3.9), (3.5, 2.8)]; LPTS_AABAB = [(3.2, 3.3), (3.8, 2.9)]
BPTS = [(0.0, 0.0, 0.0), (0.2, 0.1, -0.1), (1.5, 1.5, 0.0), (0.0, 0.0, 1.6), (-1.3, 0.2, 0.9), (0.5, 0.0, 0.3)]

# ---------- helpers ----------
def png_arr(b): return np.asarray(Image.open(io.BytesIO(b)).convert("RGB")).astype(np.int16)
def nonblank(a):
    q = (a // 16).reshape(-1, 3); q = q[:, 0] * 256 + q[:, 1] * 16 + q[:, 2]
    u, c = np.unique(q, return_counts=True); return len(u), float(c.max() / c.sum())
def diff(a, b):
    if a.shape != b.shape: return 255.0
    return float(np.abs(a - b).mean())
class Ctx:
    def __init__(self, page): self.page = page; self.errors = []
    def shot(self):
        c = self.page.evaluate("""(()=>{let b=null,a=0;for(const c of document.querySelectorAll('canvas')){const r=c.getBoundingClientRect();if(r.width*r.height>a){a=r.width*r.height;b=r}}return b?[b.x,b.y,b.width,b.height]:null})()""")
        if not c: raise RuntimeError("no visible <canvas>")
        x, y, w, h = c; x0, y0 = max(0, x), max(0, y); w = min(w, VW - x0); h = min(h, VH - y0)
        if w < 50 or h < 50: raise RuntimeError("canvas too small / off-screen")
        return png_arr(self.page.screenshot(clip=dict(x=x0, y=y0, width=w, height=h))), (x0, y0, w, h)
    def ev(self, js, arg=None): return self.page.evaluate(js, arg) if arg is not None else self.page.evaluate(js)
    def wait(self, ms): self.page.wait_for_timeout(ms)

def chk(checks, name, ok, value=""):
    checks.append(dict(name=name, ok=bool(ok), value=str(value)[:160])); return ok

def run_html(path, tid, record_video=None):
    from playwright.sync_api import sync_playwright
    checks = []
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=ARGS)
        kw = dict(viewport=dict(width=VW, height=VH))
        if record_video: kw["record_video_dir"] = record_video; kw["record_video_size"] = dict(width=VW, height=VH)
        cx = br.new_context(**kw); page = cx.new_page(); C = Ctx(page)
        page.on("pageerror", lambda e: C.errors.append("pageerror: " + str(e)[:200]))
        page.on("console", lambda m: C.errors.append("console.error: " + m.text[:200]) if m.type == "error" else None)
        page.on("requestfailed", lambda r: C.errors.append("requestfailed: " + r.url[:120]))
        page.set_default_timeout(20000)
        try:
            page.goto("file://" + path, wait_until="load", timeout=20000); C.wait(2500)
            (FRACTAL if tid.startswith("f") else GAME)[tid](C, checks)
        except Exception as e:
            chk(checks, "harness: page interaction completed", False, f"{type(e).__name__}: {str(e)[:150]}")
        C.wait(500)
        chk(checks, "0 console/page errors during the whole test", not C.errors, "; ".join(C.errors[:3]))
        vid = page.video.path() if record_video and page.video else None
        cx.close(); br.close()
    return checks, vid

# ---------- fractal tasks ----------
def fractal_common(C, checks, wheel=True, orbit=False):
    a, box = C.shot(); n, dom = nonblank(a)
    chk(checks, "canvas renders a non-blank multi-colour image (>=3 colour bins, no colour >92%)", n >= 3 and dom < 0.92, f"bins={n} dominant={dom:.2f}")
    v0 = C.ev("app.getView()"); ok = all(k in v0 for k in ("cx", "cy", "width"))
    chk(checks, "app.getView() returns {cx, cy, width}", ok, v0)
    C.ev("app.zoomAt(%f,%f,4)" % (box[2] / 2, box[3] / 2)); C.wait(2500)
    b, _ = C.shot(); v1 = C.ev("app.getView()")
    r = v0["width"] / v1["width"] if v1.get("width") else 0
    chk(checks, "app.zoomAt(center, 4) divides view width by 4 (+/-10%)", 3.6 <= r <= 4.4, f"ratio={r:.3f}")
    chk(checks, "zoomed render differs from the original (mean |dRGB| > 2)", diff(a, b) > 2, f"{diff(a, b):.2f}")
    if wheel:
        C.page.mouse.move(box[0] + box[2] / 2, box[1] + box[3] / 2); w0 = C.ev("app.getView()")["width"]
        for _ in range(3): C.page.mouse.wheel(0, -120); C.wait(150)
        C.wait(2500); c, _ = C.shot(); w1 = C.ev("app.getView()")["width"]
        chk(checks, "mouse wheel up zooms in (width shrinks) and re-renders", w1 < w0 * 0.95 and diff(b, c) > 1, f"w {w0:.4g}->{w1:.4g} d={diff(b, c):.2f}")
        v1 = C.ev("app.getView()"); C.page.mouse.move(box[0] + box[2] / 2, box[1] + box[3] / 2); C.page.mouse.down(); C.page.mouse.move(box[0] + box[2] / 2 + 120, box[1] + box[3] / 2 + 40, steps=8); C.page.mouse.up(); C.wait(2500)
        v2 = C.ev("app.getView()"); d, _ = C.shot()
        moved = orbit or abs(v2["cx"] - v1["cx"]) + abs(v2["cy"] - v1["cy"]) > 0
        chk(checks, "click-drag " + ("orbits the camera (pixels change)" if orbit else "pans the view (center moves, pixels change)"), moved and diff(c, d) > 0.5, f"{v1} -> {v2} d={diff(c, d):.2f}")
def escape_check(C, checks, fn, pts, ref, label):
    got = [C.ev(f"app.{fn}(%r,%r,%d)" % (x, y, 500)) for x, y in pts]; exp = [ref(x, y) for x, y in pts]
    ok = all(isinstance(g, (int, float)) and abs(g - e) <= 1 for g, e in zip(got, exp))
    chk(checks, label, ok, f"got={got} exp={exp}")
def f1(C, checks):
    fractal_common(C, checks)
    escape_check(C, checks, "escapeTime", MPTS, lambda x, y: mandel(x, y, 500), "app.escapeTime matches reference escape counts (+/-1) at 8 points")
    chk(checks, "auto-zoom button #autozoom exists", C.ev("!!document.getElementById('autozoom')"))
    C.ev("app.setAutoZoom(true)"); C.wait(300); w0 = C.ev("app.getView()")["width"]; a, _ = C.shot(); C.wait(3000); w1 = C.ev("app.getView()")["width"]; b, _ = C.shot(); C.ev("app.setAutoZoom(false)")
    chk(checks, "auto-zoom animation continuously zooms in (width shrinks >10% in 3 s, pixels change)", w1 < 0.9 * w0 and diff(a, b) > 1, f"{w0:.4g}->{w1:.4g}")
def f2(C, checks):
    fractal_common(C, checks)
    a, _ = C.shot(); C.ev("app.setC(0.285,0.01)"); C.wait(2500); b, _ = C.shot()
    g = C.ev("app.getC()"); chk(checks, "app.setC/getC round-trip and change the picture", abs(g["re"] - 0.285) < 1e-9 and abs(g["im"] - 0.01) < 1e-9 and diff(a, b) > 2, g)
    C.ev("app.setC(%r,%r)" % JC); escape_check(C, checks, "escapeTime", JPTS, lambda x, y: julia(x, y, JC, 500), "app.escapeTime (c=-0.8+0.156i) matches reference (+/-1) at 6 points")
    c0 = C.ev("app.getC()"); C.ev("app.setMorph(true)"); C.wait(2000); c1 = C.ev("app.getC()"); C.ev("app.setMorph(false)")
    chk(checks, "morph mode animates c over time", c0 != c1, f"{c0} -> {c1}")
def f3(C, checks):
    fractal_common(C, checks)
    escape_check(C, checks, "escapeTime", SPTS, lambda x, y: ship(x, y, 500), "app.escapeTime matches Burning Ship reference (+/-1) at 6 points")
def f4(C, checks):
    fractal_common(C, checks)
    C.ev("app.setDegree(3)"); got = [C.ev("app.rootIndex(%r,%r)" % p) for p in NPTS3]; exp = [newton(x, y, 3) for x, y in NPTS3]
    chk(checks, "rootIndex for z^3-1 matches reference at 4 points", got == exp, f"got={got} exp={exp}")
    a, _ = C.shot(); C.ev("app.setDegree(5)"); C.wait(2500); b, _ = C.shot()
    got = [C.ev("app.rootIndex(%r,%r)" % p) for p in NPTS5]; exp = [newton(x, y, 5) for x, y in NPTS5]
    chk(checks, "setDegree(5) re-renders; rootIndex for z^5-1 matches reference at 5 points", got == exp and diff(a, b) > 2 and C.ev("app.getDegree()") == 5, f"got={got} exp={exp} d={diff(a, b):.1f}")
def f5(C, checks):
    fractal_common(C, checks)
    got = [C.ev("app.exponent(%r,%r)" % p) for p in LPTS_AB]; exp = [lyap(a, b, "AB") for a, b in LPTS_AB]
    chk(checks, "exponent(a,b) for sequence AB matches reference (+/-0.05 stable, +/-0.15 chaotic)", all(isinstance(g, (int, float)) and abs(g - e) <= (0.05 if e < 0 else 0.15) for g, e in zip(got, exp)), f"got={[round(g, 3) if isinstance(g, (int, float)) else g for g in got]} exp={[round(e, 3) for e in exp]}")
    a, _ = C.shot(); C.ev("app.setSequence('AABAB')"); C.wait(3000); b, _ = C.shot()
    got = [C.ev("app.exponent(%r,%r)" % p) for p in LPTS_AABAB]; exp = [lyap(a_, b_, "AABAB") for a_, b_ in LPTS_AABAB]
    chk(checks, "setSequence('AABAB') re-renders and exponent matches reference", diff(a, b) > 2 and all(isinstance(g, (int, float)) and abs(g - e) <= (0.05 if e < 0 else 0.15) for g, e in zip(got, exp)), f"got={got} exp={[round(e, 3) for e in exp]}")
def f6(C, checks):
    fractal_common(C, checks, orbit=True)
    got = [C.ev("app.inside(%r,%r,%r)" % p) for p in BPTS]; exp = [bulb(*p) for p in BPTS]
    chk(checks, "app.inside(x,y,z) matches power-8 Mandelbulb reference at 6 points", got == exp, f"got={got} exp={exp}")
    a, _ = C.shot(); C.ev("app.setPower(4)"); C.wait(3000); b, _ = C.shot()
    chk(checks, "setPower(4) re-renders a different shape", diff(a, b) > 2, f"{diff(a, b):.2f}")
FRACTAL = dict(f1_mandelbrot=f1, f2_julia=f2, f3_burning_ship=f3, f4_newton=f4, f5_lyapunov=f5, f6_mandelbulb=f6)

# ---------- game tasks ----------
def key_hold(C, k, ms): C.page.keyboard.down(k); C.wait(ms); C.page.keyboard.up(k)
def st(C): return C.ev("game.getState()")
def game_common(C, checks, prekey=None):
    if prekey: C.page.keyboard.press(prekey); C.wait(100)
    a, _ = C.shot(); n, dom = nonblank(a)
    chk(checks, "canvas shows non-blank graphics (>=3 colour bins, background <99.9%)", n >= 3 and dom < 0.999, f"bins={n} dom={dom:.4f}")
    C.wait(700); b, _ = C.shot(); chk(checks, "game animates without input (pixels change)", diff(a, b) > 0.02, f"{diff(a, b):.3f}")
    s = st(C); chk(checks, "game.getState() returns an object", isinstance(s, dict), type(s).__name__)
def g1(C, checks):
    game_common(C, checks); C.ev("game.reset()"); C.wait(100)
    s0 = st(C); C.wait(1000); s1 = st(C); dv = s1["vy"] - s0["vy"]
    chk(checks, "gravity: vy increases with no input (1 s)", dv > 5, f"dvy={dv:.2f}")
    C.ev("game.reset()"); C.wait(100); s2 = st(C); key_hold(C, "ArrowUp", 1000); s3 = st(C); dvt = s3["vy"] - s2["vy"]
    chk(checks, "ArrowUp thrust burns fuel and counters gravity", s3["fuel"] < s2["fuel"] and dvt < 0.5 * dv, f"fuel {s2['fuel']}->{s3['fuel']} dvy_thrust={dvt:.2f} vs free {dv:.2f}")
    a0 = st(C)["angle"]; key_hold(C, "ArrowLeft", 400); a1 = st(C)["angle"]
    chk(checks, "ArrowLeft rotates the lander", abs(a1 - a0) > 0.05, f"{a0}->{a1}")
    C.ev("game.reset()"); t0 = time.time(); stt = "flying"
    while time.time() - t0 < 14 and stt == "flying": C.wait(250); stt = st(C)["status"]
    chk(checks, "unpowered fall from reset ends in status 'crashed' within 14 s", stt == "crashed", stt)
    C.ev("game.reset()"); pad = st(C)["pad"]; C.ev("game.place(%f,%f,0,5,0)" % ((pad["x1"] + pad["x2"]) / 2, pad["y"] - 25)); t0 = time.time(); stt = "flying"
    while time.time() - t0 < 8 and stt == "flying": C.wait(200); stt = st(C)["status"]
    chk(checks, "gentle upright touchdown on the pad gives status 'landed'", stt == "landed", f"{stt} pad={pad}")
def g2(C, checks):
    game_common(C, checks); C.ev("game.reset()"); C.wait(200); s = st(C)
    chk(checks, ">=4 asteroids at start", len(s["asteroids"]) >= 4, len(s["asteroids"]))
    a0 = s["ship"]["angle"]; key_hold(C, "ArrowLeft", 400); a1 = st(C)["ship"]["angle"]
    chk(checks, "ArrowLeft rotates ship", abs(a1 - a0) > 0.05, f"{a0}->{a1}")
    sp0 = math.hypot(st(C)["ship"]["vx"], st(C)["ship"]["vy"]); key_hold(C, "ArrowUp", 500); s1 = st(C); sp1 = math.hypot(s1["ship"]["vx"], s1["ship"]["vy"])
    chk(checks, "ArrowUp thrust increases speed", sp1 > sp0 + 5, f"{sp0:.1f}->{sp1:.1f}")
    b0 = len(st(C)["bullets"]); C.page.keyboard.press("Space"); C.wait(60); b1 = len(st(C)["bullets"])
    chk(checks, "Space fires a bullet", b1 > b0, f"{b0}->{b1}")
    C.ev("game.reset()"); C.wait(100); W_ = st(C)["width"]; H_ = st(C)["height"]; C.ev("game.setShip(%f,%f,200,0)" % (W_ - 3, H_ / 2)); C.wait(500); x = st(C)["ship"]["x"]
    chk(checks, "ship wraps around the right edge to the left side", x < W_ / 2, f"x={x} W={W_}")
    C.ev("game.reset()"); C.wait(100); s = st(C); i = next((k for k, a in enumerate(s["asteroids"]) if a["size"] == 3), None)
    if i is None: chk(checks, "hitAsteroid on a large asteroid splits it and scores", False, "no size-3 asteroid")
    else:
        n0, sc0 = len(s["asteroids"]), s["score"]; C.ev("game.hitAsteroid(%d)" % i); C.wait(50); s2 = st(C)
        chk(checks, "hitAsteroid on a large asteroid splits it (count +1) and scores", len(s2["asteroids"]) == n0 + 1 and s2["score"] > sc0, f"{n0}->{len(s2['asteroids'])} score {sc0}->{s2['score']}")
def g3(C, checks):
    game_common(C, checks, prekey="Space"); C.ev("game.reset()"); C.wait(100); C.page.keyboard.press("Space"); C.wait(300); s = st(C)
    chk(checks, ">=30 bricks at start", s["bricks"] >= 30, s["bricks"])
    x0 = s["paddle"]["x"]; key_hold(C, "ArrowRight", 400); x1 = st(C)["paddle"]["x"]; key_hold(C, "ArrowLeft", 400); x2 = st(C)["paddle"]["x"]
    chk(checks, "ArrowRight / ArrowLeft move the paddle", x1 > x0 + 5 and x2 < x1 - 5, f"{x0}->{x1}->{x2}")
    b0 = st(C)["ball"]; C.wait(400); b1 = st(C)["ball"]; chk(checks, "ball moves", math.hypot(b1["x"] - b0["x"], b1["y"] - b0["y"]) > 5, f"{b0}->{b1}")
    W_, H_ = s["width"], s["height"]; s0 = st(C); C.ev("game.setBall(%f,%f,30,-400)" % (W_ / 2, H_ / 2)); t0 = time.time(); ok = False
    while time.time() - t0 < 3:
        C.wait(100); s1 = st(C)
        if s1["bricks"] < s0["bricks"]: ok = s1["score"] > s0["score"]; break
    chk(checks, "ball sent upward breaks a brick and scores", ok, f"bricks {s0['bricks']}->{s1['bricks']} score {s0['score']}->{s1['score']}")
    l0 = st(C)["lives"]; p = st(C)["paddle"]; bx = 20 if p["x"] > W_ / 2 else W_ - 20; C.ev("game.setBall(%f,%f,0,300)" % (bx, H_ - 8)); t0 = time.time(); l1 = l0
    while time.time() - t0 < 2.5 and l1 == l0: C.wait(100); l1 = st(C)["lives"]
    chk(checks, "ball lost below the paddle costs a life", l1 == l0 - 1, f"{l0}->{l1}")
def filled(b): return sum(1 for r in b for v in r if v)
def g4(C, checks):
    game_common(C, checks); C.ev("game.reset()"); C.wait(100); s = st(C); b = s["board"]
    chk(checks, "board is 20 rows x 10 columns, piece type in IJLOSTZ", len(b) == 20 and all(len(r) == 10 for r in b) and s["piece"]["type"] in "IJLOSTZ", f"{len(b)}x{len(b[0]) if b else 0} {s['piece']}")
    x0 = st(C)["piece"]["x"]; C.page.keyboard.press("ArrowLeft"); C.wait(60); x1 = st(C)["piece"]["x"]; C.page.keyboard.press("ArrowRight"); C.page.keyboard.press("ArrowRight"); C.wait(60); x2 = st(C)["piece"]["x"]
    chk(checks, "ArrowLeft/ArrowRight shift the piece by one column", x1 == x0 - 1 and x2 == x0 + 1, f"{x0},{x1},{x2}")
    rot_ok = False
    for _ in range(3):
        p = st(C)["piece"]
        if p["type"] == "O": C.page.keyboard.press("Space"); C.wait(150); continue
        C.page.keyboard.press("ArrowUp"); C.wait(60); rot_ok = st(C)["piece"]["rotation"] != p["rotation"]; break
    chk(checks, "ArrowUp rotates the piece", rot_ok)
    C.ev("game.reset()"); C.wait(100); y0 = st(C)["piece"]["y"]; C.wait(2000); y1 = st(C)["piece"]["y"]
    chk(checks, "gravity: piece falls without input", y1 > y0, f"{y0}->{y1}")
    C.ev("game.reset()"); C.wait(100); f0 = filled(st(C)["board"]); C.page.keyboard.press("Space"); C.wait(150); f1_ = filled(st(C)["board"])
    chk(checks, "Space hard-drops and locks exactly 4 cells", f1_ == f0 + 4, f"{f0}->{f1_}")
    C.ev("game.reset()"); C.wait(100); s0 = st(C); bd = [[0] * 10 for _ in range(20)]; bd[18] = [1] * 10; bd[19] = [1] * 10; bd[17][3] = 1
    C.ev("b=>game.setBoard(b)", bd); C.wait(150); s1 = st(C); nb = s1["board"]
    chk(checks, "setBoard with two full rows clears them (lines +2, score up, rows shift down)", s1["lines"] == s0["lines"] + 2 and s1["score"] > s0["score"] and nb[19][3] and filled(nb) == 1, f"lines {s0['lines']}->{s1['lines']} score {s0['score']}->{s1['score']} filled={filled(nb)}")
DV = dict(up=(0, -1), down=(0, 1), left=(-1, 0), right=(1, 0)); KEY = dict(up="ArrowUp", down="ArrowDown", left="ArrowLeft", right="ArrowRight"); OPP = dict(up="down", down="up", left="right", right="left")
def g5(C, checks):
    game_common(C, checks); C.ev("game.reset()"); C.wait(100); s0 = st(C); C.wait(700); s1 = st(C)
    chk(checks, "snake (>=3 segments) moves on its own", len(s0["snake"]) >= 3 and s1["snake"][0] != s0["snake"][0], f"{s0['snake'][:2]}->{s1['snake'][:2]}")
    d = s1["dir"]; perp = "up" if d in ("left", "right") else "left"; C.page.keyboard.press(KEY[perp]); C.wait(400); s2 = st(C)
    chk(checks, "perpendicular arrow key turns the snake", s2["dir"] == perp, f"{d}->{s2['dir']}")
    C.page.keyboard.press(KEY[OPP[perp]]); C.wait(300); s3 = st(C)
    chk(checks, "180-degree reversal is ignored", s3["dir"] == perp, s3["dir"])
    C.ev("game.reset()"); C.wait(50); s = st(C); h = s["snake"][0]; dv = DV[s["dir"]]; fx, fy = h[0] + 2 * dv[0], h[1] + 2 * dv[1]
    C.ev("game.placeFood(%d,%d)" % (fx, fy)); t0 = time.time(); s2 = s
    while time.time() - t0 < 1.5 and s2["score"] == s["score"]: C.wait(60); s2 = st(C)
    chk(checks, "eating food: score +1 and snake grows", s2["score"] == s["score"] + 1 and len(s2["snake"]) >= len(s["snake"]) + 1, f"score {s['score']}->{s2['score']} len {len(s['snake'])}->{len(s2['snake'])}")
    t0 = time.time(); al = True
    while time.time() - t0 < (s["cols"] + s["rows"]) * 0.16 + 3 and al: C.wait(200); al = st(C)["alive"]
    chk(checks, "hitting the wall ends the game (alive=false)", not al)
def g6(C, checks):
    game_common(C, checks); C.ev("game.reset()"); C.wait(100); s = st(C)
    x0 = s["player"]["x"]; key_hold(C, "ArrowRight", 400); x1 = st(C)["player"]["x"]; y0 = st(C)["player"]["y"]; key_hold(C, "ArrowUp", 400); y1 = st(C)["player"]["y"]
    chk(checks, "ArrowRight moves player right, ArrowUp moves player up", x1 > x0 + 5 and y1 < y0 - 5, f"x {x0}->{x1} y {y0}->{y1}")
    b0 = len(st(C)["bullets"]); C.page.keyboard.press("Space"); C.wait(60); b1 = len(st(C)["bullets"]); chk(checks, "Space fires", b1 > b0, f"{b0}->{b1}")
    C.ev("game.reset()"); t0 = time.time(); n = 0
    while time.time() - t0 < 3.5 and n == 0: C.wait(200); n = len(st(C)["enemies"])
    chk(checks, "enemies spawn on their own within 3.5 s", n >= 1, n)
    C.ev("game.reset()"); C.wait(50); s = st(C); p = s["player"]; sc0 = s["score"]; C.ev("game.spawnEnemy(%f,%f)" % (p["x"], p["y"] - 150)); t0 = time.time(); sc = sc0
    while time.time() - t0 < 2.5 and sc == sc0: C.page.keyboard.press("Space"); C.wait(120); sc = st(C)["score"]
    chk(checks, "shooting an enemy directly above increases the score", sc > sc0, f"{sc0}->{sc}")
    C.ev("game.reset()"); C.wait(50); s = st(C); l0 = s["lives"]; p = s["player"]; C.ev("game.spawnEnemy(%f,%f)" % (p["x"], p["y"])); C.wait(800); s1 = st(C)
    chk(checks, "enemy colliding with player costs a life or ends the game", s1["lives"] < l0 or s1["gameOver"], f"lives {l0}->{s1['lives']} over={s1['gameOver']}")
    for _ in range(12):
        s1 = st(C)
        if s1["gameOver"]: break
        p = s1["player"]; C.ev("game.spawnEnemy(%f,%f)" % (p["x"], p["y"])); C.wait(1200)
    over = st(C)["gameOver"]; C.page.keyboard.press("r"); C.wait(300); s2 = st(C)
    chk(checks, "repeated hits reach game over; R restarts (gameOver false, score 0)", over and not s2["gameOver"] and s2["score"] == 0, f"over={over} after R: {s2['gameOver']} score={s2['score']}")
GAME = dict(g1_lunar_lander=g1, g2_asteroids=g2, g3_breakout=g3, g4_tetris=g4, g5_snake=g5, g6_arena_shooter=g6)
