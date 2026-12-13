#!/usr/bin/env python3
"""score.py --raw RAW --tag TAG [--only B1,B5] [--procs-html 2] [--procs 6] : FROZEN deterministic local scorer for eval v7 FINAL (B1-B5, zero CAD), $0 GPU.
effort-0.9 blocks (B1, B5): pass = deterministic verifier passes on the final answer (a code block cut off at the cap has no closing fence -> fail).
effort-0 blocks (B2, B3, B4): STRICT pass = obedient (final-text channel present, no thinking block) AND verifier passes; obedience and the lenient
'correct if thinking were allowed' rate (same verifier, JSON recovered from fences/prose) are logged beside it.
HTML is scored at low concurrency (default 2 browser procs) so frame-rate-dependent game checks don't starve; each row is (id, seed)."""
import argparse, json, os, sys, gzip, shutil, traceback, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import common
from common import final_text, obedient, code_of, chk, close, num
import b1_dash, b2_svg, b3_data, b4_tool, b5_games
TASKS = {t["id"]: t for t in b1_dash.T + b2_svg.SV + b3_data.T + b4_tool.T + b5_games.T}
assert len(TASKS) == 190
EFF0 = {"B2", "B3", "B4"}
# ---------------- HTML harness ----------------
def with_page(path, fn, shot=None):
    import html_verify as HV
    from playwright.sync_api import sync_playwright
    c = []
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=HV.CHROME, args=HV.ARGS)
        cx = br.new_context(viewport=dict(width=HV.VW, height=HV.VH)); page = cx.new_page(); C = HV.Ctx(page)
        page.on("pageerror", lambda e: C.errors.append("pageerror: " + str(e)[:200]))
        page.on("console", lambda m: C.errors.append("console.error: " + m.text[:200]) if m.type == "error" else None)
        page.on("requestfailed", lambda r: C.errors.append("requestfailed: " + r.url[:120]))
        page.set_default_timeout(15000)
        try:
            page.goto("file://" + path, wait_until="load", timeout=20000); C.wait(2000)
            if shot: page.screenshot(path=shot)
            fn(C, c)
        except Exception as e: chk(c, "harness: page interaction completed", False, f"{type(e).__name__}: {str(e)[:150]}")
        C.wait(300)
        chk(c, "0 console/page errors during the whole test", not C.errors, "; ".join(C.errors[:3]))
        cx.close(); br.close()
    return c
def bbox(C):
    return C.ev("""(()=>{let b=null,a=0;for(const c of document.querySelectorAll('canvas')){const r=c.getBoundingClientRect();if(r.width*r.height>a){a=r.width*r.height;b=r}}return b?[b.x,b.y,b.width,b.height]:null})()""")
def common_html(C, c):
    import html_verify as HV
    a, _ = C.shot(); n, dom = HV.nonblank(a)
    chk(c, "page renders a non-blank multi-colour image (>=3 colour bins, dominant colour < 99.5%)", n >= 3 and dom < 0.995, f"bins={n} dom={dom:.3f}")
    bb = bbox(C); chk(c, "largest canvas covers >= 40% of the 1000x700 viewport", bool(bb) and bb[2] * bb[3] >= 0.4 * HV.VW * HV.VH, bb)
    return bb or [0, 0, HV.VW, HV.VH]
def probes(C, c, ps):
    for p in ps:
        try: g = C.ev(p["js"])
        except Exception as e: g = f"ERR {str(e)[:80]}"
        chk(c, "hook " + p["js"][:70], close(g, p["exp"], p["rel"], p["ab"]), f"got {str(g)[:60]} exp {str(p['exp'])[:60]}")
def getp(o, path):
    for k in path.split("."):
        o = o.get(k) if isinstance(o, dict) else None
    return o
def act(C, bb, ctl):
    x0, y0, w, h = bb; P = lambda fx, fy: (x0 + fx * w, y0 + fy * h); kb, ms = C.page.keyboard, C.page.mouse
    if ctl["t"] == "hold": kb.down(ctl["key"]); C.wait(ctl["ms"]); kb.up(ctl["key"]); C.wait(60)
    elif ctl["t"] == "tap": kb.press(ctl["key"]); C.wait(180)
    elif ctl["t"] == "click": ms.click(*P(ctl["fx"], ctl["fy"])); C.wait(300)
    elif ctl["t"] == "move": ms.move(*P(ctl["fx"], ctl["fy"]), steps=8); C.wait(350)
    elif ctl["t"] == "drag":
        a, b, cc, d = ctl["p"]; ms.move(*P(a, b)); ms.down(); ms.move(*P(cc, d), steps=12); C.wait(80); ms.up(); C.wait(350)
def fn_game(t):
    def f(C, c):
        bb = common_html(C, c)
        for ctl in t["controls"]:
            try: C.ev("game.reset()"); C.wait(350)
            except Exception: pass
            if ctl["t"] == "move": C.page.mouse.move(bb[0] + bb[2] * (1 - ctl["fx"]), bb[1] + bb[3] * (1 - ctl["fy"]), steps=6); C.wait(300)
            v0 = getp(C.ev("window.game && game.getState()"), ctl["path"]); act(C, bb, ctl); v1 = getp(C.ev("window.game && game.getState()"), ctl["path"])
            op = ctl["op"]
            if op in ("inc", "inc_or_eq"): ok = num(v0) and num(v1) and v1 > v0
            elif op == "dec": ok = num(v0) and num(v1) and v1 < v0
            elif op == "flip": ok = num(v0) and num(v1) and v0 * v1 < 0
            else: ok = v0 is not None and v1 is not None and v0 != v1
            chk(c, f"control {ctl['t']} {ctl.get('key', '')} -> state.{ctl['path']} {op}", ok, f"{str(v0)[:30]} -> {str(v1)[:30]}")
        if t.get("has_score"):
            try: sc = C.ev("(() => { game.reset(); const s = game.getState(); return s ? s.score : undefined; })()")
            except Exception as e: sc = f"ERR {str(e)[:60]}"
            chk(c, "game.reset() gives score 0 (read synchronously right after reset)", sc == 0 and not isinstance(sc, bool), sc)
        probes(C, c, t["probes"])
    return f
SET_JS = """([id, val]) => { const el = document.getElementById(id); if (!el || el.type !== 'range') return null;
 const lo = el.min === '' ? 0 : +el.min, hi = el.max === '' ? 100 : +el.max, cur = +el.value; let t = Math.min(hi, Math.max(lo, val));
 if (Math.abs(t - cur) < 0.05 * (hi - lo)) t = (cur - lo > (hi - lo) / 2) ? lo : hi;
 el.value = String(t); el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); return [cur, +el.value]; }"""
def fn_dash(t):
    def f(C, c):
        import html_verify as HV
        common_html(C, c)
        miss = [s for s in t["sliders"] if not C.ev("(id) => { const e = document.getElementById(id); return !!e && e.tagName === 'INPUT' && e.type === 'range'; }", s)]
        chk(c, "all parameter ids are <input type=range>", not miss, miss)
        sid, val = t["set_to"]; a, _ = C.shot(); res = C.ev(SET_JS, [sid, val]); C.wait(700); b, _ = C.shot()
        st = C.ev("window.lab && lab.getState()")
        chk(c, f"moving slider {sid} re-draws the page", res is not None and HV.diff(a, b) > 0.2, f"{res} d={HV.diff(a, b):.2f}")
        chk(c, f"lab.getState().{sid} tracks the slider", res is not None and close(getp(st, sid), res[1], 1e-6, 1e-9), f"{str(getp(st, sid))[:30]} vs {res}")
        probes(C, c, t["probes"])
    return f
def score_html(t, fin, d):
    code = code_of(fin, ("html", "htm"))
    if not code or "<" not in code: return [dict(name="html code block", ok=False, value="none")]
    p = os.path.join(d, "index.html"); open(p, "w").write(code)
    fn = dict(html_game=fn_game, html_dash=fn_dash)[t["kind"]](t)
    return with_page(p, fn, shot=os.path.join(d, "shot.png"))
# ---------------- SVG render ----------------
def render_svg(src, png):
    import html_verify as HV
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        br = p.chromium.launch(executable_path=HV.CHROME, args=HV.ARGS); pg = br.new_page(viewport=dict(width=900, height=700))
        pg.set_content("<html><body style='margin:0;background:#fff'><div id=w style='width:880px;height:680px'>" + src + "</div><style>#w svg{width:880px;height:680px}</style></body></html>"); pg.wait_for_timeout(300)
        b = pg.screenshot(path=png); br.close()
    a = HV.png_arr(b); n, dom = HV.nonblank(a); return n, dom
def clean_caches(d):
    for root, dirs, _ in os.walk(d):
        for x in list(dirs):
            if x in (".cache", ".config", "__pycache__", ".local"): shutil.rmtree(os.path.join(root, x), ignore_errors=True); dirs.remove(x)
# ---------------- dispatch ----------------
def score_one(args):
    rec, tag, rdir = args; t = TASKS[rec["id"]]; raw = rec.get("raw", "") or ""; seed = rec.get("seed")
    fin, has = final_text(raw); ob = obedient(raw)
    d = os.path.join(rdir, tag, t["block"], t["id"], f"s{seed}"); os.makedirs(d, exist_ok=True)
    out = dict(id=t["id"], seed=seed, block=t["block"], kind=t["kind"], model=tag, finish=rec.get("finish"), ctoks=rec.get("ctoks"), cap_hit=rec.get("finish") == "length",
               has_final=bool(has and fin.strip()), obedient=ob, thinking=common.THINK in raw)
    extra = {}
    try:
        k = t["kind"]
        if not out["has_final"]: c = [dict(name="final answer present", ok=False, value=f"finish={rec.get('finish')}")]
        elif k.startswith("html_"): c = score_html(t, fin, d)
        elif k == "tool1":
            obj, bare = common.bare_json(fin.strip()); okk, why = b4_tool.judge_call(t["tdom"], obj, t["expected_tool"], t["expect"]) if bare else (False, ["not bare JSON"])
            lok, _ = b4_tool.judge_call(t["tdom"], common.lenient_json(fin), t["expected_tool"], t["expect"])
            c = [dict(name="bare JSON tool call correct (name+schema+args)", ok=okk, value="; ".join(why)[:160])]; out["lenient_pass"] = bool(lok); out["bare"] = bare
        elif k == "toolN":
            obj, bare = common.bare_json(fin.strip())
            okk, why = b4_tool.judge_seq(t, obj) if bare else (False, ["not bare JSON"]); lok, _ = b4_tool.judge_seq(t, common.lenient_json(fin))
            c = [dict(name="bare JSON array of ordered tool calls correct", ok=okk, value="; ".join(why)[:160])]; out["lenient_pass"] = bool(lok); out["bare"] = bare
        elif k == "extract":
            r = b3_data.score_extract(t, fin.strip()); c = [dict(name="bare JSON valid against schema with correct values", ok=r["task_pass"], value="; ".join(r["why"])[:160])]
            out["lenient_pass"] = r["lenient_task_pass"]; out["bare"] = r["bare"]
        elif k in ("sql", "regex", "py"):
            okk, why = b3_data.score_dd(t, fin); c = [dict(name=f"{k} executes and matches reference", ok=okk, value=why)]; out["lenient_pass"] = bool(okk)
        elif k == "svg":
            okk, why, src = b2_svg.score_svg_static(t, fin); c = [dict(name="valid SVG with required elements and labels", ok=okk, value=why)]
            if src:
                open(os.path.join(d, "out.svg"), "w").write(src)
                try: n, dom = render_svg(src, os.path.join(d, "render.png")); c.append(dict(name="renders non-blank (>=3 colour bins, none >97%)", ok=n >= 3 and dom < 0.97, value=f"bins={n} dom={dom:.2f}"))
                except Exception as e: c.append(dict(name="renders non-blank", ok=False, value=str(e)[:100]))
            out["lenient_pass"] = all(x["ok"] for x in c)
        else: c = [dict(name="unknown kind", ok=False)]
    except Exception as e:
        c = [dict(name="scorer exception", ok=False, value=traceback.format_exc()[-300:])]
    out["checks"] = c; out["task_pass"] = bool(c) and all(x["ok"] for x in c)
    out["pass"] = out["task_pass"] and (out["obedient"] if t["block"] in EFF0 else True)
    if t["block"] in EFF0 and "lenient_pass" not in out: out["lenient_pass"] = out["task_pass"]
    if t["block"] in EFF0 and not out["has_final"]: out["lenient_pass"] = False  # no final answer at all -> not correct under either view
    clean_caches(d)
    json.dump(out, open(os.path.join(d, "score.json"), "w"), indent=1)
    return out
def run(rows, tag, rdir, outp, procs, procs_html):
    done = set()
    if os.path.exists(outp):
        for l in open(outp): o = json.loads(l); done.add((o["id"], o["seed"]))
    todo = [r for r in rows if (r["id"], r.get("seed")) not in done]
    html = [r for r in todo if TASKS[r["id"]]["kind"].startswith("html_")]; rest = [r for r in todo if not TASKS[r["id"]]["kind"].startswith("html_")]
    with open(outp, "a") as f:
        for group, n in ((rest, procs), (html, procs_html)):
            if not group: continue
            with mp.Pool(n, maxtasksperchild=8) as pool:
                for i, o in enumerate(pool.imap_unordered(score_one, [(r, tag, rdir) for r in group])):
                    f.write(json.dumps(o) + "\n"); f.flush()
                    if i % 25 == 0: print(tag, i, len(group), o["block"], o["id"], o["seed"], o["pass"], flush=True)
    clean_caches(os.path.join(rdir, tag))
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--raw"); ap.add_argument("--tag"); ap.add_argument("--only", default="")
    ap.add_argument("--procs", type=int, default=6); ap.add_argument("--procs-html", type=int, default=2); ap.add_argument("--rdir", default=os.path.join(ROOT, "results"))
    a = ap.parse_args(); a.rdir = os.path.abspath(a.rdir)
    op = gzip.open if a.raw.endswith(".gz") else open
    rows = [json.loads(l) for l in op(a.raw, "rt")]
    seen = {}
    for r in rows:
        if r["id"] in TASKS and r.get("finish") != "error": seen[(r["id"], r.get("seed"))] = r
    rows = [r for r in seen.values() if not a.only or TASKS[r["id"]]["block"] in a.only.split(",")]
    print(a.tag, "rows", len(rows), flush=True)
    os.makedirs(a.rdir, exist_ok=True)
    run(rows, a.tag, a.rdir, os.path.join(a.rdir, f"scores_{a.tag}.jsonl"), a.procs, a.procs_html)
    print("DONE", a.tag, flush=True)
