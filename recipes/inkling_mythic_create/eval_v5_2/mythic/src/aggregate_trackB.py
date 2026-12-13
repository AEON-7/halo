#!/usr/bin/env python3
"""aggregate_trackB.py : Track B matched 3-seed scorecard (Stock vs v5.2). Per-seed mean +/- std (ddof=1 over the 3 seeds) and a paired bootstrap
95% CI of the difference (4,000 resamples over prompts; each prompt's score = its mean over the 3 seeds; numpy default_rng(0)). 100% of runs reported."""
import json, os, sys, numpy as np
from collections import defaultdict
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(tag): return [json.loads(l) for l in open(os.path.join(ROOT, "results", tag, "records.jsonl"))]
BASE_TAG, OUR_TAG = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("stock", "v5_2")   # usage: aggregate_trackB.py [BASE_TAG OUR_TAG]
B, T = load(BASE_TAG), load(OUR_TAG)
P1_HELD_FR = {"f1_mandelbrot", "f2_julia", "f3_burning_ship", "f4_newton", "f5_lyapunov", "f6_mandelbulb"}; P1_HELD_GM = {"g1_lunar_lander", "g2_asteroids", "g3_breakout", "g4_tetris", "g5_snake", "g6_arena_shooter"}
SEL = {
 "overall_4pillar": ("All 4 pillars pooled (160 prompts x 3 seeds = 480 runs/model)", lambda r: True, "pass"),
 "p1_html": ("P1 interactive HTML5 fractals, visuals & games (36 prompts)", lambda r: r["pillar"] == "p1_html", "pass"),
 "p1_new24": ("P1 - 24 new held-out HTML5 tasks", lambda r: r["pillar"] == "p1_html" and r["id"][0] == "h", "pass"),
 "p1_new_visuals16": ("P1 - new generative visuals & fractals (16)", lambda r: r["pillar"] == "p1_html" and r["id"][0] == "h" and int(r["id"][1:3]) <= 16, "pass"),
 "p1_new_games8": ("P1 - new playable games (8)", lambda r: r["pillar"] == "p1_html" and r["id"][0] == "h" and int(r["id"][1:3]) >= 17, "pass"),
 "p1_pf_fractals6": ("P1 - held-out Pathfinder fractals (6)", lambda r: r["id"] in P1_HELD_FR, "pass"),
 "p1_pf_games6": ("P1 - held-out Pathfinder games (6)", lambda r: r["id"] in P1_HELD_GM, "pass"),
 "p2_sim": ("P2 executable physics & math simulations (24 prompts)", lambda r: r["pillar"] == "p2_sim", "pass"),
 "p2_new18": ("P2 - 18 new held-out simulations", lambda r: r["pillar"] == "p2_sim" and r["id"][0] == "s", "pass"),
 "p2_pf_physics6": ("P2 - held-out Pathfinder physics (6)", lambda r: r["pillar"] == "p2_sim" and r["id"][0] == "p", "pass"),
 "p3_strict": ("P3 tool-call strict pass (bare JSON + schema + semantics, effort 0, 60 prompts)", lambda r: r["pillar"] == "p3_tool", "strict_pass"),
 "p3_no_thinking": ("P3 - answered directly (no thinking block)", lambda r: r["pillar"] == "p3_tool", "no_thinking"),
 "p3_parses_raw": ("P3 - final reply parses as JSON as-is", lambda r: r["pillar"] == "p3_tool", "parses_raw"),
 "p3_lenient": ("P3 - lenient: any JSON object in the final answer is the correct, schema-valid call (thinking and fences allowed)", lambda r: r["pillar"] == "p3_tool", "lenient_pass"),
 "p4_task_pass": ("P4 direct-mode functional pass (unit tests / SVG / data verifiers, effort 0, 2k cap, 40 prompts)", lambda r: r["pillar"] == "p4_direct", "task_pass"),
 "p4_obedience": ("P4 - direct-mode obedience (no thinking block)", lambda r: r["pillar"] == "p4_direct", "obedient"),
 "p4_both": ("P4 - obedient AND functionally correct", lambda r: r["pillar"] == "p4_direct", "both"),
 "p4_python20": ("P4 - Python functions with unit tests (20)", lambda r: r["pillar"] == "p4_direct" and r["id"][0] == "d", "task_pass"),
 "p4_svg10": ("P4 - SVG drawings (10)", lambda r: r["pillar"] == "p4_direct" and r["id"][0] == "v", "task_pass"),
 "p4_data10": ("P4 - SQL / regex / CSV->JSON data tasks (10)", lambda r: r["pillar"] == "p4_direct" and r["id"][0] in "qrj", "task_pass"),
}
for dom in ("devops", "robotics", "cadsim", "lab", "data", "ops"):
    SEL[f"p3_dom_{dom}"] = (f"P3 - domain {dom} (10)", (lambda d: lambda r: r["pillar"] == "p3_tool" and r["id"].startswith(f"t_{d}_"))(dom), "strict_pass")
def table(recs, f, field):
    by = defaultdict(dict)
    for r in recs:
        if f(r): by[(r["pillar"], r["id"])][r["seed"]] = float(bool(r.get(field)))
    return by
rng = np.random.default_rng(0); out = {}
for k, (label, f, field) in SEL.items():
    b, t = table(B, f, field), table(T, f, field); keys = sorted(set(b) | set(t))
    seeds_b = sorted({s for v in b.values() for s in v}); seeds_t = sorted({s for v in t.values() for s in v})
    # per-seed means: seeds are pillar-specific, so map seed index 0..2 within each pillar
    def per_seed(tb):
        idx = defaultdict(list)
        for (pl, iid), d in tb.items():
            for i, s in enumerate(sorted(d)): idx[i].append(d[s])
        return [100 * float(np.mean(idx[i])) for i in sorted(idx)]
    sb, st = per_seed(b), per_seed(t)
    pb = np.array([np.mean(list(b.get(x, {0: 0.0}).values())) for x in keys]); pt = np.array([np.mean(list(t.get(x, {0: 0.0}).values())) for x in keys])
    n = len(keys); diffs = []
    for _ in range(4000):
        ii = rng.integers(0, n, n); diffs.append(100 * float(pt[ii].mean() - pb[ii].mean()))
    nb = sum(len(v) for v in b.values()); nt = sum(len(v) for v in t.values())
    out[k] = dict(label=label, n_prompts=n, n_runs_base=nb, n_runs_tuned=nt, base_pass=int(sum(sum(v.values()) for v in b.values())), tuned_pass=int(sum(sum(v.values()) for v in t.values())),
                  base_mean=round(float(np.mean(sb)), 2), base_std=round(float(np.std(sb, ddof=1)) if len(sb) > 1 else 0.0, 2), tuned_mean=round(float(np.mean(st)), 2), tuned_std=round(float(np.std(st, ddof=1)) if len(st) > 1 else 0.0, 2),
                  base_per_seed=[round(x, 2) for x in sb], tuned_per_seed=[round(x, 2) for x in st], delta=round(float(np.mean(st) - np.mean(sb)), 2),
                  ci95=[round(float(np.percentile(diffs, 2.5)), 2), round(float(np.percentile(diffs, 97.5)), 2)])
# tokens / caps
tok = {}
for tag, R in (("stock", B), ("v5_2", T)):
    for pl in ("p1_html", "p2_sim", "p3_tool", "p4_direct"):
        rs = [r for r in R if r["pillar"] == pl]; ct = [r.get("ctoks") or 0 for r in rs]
        tok.setdefault(pl, {})[tag] = dict(mean_ctoks=round(float(np.mean(ct))), cap_hits=sum(1 for r in rs if r.get("finish") == "length"), no_final=sum(1 for r in rs if r.get("stage") == "no_final" or (r.get("has_final") is False)), n=len(rs))
out["_tokens"] = tok
out["_meta"] = dict(n_records_stock=len(B), n_records_v5_2=len(T), missing_stock=sum(1 for r in B if r.get("finish") == "error" or r.get("stage") == "generation"), missing_v5_2=sum(1 for r in T if r.get("finish") == "error" or r.get("stage") == "generation"),
                    bootstrap="paired over prompts, 4000 resamples, numpy default_rng(0)", std="ddof=1 over the 3 seeds")
json.dump(out, open(os.path.join(ROOT, "results", "mythic_scorecard.json"), "w"), indent=1)
L = ["# Mythic-Create eval v5.2 -- Track B matched 3-seed scorecard (Stock vs v5.2)", "",
     "Same Modal H200 app run, same job file, vLLM v0.35.0, --max-model-len 20480, T 0.6 / top_p 0.95. P1/P2: reasoning_effort 0.9, 16,384 cap, seeds 801-803. "
     "P3: effort 0.0, 2,048 cap, seeds 1001-1003. P4: effort 0.0, 2,048 cap, seeds 1101-1103. 100% of runs reported (missing generations count as fails).", "",
     "| Metric | Stock | v5.2 | Delta pts [95% CI] |", "|---|---|---|---|"]
for k, v in out.items():
    if k.startswith("_"): continue
    L.append(f"| {v['label']} | {v['base_mean']:.1f} +/- {v['base_std']:.1f}% ({v['base_pass']}/{v['n_runs_base']}) | {v['tuned_mean']:.1f} +/- {v['tuned_std']:.1f}% ({v['tuned_pass']}/{v['n_runs_tuned']}) | {v['delta']:+.1f} [{v['ci95'][0]:+.1f}, {v['ci95'][1]:+.1f}] |")
L += ["", "## Tokens and caps", "", "| Pillar | Stock mean tokens | Stock cap hits | v5.2 mean tokens | v5.2 cap hits |", "|---|---|---|---|---|"]
for pl, d in tok.items(): L.append(f"| {pl} | {d['stock']['mean_ctoks']} | {d['stock']['cap_hits']}/{d['stock']['n']} | {d['v5_2']['mean_ctoks']} | {d['v5_2']['cap_hits']}/{d['v5_2']['n']} |")
L += ["", f"Records: Stock {len(B)}, v5.2 {len(T)} (expected 480 each). Missing generations: Stock {out['_meta']['missing_stock']}, v5.2 {out['_meta']['missing_v5_2']}."]
open(os.path.join(ROOT, "results", "MYTHIC_SCORECARD.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
