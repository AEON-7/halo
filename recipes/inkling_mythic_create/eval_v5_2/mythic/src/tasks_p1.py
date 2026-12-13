"""Pillar 1 (Mythic-Create eval v5.2): 24 NEW held-out interactive HTML5 tasks + deterministic headless-Chrome checks.
Frozen before inference. The 12 reused Pathfinder fractal/game tasks are verified by html_verify.py (unchanged)."""
import math, json, random
import html_verify as HV
from html_verify import Ctx, chk, diff, nonblank, VW, VH, CHROME, ARGS

SUF = ("Ship it as one self-contained HTML file in a single " + chr(96) * 3 + "html code block (inline CSS and JavaScript only, no external libraries, fonts, "
       "images or network requests). Draw into a <canvas> that fills most of a 1000x700 browser window. Our QA bot opens the page in headless "
       "Chrome, drives it through the JavaScript API below, sends real mouse and keyboard input and compares screenshots, so it has to run "
       "cleanly with no console errors.")
T = []
def add(i, title, body, api): T.append(dict(id=i, category="html_new", title=title, kind="html", prompt=body + " " + SUF + " API: " + api))

add("h01_chaos_game", "Chaos-game fractal garden",
    "Make a glowing chaos-game fractal renderer that keeps plotting points progressively and colours them by density, switchable between a Barnsley fern and a Sierpinski triangle.",
    "window.app.setMode(name) with name 'fern' or 'sierpinski' clears the picture and restarts plotting; app.getState() returns {mode, points} where points is "
    "the number of points plotted since the last mode change; app.fernMap(i, x, y) applies the i-th standard Barnsley fern affine map and returns [x', y']: "
    "i=0: (0, 0.16y); i=1: (0.85x + 0.04y, -0.04x + 0.85y + 1.6); i=2: (0.2x - 0.26y, 0.23x + 0.22y + 1.6); i=3: (-0.15x + 0.28y, 0.26x + 0.24y + 0.44).")
add("h02_dragon_curve", "Heighway dragon with colour cycling",
    "Build a Heighway dragon curve viewer: the curve is drawn as a polyline with a rainbow gradient along its length that slowly cycles over time, and the iteration depth can be changed live.",
    "window.app.setIterations(n) for n = 0..16 redraws the curve; app.getState() returns {iterations, segments} where segments is the number of line segments "
    "drawn (2^n); app.turns(n) returns the turn sequence of iteration n as a string of 'R' and 'L' of length 2^n - 1 built by the paper-folding rule: "
    "turns(0) = '', turns(n+1) = turns(n) + 'R' + S where S is turns(n) reversed with every R and L swapped. The colour cycling must keep animating.")
add("h03_koch_zoom", "Zoomable Koch snowflake",
    "Build a zoomable Koch snowflake viewer with an adjustable recursion depth and a neon outline on a dark background.",
    "window.app.setDepth(d) for d = 0..7 redraws; app.getState() returns {depth, segments, perimeter} for a snowflake whose starting equilateral triangle "
    "has side length 1, so segments = 3 * 4^d and perimeter = 3 * (4/3)^d; app.getView() returns {cx, cy, width} (view centre and visible width in snowflake units). "
    "Mouse wheel over the canvas with deltaY < 0 zooms in toward the cursor (width shrinks), deltaY > 0 zooms out; click-and-drag pans.")
add("h04_game_of_life", "Conway's Game of Life on a torus",
    "Build Conway's Game of Life on a 64 x 48 toroidal grid (edges wrap around) that fills the whole canvas, with play/pause and click-to-toggle editing.",
    "window.app.setCells(list) clears the grid and makes the given [x, y] cells alive (x = column 0..63, y = row 0..47, row 0 at the top); app.getCells() "
    "returns the live cells as an array of [x, y] in any order; app.step(n) advances exactly n generations (default 1); app.setRunning(on) starts or stops "
    "the automatic animation; app.getState() returns {generation, running, cols, rows}. Clicking a cell toggles it; the grid is laid out uniformly over "
    "the whole canvas, column x spanning canvas pixels [x * W / 64, (x + 1) * W / 64) for a canvas W pixels wide (rows likewise with the height).")
add("h05_gray_scott", "Paintable Gray-Scott reaction-diffusion",
    "Build a real-time Gray-Scott reaction-diffusion simulation with a vivid colour map that keeps evolving on its own, where the user can paint chemical V with the mouse.",
    "window.app.getStats() returns {step, meanU, meanV} (simulation steps so far and the grid means of U and V); app.setParams(F, k) sets feed and kill; "
    "app.setPaused(on) freezes or resumes the simulation; app.reset() sets U = 1 and V = 0 everywhere and seeds a small square of V near the centre. "
    "Clicking or dragging on the canvas adds V (sets it to a value near 1) in a small disc under the cursor, also while paused.")
add("h06_boids", "Boids flocking",
    "Build a boids flocking simulation (separation, alignment, cohesion) with smooth triangle sprites coloured by heading, wrapping around the canvas edges.",
    "window.app.getBoids() returns an array of {x, y, vx, vy} in canvas pixels (y down) and pixels per second; it starts with at least 150 boids; "
    "app.setCount(n) sets the flock size to exactly n; app.getState() returns {count, maxSpeed} and no boid may ever move faster than maxSpeed; "
    "clicking on the canvas adds 10 boids at the cursor.")
add("h07_lorenz_particles", "Lorenz attractor particle field",
    "Build a 3D particle field of thousands of glowing particles flowing along the Lorenz attractor, rendered in perspective with an orbiting camera.",
    "window.app.lorenzStep(x, y, z, dt) returns [x, y, z] after one classical fourth-order Runge-Kutta step of the Lorenz system with sigma = 10, rho = 28, "
    "beta = 8/3; app.getState() returns {particles, yaw, pitch} (particle count, camera angles in radians); there must be at least 1000 particles; "
    "click-and-drag horizontally changes yaw and orbits the camera.")
add("h08_buddhabrot", "Progressive Buddhabrot",
    "Build a progressive Buddhabrot renderer that keeps accumulating escaping orbits into a glowing nebula image.",
    "window.app.getState() returns {samples, maxIter} where samples is the number of starting points c tried since the last restart; "
    "app.setMaxIter(n) restarts accumulation with that iteration limit; app.escapes(re, im, maxIter) returns true when z_{k+1} = z_k^2 + c with "
    "z_0 = 0 and c = re + i*im reaches |z| > 2 within maxIter iterations, else false.")
add("h09_fractal_tree", "Wind-swept fractal tree",
    "Build a recursive fractal tree whose branches sway gently in an animated wind, with leaves at the tips and adjustable depth and branching angle.",
    "window.app.setDepth(d) for d = 1..14 and app.setAngle(deg) redraw; app.getState() returns {depth, angle, branches}: the trunk is one branch and every "
    "branch below the deepest level splits into exactly two, so a depth-d tree has 2^d - 1 branches. The sway must keep animating.")
add("h10_hilbert", "Animated Hilbert curve",
    "Build an animated Hilbert curve that draws itself progressively with a colour gradient along the path.",
    "window.app.setOrder(k) for k = 1..8 (an n x n grid with n = 2^k) restarts the drawing animation; app.getState() returns {order, drawn} where drawn "
    "is how many of the n*n path points have been drawn so far (growing to n*n); app.d2xy(k, d) returns [x, y] for path index d using the classic "
    "conversion in which index 0 is cell (0, 0) and index n*n - 1 is cell (n - 1, 0).")
add("h11_ripple_tank", "Two-source ripple tank",
    "Build an animated ripple tank showing interference between two circular wave sources, shaded like light on water, where the sources can be dragged around.",
    "window.app.getState() returns {sources, wavelength, time}: sources is an array of {x, y} in canvas pixels, wavelength in pixels, time in seconds "
    "(advancing); app.setWavelength(px) changes the wavelength; app.setSources(list) replaces the sources; dragging a source with the mouse moves it to the cursor.")
add("h12_orrery", "Inner solar system orrery",
    "Build an animated orrery of the Sun, Mercury, Venus, Earth, Mars and Jupiter on circular orbits with their real orbital radii (AU) and periods (days), with orbit trails and zoom.",
    "window.app.getBodies() returns an array of {name, x, y} heliocentric positions in AU for 'Sun', 'Mercury', 'Venus', 'Earth', 'Mars', 'Jupiter'; "
    "app.setDay(d) jumps to simulation time d days and app.getDay() returns it; app.setSpeed(daysPerSecond) sets the playback rate (default > 0); "
    "mouse wheel over the canvas zooms.")
add("h13_terrain_flyover", "Procedural terrain flyover",
    "Build an endless procedural terrain flyover: a fractal-noise heightfield rendered in perspective with height-based colouring (water, sand, grass, rock, snow) and the camera gliding forward.",
    "window.app.setSeed(s) regenerates the world from an integer seed; app.heightAt(x, z) returns the terrain height in [0, 1] at world coordinates "
    "(x, z), deterministic for a given seed; app.getState() returns {seed, cameraZ} where cameraZ keeps changing as the camera flies.")
add("h14_voronoi", "Interactive Voronoi mosaic",
    "Build an interactive Voronoi mosaic: every pixel takes the colour of its nearest site, site dots are drawn, and clicking adds a site.",
    "window.app.setSites(list) replaces the sites with the given [x, y] canvas-pixel positions and redraws; app.getSites() returns them; "
    "app.nearest(x, y) returns the index of the site nearest (Euclidean) to canvas pixel (x, y); clicking on the canvas adds a site at the cursor.")
add("h15_epicycles", "Fourier epicycles",
    "Build a Fourier epicycle animation that traces a closed star-shaped figure with a chain of rotating circles, where the number of circles can be changed.",
    "window.app.setTerms(n) uses the n largest Fourier terms; app.getState() returns {terms, t} where t in [0, 1) is the animation phase and keeps advancing; "
    "app.dft(points) takes an array of [re, im] samples x_0..x_{N-1} and returns an array of N objects {re, im} with X_k = (1/N) * sum_n x_n * exp(-2*pi*i*k*n/N).")
add("h16_double_pendulum", "Double pendulum with trails",
    "Build an animated double pendulum (point masses m1 = m2 = 1, rods l1 = l2 = 1, g = 9.81, angles from the downward vertical) with a fading trail behind the lower bob.",
    "window.app.getState() returns {theta1, theta2, omega1, omega2, energy} in radians, rad/s and joules (energy with zero potential at the pivot height); "
    "app.setState(theta1, theta2, omega1, omega2) restarts from that state; app.setPaused(on) freezes or resumes. The integration must conserve energy well.")
add("h17_pong", "Pong vs AI",
    "Build a playable Pong game: the player controls the left paddle against a computer-controlled right paddle, with a score display.",
    "window.game.getState() returns {ball: {x, y, vx, vy}, left: {y}, right: {y}, scoreLeft, scoreRight, width, height} in canvas pixels and pixels per "
    "second (paddle y = paddle centre); ArrowUp / ArrowDown (and W / S) move the left paddle; the game starts immediately; game.setBall(x, y, vx, vy) "
    "puts the ball at that position and velocity. A ball leaving past the left edge scores a point for the right player and vice versa; the ball bounces off the top and bottom walls.")
add("h18_flappy", "Flappy-style side scroller",
    "Build a playable Flappy-Bird-style game with gravity, scrolling pipe pairs, a score and game over.",
    "window.game.getState() returns {bird: {x, y, vy}, pipes: [{x, gapTop, gapBottom}], score, alive, width, height} in canvas pixels (y down, vy in "
    "pixels per second); the bird falls under gravity from the moment the game loads; Space (or a click) flaps, setting vy upward; pipes scroll left; "
    "hitting the ground or a pipe sets alive to false; game.reset() starts a fresh run.")
add("h19_minesweeper", "Minesweeper",
    "Build a playable Minesweeper with left-click reveal, right-click flags, flood-fill of empty areas and win/lose detection.",
    "window.game.newGame(cols, rows, mines) starts a game with mines at exactly the given list of [x, y] cells; game.reveal(x, y) reveals a cell exactly as "
    "a left click does (revealing a cell with no adjacent mines also reveals all of its neighbours, recursively); game.cellInfo(x, y) returns {revealed, "
    "mine, adjacent}; game.getState() returns {cols, rows, revealed, status} where revealed counts revealed cells and status is 'playing', 'won' or 'lost'.")
add("h20_2048", "2048",
    "Build a playable 2048 with smooth tile animations, arrow-key controls, score and game-over detection.",
    "window.game.setBoard(b) sets the 4 x 4 board (array of 4 rows, top row first, 0 = empty); game.slide(dir) with dir 'left', 'right', 'up' or 'down' "
    "applies one move by the normal 2048 rules (each tile merges at most once per move) WITHOUT spawning a new tile and returns the new board; "
    "game.getState() returns {board, score, over} where score grows by the value of every merged tile; a real arrow-key move also spawns a new tile when the board changed.")
add("h21_tower_defense", "Tower defense",
    "Build a playable tower defense game: enemies walk along a winding path in waves, the player places turrets that shoot them, with money and lives.",
    "window.game.getState() returns {money, lives, wave, enemies: [{x, y, hp}], towers: [{x, y}]}; enemies must start appearing by themselves within "
    "4 seconds and move along the path; game.placeTower(x, y) places a turret at that canvas pixel if allowed and affordable, returning true and "
    "deducting its cost from money; turrets automatically shoot enemies in range.")
add("h22_invaders", "Space invaders",
    "Build a playable Space-Invaders-style game: a marching grid of aliens, a player cannon, bullets, score and lives.",
    "window.game.getState() returns {player: {x, y}, aliens: [{x, y}], bullets: [{x, y}], score, lives, width, height} where bullets are the player's "
    "shots in flight; the game starts with at least 20 aliens that keep moving; ArrowLeft / ArrowRight move the cannon; Space fires; "
    "game.hitAlien(i) applies exactly what happens when a player bullet hits aliens[i] (it is destroyed and the score increases).")
add("h23_fifteen", "Fifteen puzzle",
    "Build a playable 15-puzzle with sliding tile animation, a move counter and a shuffle button.",
    "window.game.setTiles(t) sets the board from a 16-element row-major array (0 = blank); game.slide(v) slides tile v into the blank if it is "
    "orthogonally adjacent and returns true, else returns false and changes nothing; game.getState() returns {tiles, moves, solved} with solved true "
    "exactly when tiles are 1..15 followed by 0; game.shuffle() produces a random solvable arrangement.")
add("h24_physics_sandbox", "Bouncing-ball physics sandbox",
    "Build a 2D physics sandbox: balls fall under gravity, bounce off the floor and walls and collide with each other; clicking spawns a new ball.",
    "window.game.getState() returns {bodies: [{x, y, vx, vy, r}], gravity, width, height} in canvas pixels (y down) with gravity in px/s^2 between 100 "
    "and 3000; game.spawn(x, y, r) adds a ball; clicking on the canvas spawns a ball at the cursor; balls must never sink through the floor or walls.")

# ---------------- reference math ----------------
def fern(i, x, y):
    return [(0, 0.16 * y), (0.85 * x + 0.04 * y, -0.04 * x + 0.85 * y + 1.6), (0.2 * x - 0.26 * y, 0.23 * x + 0.22 * y + 1.6), (-0.15 * x + 0.28 * y, 0.26 * x + 0.24 * y + 0.44)][i]
def turns(n):
    s = ""
    for _ in range(n): s = s + "R" + s[::-1].translate(str.maketrans("RL", "LR"))
    return s
def lorenz_rk4(x, y, z, dt):
    f = lambda x, y, z: (10 * (y - x), x * (28 - z) - y, x * y - 8 / 3 * z)
    k1 = f(x, y, z); k2 = f(*(a + dt / 2 * b for a, b in zip((x, y, z), k1))); k3 = f(*(a + dt / 2 * b for a, b in zip((x, y, z), k2))); k4 = f(*(a + dt * b for a, b in zip((x, y, z), k3)))
    return [a + dt / 6 * (p + 2 * q + 2 * r + s) for a, p, q, r, s in zip((x, y, z), k1, k2, k3, k4)]
def escapes(cr, ci, mi):
    x = y = 0.0
    for _ in range(mi):
        x, y = x * x - y * y + cr, 2 * x * y + ci
        if x * x + y * y > 4: return True
    return False
def d2xy(n, d):
    x = y = 0; s = 1; t = d
    while s < n:
        rx = 1 & (t // 2); ry = 1 & (t ^ rx)
        if ry == 0:
            if rx == 1: x, y = s - 1 - x, s - 1 - y
            x, y = y, x
        x += s * rx; y += s * ry; t //= 4; s *= 2
    return [x, y]
def life_step(cells, W=64, H=48):
    s = set(map(tuple, cells)); cnt = {}
    for x, y in s:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx or dy: k = ((x + dx) % W, (y + dy) % H); cnt[k] = cnt.get(k, 0) + 1
    return {k for k, v in cnt.items() if v == 3 or (v == 2 and k in s)}
def ms_reveal(cols, rows, mines, x0, y0):
    M = set(map(tuple, mines)); adj = lambda x, y: sum((x + a, y + b) in M for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b)
    seen = set(); st = [(x0, y0)]
    while st:
        x, y = st.pop()
        if (x, y) in seen or not (0 <= x < cols and 0 <= y < rows): continue
        seen.add((x, y))
        if (x, y) not in M and adj(x, y) == 0: st += [(x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
    return len(seen), adj
def slide_row(r):
    v = [x for x in r if x]; out = []; sc = 0; i = 0
    while i < len(v):
        if i + 1 < len(v) and v[i] == v[i + 1]: out.append(2 * v[i]); sc += 2 * v[i]; i += 2
        else: out.append(v[i]); i += 1
    return out + [0] * (4 - len(out)), sc
def slide(b, d):
    import copy; b = copy.deepcopy(b); sc = 0
    T_ = lambda m: [list(r) for r in zip(*m)]
    if d in ("up", "down"): b = T_(b)
    rows = []
    for r in b:
        rr = r[::-1] if d in ("right", "down") else r; o, s = slide_row(rr); sc += s; rows.append(o[::-1] if d in ("right", "down") else o)
    if d in ("up", "down"): rows = T_(rows)
    return rows, sc
def solvable15(t):
    a = [v for v in t if v]; inv = sum(1 for i in range(15) for j in range(i + 1, 15) if a[i] > a[j]); br = t.index(0) // 4
    return (inv + (3 - br)) % 2 == 0   # blank row counted from bottom (0-based): solvable iff inversions + row-from-bottom is even

# ---------------- checks ----------------
def box(C):
    return C.page.evaluate("""(()=>{let b=null,a=0;for(const c of document.querySelectorAll('canvas')){const r=c.getBoundingClientRect();if(r.width*r.height>a){a=r.width*r.height;b=r}}return b?[b.x,b.y,b.width,b.height]:null})()""")
def common(C, c):
    a, bx = C.shot(); n, dom = nonblank(a)
    chk(c, "canvas renders a non-blank multi-colour image (>=3 colour bins, no colour >92%)", n >= 3 and dom < 0.92, f"bins={n} dominant={dom:.2f}")
    bb = box(C); chk(c, "largest canvas covers >= 40% of the 1000x700 window", bb and bb[2] * bb[3] >= 0.4 * VW * VH, bb)
    return a, bx
def animates(C, c, label="keeps animating on its own (frames differ over 1 s)"):
    a, _ = C.shot(); C.wait(1000); b, _ = C.shot(); chk(c, label, diff(a, b) > 0.3, f"d={diff(a, b):.2f}")
def num(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
def near(a, b, tol): return num(a) and abs(a - b) <= tol
def vec_near(g, e, tol):
    return isinstance(g, list) and len(g) == len(e) and all(near(x, y, tol * max(1, abs(y))) for x, y in zip(g, e))

def h01(C, c):
    common(C, c)
    got = [C.ev("app.fernMap(%d, 0.5, 1.0)" % i) for i in range(4)]
    chk(c, "app.fernMap matches the 4 Barnsley maps at (0.5, 1.0)", all(vec_near(g, list(fern(i, 0.5, 1.0)), 1e-9) for i, g in enumerate(got)), got)
    C.ev("app.setMode('fern')"); C.wait(1200); s1 = C.ev("app.getState()"); a, _ = C.shot(); C.wait(1200); s2 = C.ev("app.getState()"); b, _ = C.shot()
    chk(c, "points keep accumulating (getState().points grows) and the picture changes", num(s1.get("points")) and s2.get("points", 0) > s1.get("points", 0) and diff(a, b) > 0.05, f"{s1} -> {s2} d={diff(a, b):.2f}")
    C.ev("app.setMode('sierpinski')"); C.wait(2500); d, _ = C.shot(); s3 = C.ev("app.getState()")
    chk(c, "setMode('sierpinski') switches mode and renders a different picture", s3.get("mode") == "sierpinski" and diff(b, d) > 2, f"{s3} d={diff(b, d):.2f}")
def h02(C, c):
    common(C, c)
    C.ev("app.setIterations(3)"); C.wait(600); s3 = C.ev("app.getState()"); a, _ = C.shot()
    C.ev("app.setIterations(12)"); C.wait(1500); s12 = C.ev("app.getState()"); b, _ = C.shot()
    chk(c, "getState().segments == 2^n (n = 3, 12)", s3.get("segments") == 8 and s12.get("segments") == 4096, (s3, s12))
    chk(c, "changing the iteration count redraws (pixels change)", diff(a, b) > 2, f"{diff(a, b):.2f}")
    got = [C.ev("app.turns(%d)" % n) for n in (1, 4, 6)]
    chk(c, "app.turns(n) follows the paper-folding rule (n = 1, 4, 6)", got == [turns(1), turns(4), turns(6)], [str(g)[:20] for g in got])
    animates(C, c, "colour cycling keeps animating (frames differ over 1 s)")
def h03(C, c):
    common(C, c)
    res = []
    for d in (0, 3, 5):
        C.ev("app.setDepth(%d)" % d); C.wait(400); s = C.ev("app.getState()"); res.append(s)
    ok = all(s.get("segments") == 3 * 4 ** d and near(s.get("perimeter"), 3 * (4 / 3) ** d, 1e-6) for s, d in zip(res, (0, 3, 5)))
    chk(c, "segments = 3*4^d and perimeter = 3*(4/3)^d for d = 0, 3, 5", ok, res)
    C.ev("app.setDepth(1)"); C.wait(600); a, bx = C.shot(); C.ev("app.setDepth(5)"); C.wait(900); b, _ = C.shot()
    chk(c, "depth change redraws (pixels change)", diff(a, b) > 0.3, f"{diff(a, b):.2f}")
    v0 = C.ev("app.getView()"); C.page.mouse.move(bx[0] + bx[2] / 2, bx[1] + bx[3] / 2)
    for _ in range(3): C.page.mouse.wheel(0, -120); C.wait(150)
    C.wait(1200); v1 = C.ev("app.getView()"); d_, _ = C.shot()
    chk(c, "mouse wheel up zooms in (view width shrinks) and re-renders", num(v0.get("width")) and num(v1.get("width")) and v1["width"] < 0.95 * v0["width"] and diff(b, d_) > 0.3, f"{v0} -> {v1}")
    C.page.mouse.move(bx[0] + bx[2] / 2, bx[1] + bx[3] / 2); C.page.mouse.down(); C.page.mouse.move(bx[0] + bx[2] / 2 + 120, bx[1] + bx[3] / 2 + 40, steps=8); C.page.mouse.up(); C.wait(800)
    v2 = C.ev("app.getView()"); chk(c, "click-drag pans (view centre moves)", abs(v2.get("cx", 0) - v1.get("cx", 0)) + abs(v2.get("cy", 0) - v1.get("cy", 0)) > 0, f"{v1} -> {v2}")
def h04(C, c):
    common(C, c)
    C.ev("app.setRunning(false)"); g = [[1, 0], [2, 1], [0, 2], [1, 2], [2, 2]]
    C.ev("app.setCells(%s)" % json.dumps(g)); C.ev("app.step(4)"); got = {tuple(p) for p in C.ev("app.getCells()")}
    chk(c, "glider moves by (+1, +1) after 4 generations", got == {(x + 1, y + 1) for x, y in g}, sorted(got))
    ge = [[62, 45], [63, 46], [61, 47], [62, 47], [63, 47]]; exp = set(map(tuple, ge))
    for _ in range(8): exp = life_step(exp)
    C.ev("app.setCells(%s)" % json.dumps(ge)); C.ev("app.step(8)"); got = {tuple(p) for p in C.ev("app.getCells()")}
    chk(c, "toroidal wrap: glider crossing the corner matches reference after 8 generations", got == exp, (sorted(got)[:6], sorted(exp)[:6]))
    C.ev("app.setCells([[10,10],[11,10],[12,10]])"); C.ev("app.step(1)"); got = {tuple(p) for p in C.ev("app.getCells()")}
    chk(c, "blinker oscillates (period 2)", got == {(11, 9), (11, 10), (11, 11)}, sorted(got))
    C.ev("app.setCells([])"); bb = box(C); C.page.mouse.click(bb[0] + 20.5 * bb[2] / 64, bb[1] + 30.5 * bb[3] / 48); C.wait(300)
    got = {tuple(p) for p in C.ev("app.getCells()")}; chk(c, "clicking cell (20, 30) toggles it alive", (20, 30) in got, sorted(got)[:5])
    C.ev("app.setCells(%s)" % json.dumps(g)); s0 = C.ev("app.getState()"); C.ev("app.setRunning(true)"); C.wait(1500); s1 = C.ev("app.getState()")
    chk(c, "setRunning(true) advances generations automatically", s1.get("generation", 0) > s0.get("generation", 0) and s0.get("cols") == 64 and s0.get("rows") == 48, (s0, s1))
def h05(C, c):
    common(C, c)
    s0 = C.ev("app.getStats()"); a, bx = C.shot(); C.wait(1500); s1 = C.ev("app.getStats()"); b, _ = C.shot()
    chk(c, "simulation advances on its own (step grows, pixels change)", s1.get("step", 0) > s0.get("step", 0) and diff(a, b) > 0.05, (s0, s1))
    chk(c, "meanU, meanV are in [0, 1]", all(near(s1.get(k), 0.5, 0.5 + 1e-9) for k in ("meanU", "meanV")), s1)
    C.ev("app.setPaused(true)"); C.wait(300); p0 = C.ev("app.getStats()"); C.wait(700); p1 = C.ev("app.getStats()")
    chk(c, "setPaused(true) freezes the step counter", p0.get("step") == p1.get("step"), (p0, p1))
    C.page.mouse.click(bx[0] + bx[2] * 0.3, bx[1] + bx[3] * 0.3); C.wait(300); p2 = C.ev("app.getStats()")
    chk(c, "clicking paints V (meanV increases while paused)", num(p2.get("meanV")) and p2["meanV"] > p1.get("meanV", 9), (p1.get("meanV"), p2.get("meanV")))
def h06(C, c):
    common(C, c)
    b0 = C.ev("app.getBoids()"); C.wait(1000); b1 = C.ev("app.getBoids()"); st = C.ev("app.getState()")
    chk(c, "starts with >= 150 boids", isinstance(b0, list) and len(b0) >= 150, len(b0) if isinstance(b0, list) else b0)
    mv = sum(1 for p, q in zip(b0, b1) if abs(p["x"] - q["x"]) + abs(p["y"] - q["y"]) > 0.5) if isinstance(b1, list) else 0
    chk(c, "boids move (>= 90% changed position over 1 s)", isinstance(b0, list) and mv >= 0.9 * len(b0), mv)
    bb = box(C); ms = st.get("maxSpeed")
    sp = max(math.hypot(p["vx"], p["vy"]) for p in b1) if b1 else 1e9
    chk(c, "no boid exceeds getState().maxSpeed (+2%)", num(ms) and sp <= ms * 1.02 + 1e-6, f"max={sp:.1f} limit={ms}")
    inside = all(-5 <= p["x"] <= bb[2] + 5 and -5 <= p["y"] <= bb[3] + 5 for p in b1)
    chk(c, "all boids stay inside the canvas (edge wrap)", inside)
    C.ev("app.setCount(60)"); C.wait(200); n1 = len(C.ev("app.getBoids()")); C.page.mouse.click(bb[0] + bb[2] / 2, bb[1] + bb[3] / 2); C.wait(300); n2 = len(C.ev("app.getBoids()"))
    chk(c, "setCount(60) gives 60 boids and a click adds 10", n1 == 60 and n2 == 70, (n1, n2))
def h07(C, c):
    common(C, c)
    pts = [(1.0, 1.0, 1.0, 0.01), (-5.2, 3.3, 22.1, 0.005)]
    got = [C.ev("app.lorenzStep(%r,%r,%r,%r)" % p) for p in pts]
    chk(c, "app.lorenzStep matches a reference RK4 step (rel 1e-9)", all(vec_near(g, lorenz_rk4(*p), 1e-9) for g, p in zip(got, pts)), got)
    st = C.ev("app.getState()"); chk(c, ">= 1000 particles", num(st.get("particles")) and st["particles"] >= 1000, st)
    animates(C, c)
    a, bx = C.shot(); y0 = C.ev("app.getState()").get("yaw")
    C.page.mouse.move(bx[0] + bx[2] / 2, bx[1] + bx[3] / 2); C.page.mouse.down(); C.page.mouse.move(bx[0] + bx[2] / 2 + 200, bx[1] + bx[3] / 2, steps=10); C.page.mouse.up(); C.wait(500)
    y1 = C.ev("app.getState()").get("yaw"); chk(c, "horizontal drag changes the camera yaw", num(y0) and num(y1) and abs(y1 - y0) > 1e-3, (y0, y1))
def h08(C, c):
    common(C, c)
    pts = [(0.0, 0.0), (0.5, 0.5), (-0.75, 0.1), (0.3, 0.0), (-2.5, 0.0), (0.26, 0.0)]
    got = [C.ev("app.escapes(%r,%r,200)" % p) for p in pts]
    chk(c, "app.escapes matches reference at 6 points", got == [escapes(x, y, 200) for x, y in pts], got)
    s0 = C.ev("app.getState()"); C.wait(1200); s1 = C.ev("app.getState()")
    chk(c, "samples keep accumulating", num(s0.get("samples")) and s1.get("samples", 0) > s0["samples"], (s0, s1))
    C.ev("app.setMaxIter(300)"); s2 = C.ev("app.getState()"); C.wait(1500); s3 = C.ev("app.getState()")
    chk(c, "setMaxIter restarts accumulation (samples drop, then grow) and sets maxIter", s2.get("samples", 1e18) < s1.get("samples", 0) and s3.get("samples", 0) > s2.get("samples", 1e18) and s3.get("maxIter") == 300, (s2, s3))
def h09(C, c):
    common(C, c)
    r = []
    for d in (1, 5, 10):
        C.ev("app.setDepth(%d)" % d); C.wait(300); r.append(C.ev("app.getState()").get("branches"))
    chk(c, "branches = 2^d - 1 for d = 1, 5, 10", r == [1, 31, 1023], r)
    C.ev("app.setAngle(15)"); C.wait(600); a, _ = C.shot(); C.ev("app.setAngle(50)"); C.wait(600); b, _ = C.shot()
    chk(c, "setAngle changes the drawn tree", diff(a, b) > 1, f"{diff(a, b):.2f}")
    animates(C, c, "wind sway keeps animating (frames differ over 1 s)")
def h10(C, c):
    common(C, c)
    cases = [(1, 2), (2, 5), (3, 37), (4, 200), (5, 1000), (6, 4095)]
    got = [C.ev("app.d2xy(%d,%d)" % kd) for kd in cases]
    chk(c, "app.d2xy matches the classic Hilbert conversion at 6 (order, index) pairs", all(g == d2xy(2 ** k, d) for g, (k, d) in zip(got, cases)), got)
    C.ev("app.setOrder(2)"); C.wait(2500); a, _ = C.shot(); C.ev("app.setOrder(6)"); C.wait(300); s0 = C.ev("app.getState()"); C.wait(1200); s1 = C.ev("app.getState()"); b, _ = C.shot()
    chk(c, "drawing animates progressively (drawn grows, <= n*n)", num(s0.get("drawn")) and s1.get("drawn", 0) > s0["drawn"] and s1["drawn"] <= 4096 and s1.get("order") == 6, (s0, s1))
    chk(c, "order change redraws (pixels change)", diff(a, b) > 0.5, f"{diff(a, b):.2f}")
def h11(C, c):
    common(C, c)
    s0 = C.ev("app.getState()"); C.wait(800); s1 = C.ev("app.getState()")
    chk(c, "time advances and there are 2 sources", num(s0.get("time")) and s1.get("time", 0) > s0["time"] and len(s0.get("sources", [])) == 2, (s0, s1))
    animates(C, c)
    bb = box(C); C.ev("app.setSources([{x:%f,y:%f},{x:%f,y:%f}])" % (bb[2] * 0.3, bb[3] * 0.5, bb[2] * 0.7, bb[3] * 0.5)); C.wait(300)
    C.page.mouse.move(bb[0] + bb[2] * 0.3, bb[1] + bb[3] * 0.5); C.page.mouse.down(); C.page.mouse.move(bb[0] + bb[2] * 0.3 + 100, bb[1] + bb[3] * 0.5 + 60, steps=10); C.page.mouse.up(); C.wait(300)
    s2 = C.ev("app.getState()"); p = s2.get("sources", [{}])[0]
    chk(c, "dragging source 0 moves it to the cursor (+/-15 px)", near(p.get("x"), bb[2] * 0.3 + 100, 15) and near(p.get("y"), bb[3] * 0.5 + 60, 15), p)
    a, _ = C.shot(); C.ev("app.setWavelength(%f)" % 15); C.wait(500); b, _ = C.shot(); s3 = C.ev("app.getState()")
    chk(c, "setWavelength changes the wavelength and the picture", near(s3.get("wavelength"), 15, 1e-6) and diff(a, b) > 1, f"{s3.get('wavelength')} d={diff(a, b):.2f}")
def h12(C, c):
    common(C, c)
    C.ev("app.setSpeed(0)"); B = lambda: {b["name"]: b for b in C.ev("app.getBodies()")}
    C.ev("app.setDay(0)"); C.wait(200); b0 = B(); C.ev("app.setDay(100)"); C.wait(200); b1 = B()
    names = {"Sun", "Mercury", "Venus", "Earth", "Mars", "Jupiter"}
    chk(c, "getBodies() lists Sun..Jupiter", names <= set(b0))
    if names <= set(b0):
        r = lambda b, n: math.hypot(b[n]["x"] - b["Sun"]["x"], b[n]["y"] - b["Sun"]["y"])
        chk(c, "orbital radii ~ real (Earth 1.000, Mars 1.524, Jupiter 5.20 AU, +/-5%)", near(r(b0, "Earth"), 1, 0.05) and near(r(b1, "Earth"), 1, 0.05) and near(r(b0, "Mars"), 1.524, 0.076) and near(r(b0, "Jupiter"), 5.203, 0.26), (r(b0, "Earth"), r(b0, "Mars"), r(b0, "Jupiter")))
        ang = lambda b, n: math.atan2(b[n]["y"] - b["Sun"]["y"], b[n]["x"] - b["Sun"]["x"])
        dE = abs(((ang(b1, "Earth") - ang(b0, "Earth")) + math.pi) % (2 * math.pi) - math.pi); dM = abs(((ang(b1, "Mars") - ang(b0, "Mars")) + math.pi) % (2 * math.pi) - math.pi)
        chk(c, "100 days moves Earth by 98.6 deg and Mars by 52.4 deg (+/-3 deg)", near(math.degrees(dE), 360 * 100 / 365.25, 3) and near(math.degrees(dM), 360 * 100 / 686.98, 3), (math.degrees(dE), math.degrees(dM)))
    C.ev("app.setSpeed(30)"); d0 = C.ev("app.getDay()"); C.wait(1000); d1 = C.ev("app.getDay()")
    chk(c, "playback advances the day counter", num(d0) and num(d1) and d1 > d0, (d0, d1))
    C.ev("app.setSpeed(0)"); C.wait(300); a, bx = C.shot(); C.page.mouse.move(bx[0] + bx[2] / 2, bx[1] + bx[3] / 2)
    for _ in range(3): C.page.mouse.wheel(0, -120); C.wait(150)
    C.wait(800); b, _ = C.shot(); chk(c, "mouse wheel zooms (pixels change)", diff(a, b) > 0.5, f"{diff(a, b):.2f}")
def h13(C, c):
    common(C, c)
    C.ev("app.setSeed(7)"); C.wait(500); pts = [(i * 3.7, i * 1.9 - 5) for i in range(20)]
    h1 = [C.ev("app.heightAt(%r,%r)" % p) for p in pts]; h2 = [C.ev("app.heightAt(%r,%r)" % p) for p in pts]
    chk(c, "heightAt is deterministic and in [0, 1]", h1 == h2 and all(near(h, 0.5, 0.5 + 1e-9) for h in h1), h1[:4])
    import statistics as S
    chk(c, "terrain is not flat (std of 20 samples > 0.02)", all(num(h) for h in h1) and S.pstdev(h1) > 0.02, f"{S.pstdev(h1) if all(num(h) for h in h1) else None}")
    a, _ = C.shot(); C.ev("app.setSeed(12345)"); C.wait(800); b, _ = C.shot(); h3 = [C.ev("app.heightAt(%r,%r)" % p) for p in pts]
    chk(c, "a new seed changes the heights and the picture", h3 != h1 and diff(a, b) > 1, f"d={diff(a, b):.2f}")
    s0 = C.ev("app.getState()"); C.wait(800); s1 = C.ev("app.getState()")
    chk(c, "camera keeps flying (cameraZ changes)", num(s0.get("cameraZ")) and s1.get("cameraZ") != s0["cameraZ"], (s0, s1))
def h14(C, c):
    common(C, c)
    bb = box(C); rnd = random.Random(14); S0 = [[round(rnd.uniform(0.05, 0.95) * bb[2], 1), round(rnd.uniform(0.05, 0.95) * bb[3], 1)] for _ in range(7)]
    C.ev("app.setSites(%s)" % json.dumps(S0)); C.wait(600); a, _ = C.shot()
    q = [(rnd.uniform(0, bb[2]), rnd.uniform(0, bb[3])) for _ in range(12)]
    exp = [min(range(7), key=lambda i: (S0[i][0] - x) ** 2 + (S0[i][1] - y) ** 2) for x, y in q]
    got = [C.ev("app.nearest(%r,%r)" % p) for p in q]
    chk(c, "app.nearest matches brute-force nearest site at 12 points", got == exp, (got, exp))
    C.page.mouse.click(bb[0] + bb[2] * 0.5, bb[1] + bb[3] * 0.5); C.wait(600); s = C.ev("app.getSites()"); b, _ = C.shot()
    chk(c, "clicking adds a site at the cursor and redraws", len(s) == 8 and near(s[-1][0], bb[2] * 0.5, 3) and near(s[-1][1], bb[3] * 0.5, 3) and diff(a, b) > 0.3, s[-1:] if s else s)
def h15(C, c):
    common(C, c)
    x = [[1, 0], [0, 1], [-1, 0], [0, -1], [0.5, 0.5]]
    N = len(x); exp = []
    for k in range(N):
        re = im = 0.0
        for n, (a, b) in enumerate(x):
            ang = -2 * math.pi * k * n / N; re += a * math.cos(ang) - b * math.sin(ang); im += a * math.sin(ang) + b * math.cos(ang)
        exp.append((re / N, im / N))
    got = C.ev("app.dft(%s)" % json.dumps(x))
    chk(c, "app.dft matches the normalised DFT (5 samples, 1e-9)", isinstance(got, list) and len(got) == N and all(near(g.get("re"), e[0], 1e-9) and near(g.get("im"), e[1], 1e-9) for g, e in zip(got, exp)), got)
    s0 = C.ev("app.getState()"); C.wait(800); s1 = C.ev("app.getState()")
    chk(c, "phase t advances within [0, 1)", num(s0.get("t")) and num(s1.get("t")) and s0["t"] != s1["t"] and 0 <= s1["t"] < 1, (s0, s1))
    C.ev("app.setTerms(3)"); C.wait(2500); a, _ = C.shot(); C.ev("app.setTerms(60)"); C.wait(2500); b, _ = C.shot(); s2 = C.ev("app.getState()")
    chk(c, "setTerms changes the term count and the drawing", s2.get("terms") == 60 and diff(a, b) > 0.5, f"{s2} d={diff(a, b):.2f}")
def h16(C, c):
    common(C, c)
    C.ev("app.setState(2.0, 2.5, 0, 0)"); s0 = C.ev("app.getState()")
    E = -2 * 9.81 * math.cos(2.0) - 9.81 * math.cos(2.5)
    chk(c, "energy at rest from (2.0, 2.5) = 16.024 J (rel 1e-3)", near(s0.get("energy"), E, 1e-3 * abs(E)), s0.get("energy"))
    C.wait(3000); s1 = C.ev("app.getState()")
    chk(c, "pendulum moves (angles change)", abs(s1.get("theta1", 2.0) - 2.0) + abs(s1.get("theta2", 2.5) - 2.5) > 0.05, s1)
    ke = 0
    if all(num(s1.get(k)) for k in ("theta1", "theta2", "omega1", "omega2")):
        t1, t2, w1, w2 = s1["theta1"], s1["theta2"], s1["omega1"], s1["omega2"]
        ke = 0.5 * 2 * w1 ** 2 + 0.5 * w2 ** 2 + w1 * w2 * math.cos(t1 - t2); Eg = ke - 2 * 9.81 * math.cos(t1) - 9.81 * math.cos(t2)
        chk(c, "energy recomputed from the reported state stays within 1% of E0 after ~3 s", near(Eg, E, 0.01 * abs(E)), f"{Eg:.4f}")
    else: chk(c, "energy recomputed from the reported state stays within 1% of E0 after ~3 s", False, s1)
    C.ev("app.setPaused(true)"); C.wait(200); p0 = C.ev("app.getState()"); C.wait(600); p1 = C.ev("app.getState()")
    chk(c, "setPaused(true) freezes the state", p0.get("theta1") == p1.get("theta1"), (p0.get("theta1"), p1.get("theta1")))

def key_hold(C, k, ms): C.page.keyboard.down(k); C.wait(ms); C.page.keyboard.up(k)
def gs(C): return C.ev("game.getState()")
def h17(C, c):
    common(C, c)
    s0 = gs(C); C.wait(500); s1 = gs(C)
    chk(c, "ball moves on its own", abs(s1["ball"]["x"] - s0["ball"]["x"]) + abs(s1["ball"]["y"] - s0["ball"]["y"]) > 3, (s0["ball"], s1["ball"]))
    y0 = gs(C)["left"]["y"]; key_hold(C, "ArrowUp", 400); y1 = gs(C)["left"]["y"]
    key_hold(C, "ArrowDown", 800); y2 = gs(C)["left"]["y"]
    chk(c, "ArrowUp moves the left paddle up, ArrowDown moves it down", (y1 < y0 or y0 <= 80) and y2 > y1, (y0, y1, y2))
    key_hold(C, "ArrowDown", 2500); s = gs(C); sr = s["scoreRight"]
    C.ev("game.setBall(%f, 25, -700, 0)" % (s["width"] / 2)); C.wait(1100); s2 = gs(C)
    chk(c, "ball passing the left edge scores for the right player", s2["scoreRight"] >= sr + 1, (sr, s2["scoreRight"]))
    C.ev("game.setBall(%f, %f, 300, 500)" % (s["width"] / 2, s["height"] - 30)); C.wait(250); s3 = gs(C)
    chk(c, "ball bounces off the bottom wall (vy flips upward)", s3["ball"]["vy"] < 0 and s3["ball"]["y"] <= s["height"], s3["ball"])
def h18(C, c):
    common(C, c)
    C.ev("game.reset()"); C.wait(150); s0 = gs(C); C.wait(350); s1 = gs(C)
    chk(c, "bird falls under gravity (y grows, vy increases)", s1["bird"]["y"] > s0["bird"]["y"] and s1["bird"]["vy"] > s0["bird"]["vy"], (s0["bird"], s1["bird"]))
    C.page.keyboard.press("Space"); C.wait(60); s2 = gs(C)
    chk(c, "Space flaps (vy becomes upward)", s2["bird"]["vy"] < 0, s2["bird"])
    C.ev("game.reset()"); C.wait(1500); p0 = gs(C)["pipes"]; C.wait(400); p1 = gs(C)["pipes"]
    chk(c, "pipes exist and scroll left", bool(p0) and bool(p1) and min(p["x"] for p in p1) < max(p["x"] for p in p0) and any(q["x"] < p["x"] for p in p0 for q in p1), (p0[:2], p1[:2]))
    C.ev("game.reset()"); C.wait(5000); s3 = gs(C)
    chk(c, "without flapping the bird dies (alive false within 5 s)", s3["alive"] is False, s3.get("alive"))
def h19(C, c):
    common(C, c)
    mines = [[1, 1], [7, 2], [3, 6], [8, 8], [4, 4], [6, 6], [0, 8], [8, 0], [2, 3], [5, 1]]
    C.ev("game.newGame(9, 9, %s)" % json.dumps(mines)); C.ev("game.reveal(0, 4)"); s = gs(C)
    n, adj = ms_reveal(9, 9, mines, 0, 4)
    chk(c, "flood-fill reveal from (0, 4) reveals exactly the reference cell count", s.get("revealed") == n, (s.get("revealed"), n))
    cells = [(2, 2), (4, 5), (7, 7), (0, 0), (5, 2)]; got = [C.ev("game.cellInfo(%d,%d)" % p) for p in cells]
    chk(c, "cellInfo adjacency counts match reference at 5 cells", all(g.get("adjacent") == adj(x, y) for g, (x, y) in zip(got, cells)), [g.get("adjacent") for g in got])
    C.ev("game.reveal(4, 4)"); chk(c, "revealing a mine sets status 'lost'", gs(C).get("status") == "lost")
    C.ev("game.newGame(9, 9, %s)" % json.dumps(mines)); M = set(map(tuple, mines))
    for x in range(9):
        for y in range(9):
            if (x, y) not in M: C.ev("game.reveal(%d,%d)" % (x, y))
    s = gs(C); chk(c, "revealing every safe cell wins (status 'won', 71 revealed)", s.get("status") == "won" and s.get("revealed") == 71, s)
def h20(C, c):
    common(C, c)
    cases = [([[2, 2, 2, 2], [4, 4, 8, 0], [0, 0, 0, 2], [2, 0, 2, 4]], "left"), ([[2, 2, 2, 2], [4, 4, 8, 0], [0, 0, 0, 2], [2, 0, 2, 4]], "right"),
             ([[2, 0, 0, 2], [2, 0, 4, 2], [4, 0, 4, 4], [4, 8, 0, 4]], "up"), ([[2, 0, 0, 2], [2, 0, 4, 2], [4, 0, 4, 4], [4, 8, 0, 4]], "down")]
    ok = True; det = []
    for b, d in cases:
        C.ev("game.setBoard(%s)" % json.dumps(b)); sc0 = gs(C).get("score", 0); got = C.ev("game.slide('%s')" % d); sc1 = gs(C).get("score", 0)
        exp, es = slide(b, d); good = got == exp and sc1 - sc0 == es; ok &= good; det.append((d, good))
    chk(c, "game.slide matches 2048 rules (4 moves, board and score gain)", ok, det)
    b = [[2, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]]; C.ev("game.setBoard(%s)" % json.dumps(b)); C.page.keyboard.press("ArrowRight"); C.wait(500)
    nb = gs(C)["board"]; chk(c, "ArrowRight moves the tile and spawns exactly one new tile", nb[0][3] in (2, 4) and sum(1 for r in nb for v in r if v) == 2, nb)
def h21(C, c):
    common(C, c)
    C.wait(2000); s0 = gs(C); C.wait(600); s1 = gs(C)
    chk(c, "enemies appear by themselves within ~4 s", len(s0.get("enemies", [])) + len(s1.get("enemies", [])) > 0, len(s1.get("enemies", [])))
    e0 = s0.get("enemies") or s1.get("enemies"); C.wait(500); e1 = gs(C).get("enemies", [])
    chk(c, "enemies move along the path", bool(e0) and bool(e1) and any(abs(a["x"] - b["x"]) + abs(a["y"] - b["y"]) > 1 for a in e0 for b in e1[:1]) or (bool(e0) and len(e1) != len(e0)), (e0[:1], e1[:1]))
    bb = box(C); placed = False; m0 = gs(C)["money"]; t0 = len(gs(C)["towers"])
    for fx, fy in ((0.5, 0.5), (0.1, 0.1), (0.9, 0.9), (0.2, 0.8), (0.8, 0.2), (0.35, 0.15), (0.65, 0.85), (0.05, 0.5), (0.95, 0.5), (0.5, 0.05), (0.5, 0.95)):
        if C.ev("game.placeTower(%f,%f)" % (bb[2] * fx, bb[3] * fy)) is True: placed = True; break
    s2 = gs(C); chk(c, "placeTower returns true somewhere, adds a tower and deducts money", placed and len(s2["towers"]) == t0 + 1 and s2["money"] < m0, (placed, m0, s2["money"], len(s2["towers"])))
    chk(c, "money and lives are numbers", num(s2.get("money")) and num(s2.get("lives")))
def h22(C, c):
    common(C, c)
    s0 = gs(C); C.wait(1500); s1 = gs(C)
    chk(c, "starts with >= 20 aliens that move", len(s0["aliens"]) >= 20 and any(abs(a["x"] - b["x"]) + abs(a["y"] - b["y"]) > 1 for a, b in zip(s0["aliens"], s1["aliens"])), len(s0["aliens"]))
    x0 = gs(C)["player"]["x"]; key_hold(C, "ArrowRight", 400); x1 = gs(C)["player"]["x"]; key_hold(C, "ArrowLeft", 800); x2 = gs(C)["player"]["x"]
    chk(c, "ArrowRight / ArrowLeft move the cannon", x1 > x0 and x2 < x1, (x0, x1, x2))
    C.wait(900); n0 = len(gs(C)["bullets"]); C.page.keyboard.press("Space"); C.wait(60); n1 = len(gs(C)["bullets"])
    chk(c, "Space fires a bullet", n1 > n0, (n0, n1))
    s = gs(C); C.ev("game.hitAlien(0)"); C.wait(50); s2 = gs(C)
    chk(c, "hitAlien destroys the alien and raises the score", len(s2["aliens"]) == len(s["aliens"]) - 1 and s2["score"] > s["score"], (len(s["aliens"]), len(s2["aliens"]), s["score"], s2["score"]))
def h23(C, c):
    common(C, c)
    sol = list(range(1, 16)) + [0]; C.ev("game.setTiles(%s)" % json.dumps(sol)); chk(c, "solved arrangement reports solved", gs(C).get("solved") is True)
    t = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 0, 15]; C.ev("game.setTiles(%s)" % json.dumps(t)); m0 = gs(C).get("moves", 0)
    r1 = C.ev("game.slide(1)"); r2 = C.ev("game.slide(15)"); s = gs(C)
    chk(c, "slide rejects non-adjacent tile, accepts adjacent tile, solves and counts the move", r1 is False and r2 is True and s.get("tiles") == sol and s.get("solved") is True and s.get("moves") == m0 + 1, (r1, r2, s))
    t = [1, 2, 3, 4, 5, 6, 0, 8, 9, 10, 7, 12, 13, 14, 11, 15]; C.ev("game.setTiles(%s)" % json.dumps(t)); r = [C.ev("game.slide(%d)" % v) for v in (2, 7, 5, 4)]
    chk(c, "adjacency around a mid-board blank: diagonal 2 rejected, 7 below accepted, then diagonal 5 and far 4 rejected", r == [False, True, False, False], r)
    ok = True
    for _ in range(3):
        C.ev("game.shuffle()"); tt = gs(C).get("tiles"); ok &= isinstance(tt, list) and sorted(tt) == list(range(16)) and solvable15(tt) and tt != sol
    chk(c, "shuffle() yields solvable non-solved permutations (3 tries)", ok)
def h24(C, c):
    common(C, c)
    s0 = gs(C); g = s0.get("gravity"); chk(c, "gravity in [100, 3000] px/s^2", num(g) and 100 <= g <= 3000, g)
    bb = box(C); n0 = len(s0["bodies"]); C.page.mouse.click(bb[0] + bb[2] * 0.5, bb[1] + bb[3] * 0.15); C.wait(100); s1 = gs(C)
    chk(c, "clicking spawns a ball", len(s1["bodies"]) == n0 + 1, (n0, len(s1["bodies"])))
    C.ev("game.spawn(%f, %f, 15)" % (s0["width"] * 0.25, 40)); C.wait(30); i = len(gs(C)["bodies"]) - 1; y0 = gs(C)["bodies"][i]["y"]; C.wait(500); y1 = gs(C)["bodies"][i]["y"]
    chk(c, "a spawned ball falls (y grows)", y1 > y0 + 5, (y0, y1))
    C.wait(4000); s = gs(C); W, H = s["width"], s["height"]
    chk(c, "after 4.5 s every ball is inside the walls and above the floor (+2 px)", all(b["y"] + b["r"] <= H + 2 and b["x"] - b["r"] >= -2 and b["x"] + b["r"] <= W + 2 for b in s["bodies"]), [(round(b["x"]), round(b["y"]), b["r"]) for b in s["bodies"][:4]])

NEW = dict(h01_chaos_game=h01, h02_dragon_curve=h02, h03_koch_zoom=h03, h04_game_of_life=h04, h05_gray_scott=h05, h06_boids=h06, h07_lorenz_particles=h07,
           h08_buddhabrot=h08, h09_fractal_tree=h09, h10_hilbert=h10, h11_ripple_tank=h11, h12_orrery=h12, h13_terrain_flyover=h13, h14_voronoi=h14,
           h15_epicycles=h15, h16_double_pendulum=h16, h17_pong=h17, h18_flappy=h18, h19_minesweeper=h19, h20_2048=h20, h21_tower_defense=h21,
           h22_invaders=h22, h23_fifteen=h23, h24_physics_sandbox=h24)
assert len(T) == 24 and set(NEW) == {t["id"] for t in T}

def run_html(path, tid, shot_png=None):
    """Same harness as html_verify.run_html; routes reused Pathfinder ids to html_verify, new ids to NEW. Optionally saves a full-page screenshot."""
    if tid[0] in "fg" and tid[1].isdigit(): fn = (HV.FRACTAL if tid.startswith("f") else HV.GAME)[tid]
    else: fn = NEW[tid]
    from playwright.sync_api import sync_playwright
    checks = []
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=CHROME, args=ARGS)
        cx = br.new_context(viewport=dict(width=VW, height=VH)); page = cx.new_page(); C = Ctx(page)
        page.on("pageerror", lambda e: C.errors.append("pageerror: " + str(e)[:200]))
        page.on("console", lambda m: C.errors.append("console.error: " + m.text[:200]) if m.type == "error" else None)
        page.on("requestfailed", lambda r: C.errors.append("requestfailed: " + r.url[:120]))
        page.set_default_timeout(20000)
        try:
            page.goto("file://" + path, wait_until="load", timeout=20000); C.wait(2500)
            if shot_png: page.screenshot(path=shot_png)
            fn(C, checks)
        except Exception as e:
            chk(checks, "harness: page interaction completed", False, f"{type(e).__name__}: {str(e)[:150]}")
        C.wait(500)
        chk(checks, "0 console/page errors during the whole test", not C.errors, "; ".join(C.errors[:3]))
        cx.close(); br.close()
    return checks
