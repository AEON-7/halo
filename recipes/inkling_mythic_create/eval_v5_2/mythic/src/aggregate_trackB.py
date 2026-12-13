#!/usr/bin/env python3
"""aggregate_trackB.py : Track B matched 3-seed scorecard (Stock vs v5.2). Per-seed mean +/- std (ddof=1 over the 3 seeds) and a paired bootstrap
95% CI of the difference (4,000 resamples over prompts; each prompt's score = its mean over the 3 seeds; numpy default_rng(0)). 100% of runs reported."""
import json, os, sys, numpy as np
from collections import defaultdict
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def load(tag): return [json.loads(l) for l in open(os.path.join(ROOT, "results", tag, "records.jsonl"))]
BASE_TAG, OUR_TAG = (sys.argv[1], sys.argv[2]) if len(sys.argv) > 2 else ("stock", "v5_2")   # usage: aggregate_trackB.py [BASE_TAG OUR_TAG]
B, T = load(BASE_TAG), load(OUR_TAG)
# Pooled headline: Direct Mode (p4_direct) counts only when the run obeyed reasoning_effort=0 (no thinking block) AND passed its verifier ("both"),
# the same rule P3 strict applies. The functional pass that ignores obedience stays reported as p4_task_pass and its subsets.
for _r in B + T: _r["pass_strict"] = bool(_r.get("both")) if _r["pillar"] == "p4_direct" else bool(_r.get("pass"))
P1_HELD_FR = {"f1_mandelbrot", "f2_julia", "f3_burning_ship", "f4_newton", "f5_lyapunov", "f6_mandelbulb"}; P1_HELD_GM = {"g1_lunar_lander", "g2_asteroids", "g3_breakout", "g4_tetris", "g5_snake", "g6_arena_shooter"}
SEL = {
 "overall_4pillar": ("All 4 pillars pooled (160 prompts x 3 seeds = 480 runs/model; Direct Mode counts only when obeyed AND correct)", lambda r: True, "pass_strict"),
 "p1_html": ("Interactive HTML5 Apps & Games (36 prompts)", lambda r: r["pillar"] == "p1_html", "pass"),
 "p1_new24": ("Interactive HTML5 - 24 new held-out tasks", lambda r: r["pillar"] == "p1_html" and r["id"][0] == "h", "pass"),
 "p1_new_visuals16": ("Interactive HTML5 - new generative visuals & fractals (16)", lambda r: r["pillar"] == "p1_html" and r["id"][0] == "h" and int(r["id"][1:3]) <= 16, "pass"),
 "p1_new_games8": ("Interactive HTML5 - new playable games (8)", lambda r: r["pillar"] == "p1_html" and r["id"][0] == "h" and int(r["id"][1:3]) >= 17, "pass"),
 "p1_pf_fractals6": ("Interactive HTML5 - held-out Pathfinder fractals (6)", lambda r: r["id"] in P1_HELD_FR, "pass"),
 "p1_pf_games6": ("Interactive HTML5 - held-out Pathfinder games (6)", lambda r: r["id"] in P1_HELD_GM, "pass"),
 "p2_sim": ("Executable Physics Simulations - full suite (24 prompts)", lambda r: r["pillar"] == "p2_sim", "pass"),
 "p2_new18": ("Executable Physics Simulations - 18 new held-out simulations", lambda r: r["pillar"] == "p2_sim" and r["id"][0] == "s", "pass"),
 "p2_pf_physics6": ("Executable Physics Simulations - held-out Pathfinder physics (6)", lambda r: r["pillar"] == "p2_sim" and r["id"][0] == "p", "pass"),
 "p3_strict": ("Unseen Tool-Call JSON - strict: bare JSON + schema + correct arguments, no thinking (effort 0, 60 prompts)", lambda r: r["pillar"] == "p3_tool", "strict_pass"),
 "p3_no_thinking": ("Unseen Tool-Call JSON - answered directly (no thinking block)", lambda r: r["pillar"] == "p3_tool", "no_thinking"),
 "p3_parses_raw": ("Unseen Tool-Call JSON - final reply is valid JSON as-is", lambda r: r["pillar"] == "p3_tool", "parses_raw"),
 "p3_lenient": ("Unseen Tool-Call JSON - lenient: any correct, schema-valid JSON object in the final answer (thinking and fences allowed)", lambda r: r["pillar"] == "p3_tool", "lenient_pass"),
 "p4_task_pass": ("Direct Mode (No-Think) - functional pass ignoring obedience (Stock opens a thinking block despite effort 0; not counted in the pooled headline)", lambda r: r["pillar"] == "p4_direct", "task_pass"),
 "p4_obedience": ("Direct Mode (No-Think) - mode obedience (no thinking block at effort 0)", lambda r: r["pillar"] == "p4_direct", "obedient"),
 "p4_both": ("Direct Mode (No-Think) - verified pass: obeyed AND functionally correct (effort 0, 2k cap, 40 prompts; the Direct Mode score in the pooled headline)", lambda r: r["pillar"] == "p4_direct", "both"),
 "p4_python20": ("Direct Mode - Python functions with unit tests (20), functional pass ignoring obedience", lambda r: r["pillar"] == "p4_direct" and r["id"][0] == "d", "task_pass"),
 "p4_svg10": ("Direct Mode - SVG drawings (10), functional pass ignoring obedience", lambda r: r["pillar"] == "p4_direct" and r["id"][0] == "v", "task_pass"),
 "p4_data10": ("Direct Mode - SQL / regex / CSV->JSON data tasks (10), functional pass ignoring obedience", lambda r: r["pillar"] == "p4_direct" and r["id"][0] in "qrj", "task_pass"),
}
for dom in ("devops", "robotics", "cadsim", "lab", "data", "ops"):
    SEL[f"p3_dom_{dom}"] = (f"Unseen Tool-Call JSON - domain {dom} (10), strict", (lambda d: lambda r: r["pillar"] == "p3_tool" and r["id"].startswith(f"t_{d}_"))(dom), "strict_pass")
# Appended last so it does not shift the bootstrap stream of any row above: the earlier pooled definition, kept for transparency.
SEL["overall_functional_pass"] = ("All 4 pillars pooled, Direct Mode counted by functional pass ignoring obedience (earlier headline definition; not the headline)", lambda r: True, "pass")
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
     "Same Modal H200 app run, same job file, vLLM v0.35.0, --max-model-len 20480, T 0.6 / top_p 0.95. Interactive HTML5 + Physics Simulations: reasoning_effort 0.9, 16,384 cap, seeds 801-803. "
     "Tool-Call JSON: effort 0.0, 2,048 cap, seeds 1001-1003. Direct Mode: effort 0.0, 2,048 cap, seeds 1101-1103; it counts in the pooled headline only when obeyed AND correct. 100% of runs reported (missing generations count as fails).", "",
     "| Metric | Stock | v5.2 | Delta pts [95% CI] |", "|---|---|---|---|"]
for k, v in out.items():
    if k.startswith("_"): continue
    L.append(f"| {v['label']} | {v['base_mean']:.1f} +/- {v['base_std']:.1f}% ({v['base_pass']}/{v['n_runs_base']}) | {v['tuned_mean']:.1f} +/- {v['tuned_std']:.1f}% ({v['tuned_pass']}/{v['n_runs_tuned']}) | {v['delta']:+.1f} [{v['ci95'][0]:+.1f}, {v['ci95'][1]:+.1f}] |")
L += ["", "## Tokens and caps", "", "| Pillar | Stock mean tokens | Stock cap hits | v5.2 mean tokens | v5.2 cap hits |", "|---|---|---|---|---|"]
for pl, d in tok.items(): L.append(f"| {pl} | {d['stock']['mean_ctoks']} | {d['stock']['cap_hits']}/{d['stock']['n']} | {d['v5_2']['mean_ctoks']} | {d['v5_2']['cap_hits']}/{d['v5_2']['n']} |")
L += ["", f"Records: Stock {len(B)}, v5.2 {len(T)} (expected 480 each). Missing generations: Stock {out['_meta']['missing_stock']}, v5.2 {out['_meta']['missing_v5_2']}."]
open(os.path.join(ROOT, "results", "MYTHIC_SCORECARD.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
