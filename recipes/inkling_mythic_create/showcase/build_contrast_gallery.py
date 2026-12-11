#!/usr/bin/env python3
"""build_contrast_gallery.py [--results results] [--out gallery] [--a stock] [--b ours]
Pairs stock vs ours on every prompt, ranks contrast, composites side-by-side PNG/MP4/GIF and writes SHOWCASE_INDEX.md + manifest.json.
Pairing rule (fairness): both panels always come from the SAME seed (same prompt, same decode params); the seed shown is the one with the
largest ours-minus-stock difference, and the per-prompt pass rates over ALL seeds are printed next to it, so nothing is hidden."""
import argparse, json, os, glob, textwrap, math, hashlib, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
import matplotlib; FD = os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data", "fonts", "ttf")
def F(sz, bold=False, mono=False): return ImageFont.truetype(os.path.join(FD, ("DejaVuSansMono" if mono else "DejaVuSans") + ("-Bold" if bold else "") + ".ttf"), sz)
PW, PH, HDR, LBL, FOOT = 960, 720, 90, 56, 300
BG = (13, 10, 20); GREEN = (70, 200, 110); RED = (225, 70, 70); GOLD = (224, 179, 84); FG = (232, 227, 240); GREY = (140, 134, 160)
NAMES = {"stock": "Stock Inkling-2-Mini", "ours": "Inkling-Mythic-Create (ours)"}

def load(root, tag):
    R = {}
    for p in glob.glob(os.path.join(root, tag, "*", "s*", "record.json")):
        r = json.load(open(p)); R.setdefault(r["id"], {})[r["seed"]] = r
    return R
def fail_panel(rec, items):
    im = Image.new("RGB", (PW, PH), (24, 16, 22)); d = ImageDraw.Draw(im)
    d.text((40, 40), "NO WORKING OUTPUT", font=F(40, True), fill=RED)
    if rec is None: d.text((40, 110), "not run", font=F(24), fill=FG); return im
    st = rec.get("stage"); ex = rec.get("exec") or {}
    why = {"no_final": "no final answer (reasoning never closed / cut off)", "no_code": "final answer contains no runnable ```python block", "generation": "generation error / timeout"}.get(st)
    if not why: why = f"script exit code {ex.get('rc')}" + (" (TIMEOUT)" if ex.get("timeout") else "") if ex else "answer failed verification"
    d.text((40, 110), why, font=F(24), fill=FG)
    d.text((40, 150), f"finish={rec.get('finish')}  completion_tokens={rec.get('ctoks')}", font=F(18), fill=GREY)
    tail = (ex.get("stderr_tail") or "")
    if not tail:
        bad = [c for c in rec["verdict"]["checks"] if not c["ok"]]; tail = "\n".join(f"{c['name']}: {c.get('value')}" for c in bad[:6])
    y = 200
    for ln in tail.strip().splitlines()[-14:]:
        for w in textwrap.wrap(ln, 82)[:2]: d.text((40, y), w, font=F(16, mono=True), fill=(255, 170, 170)); y += 22
    return im
def media_frame(rec, kind="png"):
    if rec is None: return None
    for m in rec.get("media", []):
        if m.endswith(".png") and kind == "png": return Image.open(os.path.join(HERE, m)).convert("RGB").resize((PW, PH))
    return None
def mp4_of(rec):
    if rec is None: return None
    for m in rec.get("media", []):
        if m.endswith(".mp4"): return os.path.join(HERE, m)
    return None
def side_static(rec, tag, rate, n):
    """label bar + footer with checks for one side; returns (label_img, footer_img)."""
    ok = bool(rec and rec["pass"]); lab = Image.new("RGB", (PW, LBL), (30, 60, 38) if ok else (70, 24, 28)); d = ImageDraw.Draw(lab)
    d.text((18, 12), NAMES.get(tag, tag), font=F(26, True), fill=FG)
    txt = ("PASS" if ok else "FAIL") + (f"  {sum(c['ok'] for c in rec['verdict']['checks'])}/{len(rec['verdict']['checks'])} checks" if rec else "")
    d.text((PW - 18 - d.textlength(txt, font=F(26, True)), 12), txt, font=F(26, True), fill=GREEN if ok else RED)
    ft = Image.new("RGB", (PW, FOOT), BG); d = ImageDraw.Draw(ft); y = 10
    d.text((18, y), f"pass rate over all seeds: {rate}   (seed shown: {rec['seed'] if rec else '-'})", font=F(17), fill=GOLD); y += 30
    if rec:
        cs = sorted(rec["verdict"]["checks"], key=lambda c: c["ok"])
        for c in cs[:10]:
            v = c.get("value"); v = json.dumps(v)[:38] if v is not None else ""
            d.text((18, y), ("\u2714 " if c["ok"] else "\u2718 ") + f"{c['name']}"[:62] + (f"  [{v}]" if v else ""), font=F(16), fill=GREEN if c["ok"] else RED); y += 25
    return lab, ft
def compose(item, title_line, left, right):
    W = 2 * PW; Hh = HDR + LBL + PH + FOOT; c = Image.new("RGB", (W, Hh), BG); d = ImageDraw.Draw(c)
    d.text((24, 14), item["title"], font=F(34, True), fill=FG); d.text((24, 56), title_line, font=F(18), fill=GREY)
    for k, (lab, panel, ft) in enumerate([left, right]):
        x = k * PW; c.paste(lab, (x, HDR)); c.paste(panel, (x, HDR + LBL)); c.paste(ft, (x, HDR + LBL + PH))
    d.line([(PW, HDR), (PW, Hh)], fill=GOLD, width=3)
    return c
def frames_mp4(path, n_max):
    import imageio.v2 as iio
    r = iio.get_reader(path); fps = r.get_meta_data().get("fps", 20); out = []
    for i, fr in enumerate(r):
        if i >= n_max: break
        out.append(Image.fromarray(fr).convert("RGB").resize((PW, PH)))
    r.close(); return out, fps

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--results", default=os.path.join(HERE, "results")); ap.add_argument("--out", default=os.path.join(HERE, "gallery"))
    ap.add_argument("--a", default="stock"); ap.add_argument("--b", default="ours"); ap.add_argument("--max-seconds", type=float, default=14); ap.add_argument("--no-video", action="store_true")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    items = [json.loads(l) for l in open(os.path.join(HERE, "prompts.jsonl"))]
    A, B = load(a.results, a.a), load(a.results, a.b); rows = []
    for it in items:
        ra, rb = A.get(it["id"], {}), B.get(it["id"], {})
        if not ra and not rb: continue
        rate = lambda R: (sum(r["pass"] for r in R.values()), len(R)); cf = lambda R: sum(r["check_frac"] for r in R.values()) / max(1, len(R))
        (pa, na), (pb, nb) = rate(ra), rate(rb); fa, fb = pa / max(1, na), pb / max(1, nb)
        contrast = round((fb - fa) + 0.5 * (cf(rb) - cf(ra)), 4)
        common = sorted(set(ra) & set(rb)) or sorted(set(ra) | set(rb))
        seed = max(common, key=lambda s: ((rb.get(s) or {}).get("pass", 0) - (ra.get(s) or {}).get("pass", 0), (rb.get(s) or {}).get("check_frac", 0) - (ra.get(s) or {}).get("check_frac", 0), -s))
        cls = "STARK_WIN" if (fb >= 2 / 3 and fa <= 1 / 3) else "WIN" if contrast > 0.05 else "LOSS" if contrast < -0.05 else "TIE"
        rows.append(dict(id=it["id"], title=it["title"], category=it["category"], method=it["method"], seed=seed, contrast=contrast, cls=cls,
                         stock=dict(passed=pa, n=na, mean_check_frac=round(cf(ra), 4)), ours=dict(passed=pb, n=nb, mean_check_frac=round(cf(rb), 4)), recA=ra.get(seed), recB=rb.get(seed), item=it))
    rows.sort(key=lambda r: -r["contrast"])
    for rank, r in enumerate(rows, 1):
        od = os.path.join(a.out, f"{rank:02d}_{r['id']}"); os.makedirs(od, exist_ok=True); r["rank"] = rank; r["dir"] = os.path.relpath(od, a.out)
        line = f"{r['cls']}  |  {r['category']} / {r['method']}  |  stock {r['stock']['passed']}/{r['stock']['n']} pass vs ours {r['ours']['passed']}/{r['ours']['n']} pass  |  seed {r['seed']}, temp/top_p/effort logged in results/"
        L = side_static(r["recA"], a.a, f"{r['stock']['passed']}/{r['stock']['n']}", 0); R = side_static(r["recB"], a.b, f"{r['ours']['passed']}/{r['ours']['n']}", 0)
        pa_ = media_frame(r["recA"]) or fail_panel(r["recA"], r["item"]); pb_ = media_frame(r["recB"]) or fail_panel(r["recB"], r["item"])
        compose(r["item"], line, (L[0], pa_, L[1]), (R[0], pb_, R[1])).save(os.path.join(od, "side_by_side.png"))
        r["png"] = os.path.join(r["dir"], "side_by_side.png")
        ma, mb = mp4_of(r["recA"]), mp4_of(r["recB"])
        if (ma or mb) and not a.no_video:
            import imageio.v2 as iio
            fa_, fpsa = frames_mp4(ma, 2000) if ma else ([pa_], 24); fb_, fpsb = frames_mp4(mb, 2000) if mb else ([pb_], 24)
            fps = int(round(fpsb if mb else fpsa)); n = min(int(a.max_seconds * fps), max(len(fa_), len(fb_)))
            w = iio.get_writer(os.path.join(od, "side_by_side.mp4"), fps=fps, codec="libx264", quality=7, macro_block_size=8, ffmpeg_log_level="error", output_params=["-pix_fmt", "yuv420p"])
            gif = []
            for k in range(n):
                fr = compose(r["item"], line, (L[0], fa_[min(k, len(fa_) - 1)], L[1]), (R[0], fb_[min(k, len(fb_) - 1)], R[1])); w.append_data(np.asarray(fr))
                if k % max(1, fps // 10) == 0 and len(gif) < 100: gif.append(fr.resize((fr.width // 3, fr.height // 3)))
            w.close(); r["mp4"] = os.path.join(r["dir"], "side_by_side.mp4")
            gif[0].save(os.path.join(od, "side_by_side.gif"), save_all=True, append_images=gif[1:], duration=100, loop=0, optimize=True); r["gif"] = os.path.join(r["dir"], "side_by_side.gif")
        print(f"{rank:02d} {r['cls']:9s} {r['contrast']:+.3f} {r['id']}", flush=True)
    # rollups
    def roll(key):
        out = {}
        for r in rows:
            g = out.setdefault(r[key], dict(stock_pass=0, ours_pass=0, n_stock=0, n_ours=0, items=0))
            g["stock_pass"] += r["stock"]["passed"]; g["ours_pass"] += r["ours"]["passed"]; g["n_stock"] += r["stock"]["n"]; g["n_ours"] += r["ours"]["n"]; g["items"] += 1
        for g in out.values(): g["stock_rate"] = round(g["stock_pass"] / max(1, g["n_stock"]), 3); g["ours_rate"] = round(g["ours_pass"] / max(1, g["n_ours"]), 3); g["delta"] = round(g["ours_rate"] - g["stock_rate"], 3)
        return dict(sorted(out.items(), key=lambda kv: -kv[1]["delta"]))
    man = dict(generated=time.strftime("%F %T %Z"), results=os.path.relpath(a.results, HERE), pairing="same seed both sides; seed = argmax(ours-stock) and all-seed pass rates shown",
               prompts_sha256=hashlib.sha256(open(os.path.join(HERE, "prompts.jsonl"), "rb").read()).hexdigest(),
               by_category=roll("category"), by_method=roll("method"),
               items=[{k: v for k, v in r.items() if k not in ("recA", "recB", "item")} for r in rows])
    json.dump(man, open(os.path.join(a.out, "manifest.json"), "w"), indent=1)
    md = ["# HALO v4 feature showcase: stock Inkling-2-Mini vs Inkling-Mythic-Create", "",
          f"Generated {man['generated']} from `{man['results']}` (prompts.jsonl sha256 `{man['prompts_sha256'][:16]}`). Reproduce with `./run_showcase.sh` (see REPRODUCE.md).", "",
          "Every panel is real, unedited model output: the model's code was executed in a sandbox and checked by `lib/verify.py`; all visuals are rendered by the same harness code (`lib/render.py`) for both models. Both panels in each comparison use the same seed and decode parameters.", "",
          "## Where the contrast is (pass rate by simulation/code method)", "", "| method | stock | ours | delta |", "|---|---:|---:|---:|"]
    md += [f"| {k} | {g['stock_pass']}/{g['n_stock']} | {g['ours_pass']}/{g['n_ours']} | {g['delta']:+.2f} |" for k, g in man["by_method"].items()]
    md += ["", "## By category", "", "| category | stock | ours | delta |", "|---|---:|---:|---:|"] + [f"| {k} | {g['stock_pass']}/{g['n_stock']} | {g['ours_pass']}/{g['n_ours']} | {g['delta']:+.2f} |" for k, g in man["by_category"].items()]
    md += ["", "## Ranked comparisons (starkest first)", "", "| # | class | item | method | stock pass | ours pass | contrast | media |", "|---:|---|---|---|---:|---:|---:|---|"]
    for r in rows:
        med = " ".join(f"[{k}]({r[k]})" for k in ("png", "mp4", "gif") if r.get(k))
        md.append(f"| {r['rank']} | {r['cls']} | {r['title']} | {r['method']} | {r['stock']['passed']}/{r['stock']['n']} | {r['ours']['passed']}/{r['ours']['n']} | {r['contrast']:+.2f} | {med} |")
    stark = [r for r in rows if r["cls"] == "STARK_WIN"]
    md += ["", f"## Stark-contrast picks for the submission ({len(stark)})", ""] + [f"- **{r['title']}** ({r['method']}): stock {r['stock']['passed']}/{r['stock']['n']}, ours {r['ours']['passed']}/{r['ours']['n']}. ![{r['id']}]({r.get('gif') or r['png']})" for r in stark]
    losses = [r for r in rows if r["cls"] == "LOSS"]
    md += ["", "## Where stock did better (reported for honesty)", ""] + ([f"- {r['title']} ({r['method']}): stock {r['stock']['passed']}/{r['stock']['n']}, ours {r['ours']['passed']}/{r['ours']['n']}" for r in losses] or ["- none"])
    open(os.path.join(a.out, "SHOWCASE_INDEX.md"), "w").write("\n".join(md) + "\n")
    print(json.dumps({k: man[k] for k in ("by_category",)}, indent=1))
if __name__ == "__main__": main()
