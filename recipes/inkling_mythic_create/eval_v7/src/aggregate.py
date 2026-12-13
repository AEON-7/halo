#!/usr/bin/env python3
"""aggregate.py -- eval v7 FINAL B1-B5 statistics from results/scores_{stock,v5_2}.jsonl -> summary.json.
Unit of analysis = prompt (pass averaged over its 3 seeds); missing/errored rows count as fails. Paired bootstrap over prompts (10k, rng seed 0)."""
import json, os, random, statistics as st, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
SEEDS = [2001, 2002, 2003]; BLOCKS = ["B1", "B2", "B3", "B4", "B5"]; EFF0 = {"B2", "B3", "B4"}
NAMES = dict(B1="Interactive science dashboards", B2="Direct SVG diagrams", B3="Direct data (SQL/regex/transforms/extraction)", B4="Unseen tool calling", B5="Playable HTML5 games")
P = [json.loads(l) for l in open(os.path.join(ROOT, "prompts_190.jsonl"))]
IDS = {b: [p["id"] for p in P if p["block"] == b] for b in BLOCKS}
def load(tag):
    d = {}
    for l in open(os.path.join(ROOT, "results", f"scores_{tag}.jsonl")):
        o = json.loads(l); d[(o["id"], o["seed"])] = o
    return d
M = {m: load(m) for m in ("stock", "v5_2")}
def g(m, i, s, k, default=False):
    o = M[m].get((i, s)); return default if o is None else o.get(k, default)
def pm(m, i, k="pass"): return sum(bool(g(m, i, s, k)) for s in SEEDS) / len(SEEDS)
def boot(ids, k="pass", n=10000):
    rng = random.Random(0); d = [pm("v5_2", i, k) - pm("stock", i, k) for i in ids]; N = len(d); out = []
    for _ in range(n): out.append(sum(d[rng.randrange(N)] for _ in range(N)) / N)
    out.sort(); return [round(100 * out[int(0.025 * n)], 1), round(100 * out[int(0.975 * n) - 1], 1)]
def stats(ids, eff0):
    r = dict(n_prompts=len(ids), n_rows_per_model=len(ids) * 3)
    for m in ("stock", "v5_2"):
        per_seed = [100 * sum(bool(g(m, i, s, "pass")) for i in ids) / len(ids) for s in SEEDS]
        rows = [M[m].get((i, s)) for i in ids for s in SEEDS]
        x = dict(pass_pct=round(st.mean(per_seed), 1), seed_std=round(st.pstdev(per_seed), 1), per_seed=[round(v, 1) for v in per_seed],
                 missing_rows=sum(o is None for o in rows), cap_hits=sum(bool(o and o.get("cap_hit")) for o in rows),
                 mean_tokens=round(st.mean([o.get("ctoks") or 0 for o in rows if o]), 0) if any(rows) else None)
        if eff0:
            x["obedience_pct"] = round(100 * sum(bool(o and o.get("obedient")) for o in rows) / len(rows), 1)
            x["lenient_pct"] = round(100 * sum(bool(o and o.get("lenient_pass")) for o in rows) / len(rows), 1)
        r[m] = x
    r["delta_pts"] = round(r["v5_2"]["pass_pct"] - r["stock"]["pass_pct"], 1); r["delta_ci95"] = boot(ids)
    if eff0: r["lenient_delta_pts"] = round(r["v5_2"]["lenient_pct"] - r["stock"]["lenient_pct"], 1); r["lenient_delta_ci95"] = boot(ids, "lenient_pass")
    w = sum(pm("v5_2", i) > pm("stock", i) for i in ids); l = sum(pm("v5_2", i) < pm("stock", i) for i in ids)
    r["prompt_wins"], r["prompt_losses"], r["prompt_ties"] = w, l, len(ids) - w - l
    return r
S = dict(seeds=SEEDS, blocks={})
for b in BLOCKS: S["blocks"][b] = dict(name=NAMES[b], **stats(IDS[b], b in EFF0))
S["pooled_B1_B5"] = stats([i for b in BLOCKS[:5] for i in IDS[b]], False)
# showcase candidates: v5.2 passes all 3 seeds, Stock passes at most 1 of 3
show = {}
for b in ("B1", "B5", "B2"):
    c = []
    for i in IDS[b]:
        v, s_ = pm("v5_2", i), pm("stock", i)
        if v == 1 and s_ <= 1 / 3:
            c.append(dict(id=i, stock_pass_of_3=round(3 * s_), path=os.path.relpath(os.path.join(ROOT, "results", "v5_2", b, i, "s2001"), ROOT)))
    show[b] = c
S["showcase_candidates"] = show
json.dump(S, open(os.path.join(ROOT, "summary.json"), "w"), indent=1)
def row(n, r):
    a, b = r["stock"], r["v5_2"]
    return f"{n:<46} Stock {a['pass_pct']:5.1f}±{a['seed_std']:<4} v5.2 {b['pass_pct']:5.1f}±{b['seed_std']:<4} Δ {r['delta_pts']:+5.1f} CI {r['delta_ci95']} W/L {r['prompt_wins']}/{r['prompt_losses']} caps {a['cap_hits']}/{b['cap_hits']}"
for b in BLOCKS: print(row(b + " " + NAMES[b][:40], S["blocks"][b]))
print(row("POOLED B1-B5", S["pooled_B1_B5"]))
print({b: len(v) for b, v in show.items()})
