#!/usr/bin/env python3
"""Local-only: build 1-to-1 same-seed contrast cards (ours PASS vs stock FAIL). Reads records only; no network."""
import json, os, re, textwrap
from PIL import Image, ImageDraw, ImageFont
H = "/workspace/halo"; B = H + "/spotlight_50/stageB"; V = H + "/spotlight_v4_final"; OUT = H + "/final_pack/showcase/cards"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; SANSB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
F = lambda p, s: ImageFont.truetype(p, s)
W = 2400; PW = 1140; GAP = 40; M = 10 + 0
C = dict(bg="#0b0f16", slate="#1b2430", slate2="#243142", txt="#e8edf4", dim="#98a6b8", ok="#1f8f4a", okd="#0f3d22", bad="#b3262f", badd="#3a0f14", gold="#e0b354", term="#10151c")

def load(root, tag, pid, seed):
    d = f"{root}/results/{tag}/{pid}/s{seed}"; r = json.load(open(d + "/record.json")); r["_dir"] = d; return r
def checks(r):
    v = r.get("verdict") or {}; return [(c["name"], c["ok"]) for c in v.get("checks", [])]
def trace(r):
    t = ((r.get("exec") or {}).get("stderr_tail") or "").strip().splitlines()
    t = [re.sub(r'/workspace/\S*/([^/\s"]+)', r'\1', l) for l in t]
    return [l for l in t if l.strip()][-9:]
def wrap_lines(lines, font, width, dr):
    out = []
    for l in lines:
        cur = ""
        for ch in l:
            if dr.textlength(cur + ch, font=font) > width: out.append(cur); cur = "    " + ch
            else: cur += ch
        out.append(cur)
    return out

# id -> (root, seed_ours, seed_stock, title, footer, callout kind)
CARDS = [
 ("01_chem_enzyme_inhibition_s304", B, "chem_enzyme_inhibition", 304, "Enzyme inhibition: global nonlinear fit, mechanism discrimination, Lineweaver-Burk",
  "Stage B 5-seed: Ours 2/5 vs Stock 0/5  |  -60% tokens  |  Stock hit 24k cap 5/5", "24,576"),
 ("02_phys_b_heat2d_s302", B, "phys_b_heat2d", 302, "2D heat equation vs exact solution (finite differences + MP4)",
  "Stage B: Ours 4/5 vs Stock 3/5 (7/8 vs 5/8 w/ Stage 2)  |  -39% tokens", None),
 ("03_phys_b_tunneling_s302", B, "phys_b_tunneling", 302, "Quantum tunnelling through a barrier (split-step Fourier + MP4)",
  "Stage B 5-seed: Ours 4/5 vs Stock 3/5  |  -37% tokens", None),
 ("04_phys_phased_array_s102", V, "phys_phased_array", 102, "Phased-array beamformer: steered 8-element transmitter (2D FDTD)",
  "Stage 2 3-seed: Ours 2/3 vs Stock 1/3  |  -39% tokens", None),
 ("05_math_membrane_modes_s305", B, "math_membrane_modes", 305, "Vibrating circular drum: Bessel eigenmodes and Chladni nodal patterns",
  "Stage B 5-seed: Ours 4/5 vs Stock 3/5  |  -49% tokens", None),
 ("06_phys_d_solenoid_s302", B, "phys_d_solenoid", 302, "Finite solenoid magnetic field (Biot-Savart)",
  "Stage B 5-seed: Ours 4/5 vs Stock 3/5", None),
 ("07_mat_xrd_bragg_s301", B, "mat_xrd_bragg", 301, "Powder XRD of Fe (BCC), Cu (FCC), Si (diamond) from first principles",
  "Stage B 5-seed: Ours 2/5 vs Stock 1/5", "24,576"),
 ("08_phys_ising_2d_s301", B, "phys_ising_2d", 301, "2D Ising ferromagnet: Monte-Carlo phase transition",
  "Stage B 5-seed: Ours 4/5 vs Stock 4/5  |  -33% tokens", None),
]
def seeds_stats(root, pid, seeds):
    o = [load(root, "ours", pid, s) for s in seeds]; k = [load(root, "stock", pid, s) for s in seeds]
    cap = lambda L: sum(1 for r in L if r.get("finish") == "length")
    return cap(o), cap(k), sum(bool(r["pass"]) for r in o), sum(bool(r["pass"]) for r in k)

def build(cid, root, pid, seed, title, footer, loopcap):
    o = load(root, "ours", pid, seed); s = load(root, "stock", pid, seed)
    assert o["pass"] and not s["pass"], (pid, seed)
    seeds = [301, 302, 303, 304, 305] if root == B else [101, 102, 103]
    co, cs, po, ps = seeds_stats(root, pid, seeds)
    cap = 24576 if root == B else 32768
    footer2 = (f"Same prompt, same seed ({seed}), same decode (T 0.6, top_p 0.95, effort 0.9, cap {cap:,}). Pair selected from {len(seeds)} seeds; "
               f"token-cap hits across all seeds: ours {co}/{len(seeds)}, stock {cs}/{len(seeds)}; pass counts above are the unselected totals. Verifier = executed-code checks, identical for both.")
    Hh = 170; PH = 110; BODY = 820; CHK = 380; FT = 170
    im = Image.new("RGB", (W, Hh + PH + BODY + CHK + FT), C["bg"]); dr = ImageDraw.Draw(im)
    # header
    dr.rectangle([0, 0, W, Hh], fill=C["slate"]); dr.text((50, 26), title, font=F(SANSB, 46), fill=C["gold"])
    dr.text((50, 92), f"{pid}   |   seed {seed}   |   Ours = Inkling-Mythic-Create   vs   Stock = Inkling-2-Mini", font=F(SANS, 30), fill=C["txt"])
    dr.text((50, 132), "1-to-1: identical prompt, identical seed, identical decode settings, identical verifier", font=F(SANS, 24), fill=C["dim"])
    x0 = 40; x1 = 40 + PW + GAP; y = Hh
    def phdr(x, ok, label, r):
        dr.rectangle([x, y + 10, x + PW, y + PH - 6], fill=C["ok"] if ok else C["bad"])
        dr.text((x + 22, y + 22), f"{label}  |  seed {seed}  |  {'PASS' if ok else 'FAIL'}", font=F(SANSB, 38), fill="white")
        dr.text((x + 22, y + 68), f"{r['ctoks']:,} completion tokens   |   verifier {sum(1 for _, k in checks(r) if k)}/{len(checks(r))} checks   |   finish={r['finish']}", font=F(SANS, 26), fill="white")
    phdr(x0, True, "OURS", o); phdr(x1, False, "STOCK", s)
    by = y + PH + 10
    for x, col in ((x0, C["okd"]), (x1, C["badd"])): dr.rectangle([x, by, x + PW, by + BODY - 10], fill=col)
    # ours render
    med = [m for m in o["media"] if m.endswith(".png")][0]; p = Image.open(f"{root}/{med}").convert("RGB")
    sc = min((PW - 20) / p.width, (BODY - 30) / p.height); p = p.resize((int(p.width * sc), int(p.height * sc)), Image.LANCZOS)
    im.paste(p, (x0 + (PW - p.width) // 2, by + 5 + (BODY - 20 - p.height) // 2))
    mp4 = [m for m in o["media"] if m.endswith(".mp4")]
    if mp4: dr.rectangle([x0 + 16, by + 14, x0 + 16 + 330, by + 54], fill="#000000"); dr.text((x0 + 28, by + 20), "+ MP4 animation produced", font=F(SANSB, 24), fill=C["gold"])
    # stock body
    mono = F(MONO, 27)
    if s["finish"] == "length":
        dr.rectangle([x1 + 20, by + 20, x1 + PW - 20, by + 150], fill="#7a1119")
        dr.text((x1 + 44, by + 34), f"LOOPED TO {loopcap} TOKEN CAP", font=F(SANSB, 52), fill="white"); dr.text((x1 + 44, by + 98), "NO OUTPUT  -  no final answer, no code, nothing to execute", font=F(SANSB, 30), fill="#ffd6d9")
        # token bar
        bx, bw = x1 + 40, PW - 80; dr.text((bx, by + 180), "completion tokens used", font=F(SANS, 24), fill=C["dim"])
        dr.rectangle([bx, by + 215, bx + bw, by + 255], fill=C["slate2"]); dr.rectangle([bx, by + 215, bx + bw, by + 255], fill="#b3262f")
        dr.text((bx + 12, by + 220), f"STOCK  {s['ctoks']:,}  (hit the cap)", font=F(SANSB, 26), fill="white")
        ow = int(bw * o["ctoks"] / s["ctoks"]); dr.rectangle([bx, by + 270, bx + bw, by + 310], fill=C["slate2"]); dr.rectangle([bx, by + 270, bx + ow, by + 310], fill=C["ok"])
        dr.text((bx + 12, by + 275), f"OURS  {o['ctoks']:,}  (finished with a passing answer)", font=F(SANSB, 26), fill="white")
        think = open(s["_dir"] + "/think.txt", errors="ignore").read().strip()[-330:].replace("\n", " ")
        dr.text((bx, by + 350), "last tokens of stock's reasoning (verbatim, tail of think.txt):", font=F(SANS, 24), fill=C["dim"])
        dr.rectangle([bx, by + 388, bx + bw, by + BODY - 40], fill=C["term"])
        lines = wrap_lines([think], F(MONO, 25), bw - 30, dr)[:11]
        for i, l in enumerate(lines): dr.text((bx + 15, by + 400 + i * 33), l, font=F(MONO, 25), fill="#ff9aa2")
    elif s.get("stage") == "executed" and (s.get("exec") or {}).get("rc") in (0, "0") and not trace(s):
        dr.rectangle([x1 + 20, by + 20, x1 + PW - 20, by + 150], fill="#7a1119")
        dr.text((x1 + 44, by + 34), "FIGURE SPEC FAIL: NO figure.png SAVED", font=F(SANSB, 44), fill="white")
        dr.text((x1 + 44, by + 98), "script ran, but never wrote the required >=1400x850 figure.png", font=F(SANSB, 27), fill="#ffd6d9")
        bx, bw = x1 + 40, PW - 80
        dr.text((bx, by + 190), "stock exec.log (verbatim):", font=F(SANS, 24), fill=C["dim"])
        dr.rectangle([bx, by + 228, bx + bw, by + 520], fill=C["term"])
        lg = open(s["_dir"] + "/work/exec.log").read().strip().splitlines()[-6:]
        lg=[re.sub(r"/workspace/\S*/([^/\s]+)", r"\1", l) for l in lg]
        for i, l in enumerate(lg): dr.text((bx + 15, by + 242 + i * 38), l[:80], font=mono, fill="#ff9aa2")
        dr.text((bx, by + 560), "Verifier result for stock: 7 of 8 numeric checks pass; the figure-spec check fails", font=F(SANS, 26), fill=C["txt"])
        dr.text((bx, by + 600), "(no image to show - the required deliverable was never written)", font=F(SANS, 26), fill=C["dim"])
    else:
        tr = trace(s); err = tr[-1] if tr else "script crash"
        dr.rectangle([x1 + 20, by + 20, x1 + PW - 20, by + 150], fill="#7a1119")
        dr.text((x1 + 44, by + 34), "SCRIPT CRASHED  -  NO OUTPUT", font=F(SANSB, 52), fill="white")
        ef = F(SANSB, 28); e2 = err
        while dr.textlength(e2, font=ef) > PW - 110: e2 = e2[:-2]
        dr.text((x1 + 44, by + 98), e2 + ("…" if e2 != err else ""), font=ef, fill="#ffd6d9")
        bx, bw = x1 + 40, PW - 80
        dr.text((bx, by + 180), "stock traceback (verbatim from exec.log, paths shortened):", font=F(SANS, 24), fill=C["dim"])
        dr.rectangle([bx, by + 218, bx + bw, by + BODY - 40], fill=C["term"])
        lines = wrap_lines(tr, F(MONO, 25), bw - 30, dr)[-17:]
        for i, l in enumerate(lines): dr.text((bx + 15, by + 232 + i * 33), l, font=F(MONO, 25), fill="#ff9aa2" if i >= len(lines) - 2 else "#c9d2dd")
    # checks strips
    cy = by + BODY
    def strip(x, r, okcol):
        dr.rectangle([x, cy, x + PW, cy + CHK - 10], fill=C["slate"])
        dr.text((x + 20, cy + 8), "verifier checks", font=F(SANSB, 24), fill=C["gold"])
        ck = checks(r)
        if not ck: dr.text((x + 20, cy + 50), "(not executed: no final answer)", font=F(SANS, 24), fill="#ff9aa2"); return
        for i, (n, k) in enumerate(ck[:8]):
            col, row = i % 1, i
            yy = cy + 44 + i * 33
            dr.text((x + 20, yy), ("[PASS] " if k else "[FAIL] ") + (n if len(n) <= 76 else n[:75] + "…"), font=F(MONO, 22), fill="#8de5a6" if k else "#ff8a94")
        if len(ck) > 8: dr.text((x + 20, cy + 44 + 8 * 33), f"... +{len(ck)-8} more checks, all {'passed' if all(k for _, k in ck) else 'listed in record.json'}", font=F(MONO, 22), fill=C["dim"])
    strip(x0, o, C["ok"]); strip(x1, s, C["bad"])
    # footer
    fy = Hh + PH + BODY + CHK; dr.rectangle([0, fy, W, fy + FT], fill=C["slate"])
    dr.text((50, fy + 22), footer, font=F(SANSB, 42), fill=C["gold"])
    for i, l in enumerate(textwrap.wrap(footer2, 190)[:2]): dr.text((50, fy + 90 + i * 32), l, font=F(SANS, 24), fill=C["dim"])
    fn = f"{OUT}/{cid}.png"; im.save(fn, optimize=True); return fn, os.path.getsize(fn), dict(pid=pid, seed=seed, ours_tok=o["ctoks"], stock_tok=s["ctoks"], stock_finish=s["finish"], cap=cap, caps=(co, cs), passes=(po, ps))

if __name__ == "__main__":
    meta = {}
    for c in CARDS:
        fn, sz, m = build(*c); meta[c[0]] = m; print(fn, round(sz / 1e6, 2), "MB", m)
    json.dump(meta, open(H + "/final_pack/showcase/cards_meta.json", "w"), indent=1)
