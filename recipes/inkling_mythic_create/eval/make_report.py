#!/usr/bin/env python3
"""make_report.py -> ../../EVAL_V4.md  (ours vs stock tables with paired-bootstrap 95% CIs from results/*.jsonl)."""
import json, os, random, statistics, sys, datetime
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "results")
def jl(p):
    p = os.path.join(R, p)
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else None
def js(p):
    p = os.path.join(R, p)
    return json.load(open(p)) if os.path.exists(p) else None
random.seed(7)
def boot(a, b, B=4000):  # a,b: dict id -> value (paired); returns (mean_delta, lo, hi)
    ids = sorted(set(a) & set(b))
    if not ids: return None
    d = [b[i] - a[i] for i in ids]; m = sum(d) / len(d); bs = []
    for _ in range(B):
        s = [d[random.randrange(len(d))] for _ in range(len(d))]; bs.append(sum(s) / len(s))
    bs.sort(); return m, bs[int(.025 * B)], bs[int(.975 * B)]
def per_item(rows, key, f):
    acc = {}
    for r in rows: acc.setdefault(r[key], []).append(f(r))
    return {k: sum(v) / len(v) for k, v in acc.items()}
def pct(x): return "n/a" if x is None else "%.1f" % (100 * x)
def dl(t):
    if not t: return "n/a"
    return "%+.1f [%+.1f, %+.1f]" % (100 * t[0], 100 * t[1], 100 * t[2])
out = []; P = out.append
P("# EVAL_V4 — ours (Inkling-Mythic-Create main = SFT+SMPO) vs stock Inkling-2-Mini\n")
P("Generated %s by recipe_final/eval/ab/make_report.py. Deltas are ours − stock in percentage points with paired-bootstrap 95%% CI (4000 resamples over items).\n" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M %Z"))
# ---- math
mo, ms = jl("ours_math.jsonl"), jl("stock_math.jsonl")
if mo and ms:
    P("## GSM8K + MATH-500 (v2 FINAL_EVAL protocol: 100+100 items x 3 seeds, T0.6 top_p0.95, effort 0.9, max 8192)\n")
    P("| Subset | n (resp.) | Stock acc | Ours acc | Δ pts [95% CI] | Stock loop | Ours loop | Stock trunc | Ours trunc | Stock no-final | Ours no-final | Stock mean tok | Ours mean tok |")
    P("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    def block(name, f):
        a = [r for r in ms if f(r)]; b = [r for r in mo if f(r)]
        d = boot(per_item(a, "id", lambda r: float(r["correct"])), per_item(b, "id", lambda r: float(r["correct"])))
        g = lambda rs, k: sum(bool(k(r)) for r in rs) / max(1, len(rs))
        P("| %s | %d | %s | %s | %s | %s | %s | %s | %s | %s | %s | %.0f | %.0f |" % (name, len(b), pct(g(a, lambda r: r["correct"])), pct(g(b, lambda r: r["correct"])), dl(d),
          pct(g(a, lambda r: r["loop"])), pct(g(b, lambda r: r["loop"])), pct(g(a, lambda r: r["finish"] == "length")), pct(g(b, lambda r: r["finish"] == "length")),
          pct(g(a, lambda r: r["no_final"])), pct(g(b, lambda r: r["no_final"])), sum(r["ctoks"] for r in a) / max(1, len(a)), sum(r["ctoks"] for r in b) / max(1, len(b))))
    block("ALL (200)", lambda r: True); block("GSM8K (100)", lambda r: r["src"] == "gsm8k_test"); block("MATH-500 (100)", lambda r: r["src"] == "math500")
    P("")
    P("Per-seed accuracy (ALL): " + "; ".join("%s seed%d stock %s / ours %s" % ("", s, pct(sum(r["correct"] for r in ms if r["s"] == s) / max(1, sum(1 for r in ms if r["s"] == s))), pct(sum(r["correct"] for r in mo if r["s"] == s) / max(1, sum(1 for r in mo if r["s"] == s)))) for s in sorted({r["s"] for r in mo})))
    P("\nThinking-gate (non-empty thinking) — stock %s / ours %s of responses.\n" % (pct(sum(bool(r.get("think")) for r in ms) / len(ms)), pct(sum(bool(r.get("think")) for r in mo) / len(mo))))
    P("Reference (different model/mix, v2 run): ours 90.33 vs stock 87.83 on the same 200-item/3-seed protocol.\n")
# ---- v4
vo, vs = jl("ours.v4.s0.jsonl"), jl("stock.v4.s0.jsonl")
if vo and vs:
    P("## eval_v4 fresh holdouts (437 items; executed-code gold checks; seed 0; effort 0.9, max 8192; answer channel only)\n")
    P("| Set | n | Stock pass | Ours pass | Δ pts [95% CI] | Stock trunc | Ours trunc | Stock no-final | Ours no-final | Stock mean tok | Ours mean tok |")
    P("|---|---|---|---|---|---|---|---|---|---|---|")
    sets = ["ALL"] + sorted({r["set"] for r in vo})
    for s in sets:
        a = [r for r in vs if s == "ALL" or r["set"] == s]; b = [r for r in vo if s == "ALL" or r["set"] == s]
        d = boot({r["id"]: float(r["pass"]) for r in a}, {r["id"]: float(r["pass"]) for r in b})
        g = lambda rs, k: sum(bool(k(r)) for r in rs) / max(1, len(rs))
        P("| %s | %d | %s | %s | %s | %s | %s | %s | %s | %.0f | %.0f |" % (s, len(b), pct(g(a, lambda r: r["pass"])), pct(g(b, lambda r: r["pass"])), dl(d), pct(g(a, lambda r: r["finish"] == "length")), pct(g(b, lambda r: r["finish"] == "length")),
          pct(g(a, lambda r: r["no_final"])), pct(g(b, lambda r: r["no_final"])), sum(r["ctoks"] for r in a) / max(1, len(a)), sum(r["ctoks"] for r in b) / max(1, len(b))))
    P("\nCaveat: eval_v4 was built from the same task families/templates as part of the training mix (fresh items, decontaminated to 0 verbatim/13-gram/skeleton/Jaccard collisions, but family-template overlap is by design). It measures in-distribution tool/sim skill, not general transfer; the stock model has not seen these templates.\n")
# ---- ifeval
io, is_ = jl("ours.ifeval.s0.jsonl"), jl("stock.ifeval.s0.jsonl")
if io and is_:
    P("## IFEval (541 prompts; seed 0; effort 0.9, max 8192; official lm-eval ifeval checker; answer channel only)\n")
    P("| Metric | Stock | Ours | Δ pts [95% CI] |"); P("|---|---|---|---|")
    for name, k in (("prompt-level strict", "strict_p"), ("prompt-level loose", "loose_p")):
        d = boot({r["id"]: float(r[k]) for r in is_}, {r["id"]: float(r[k]) for r in io})
        P("| %s | %s | %s | %s |" % (name, pct(sum(r[k] for r in is_) / len(is_)), pct(sum(r[k] for r in io) / len(io)), dl(d)))
    for name, k in (("inst-level strict", "strict_i"), ("inst-level loose", "loose_i")):
        a = sum(sum(r[k]) for r in is_) / sum(len(r[k]) for r in is_); b = sum(sum(r[k]) for r in io) / sum(len(r[k]) for r in io)
        P("| %s | %s | %s | %+.1f |" % (name, pct(a), pct(b), 100 * (b - a)))
    g = lambda rs, k: sum(bool(k(r)) for r in rs) / len(rs)
    P("| truncation rate | %s | %s | |" % (pct(g(is_, lambda r: r["finish"] == "length")), pct(g(io, lambda r: r["finish"] == "length"))))
    P("| no-final rate | %s | %s | |" % (pct(g(is_, lambda r: r["no_final"])), pct(g(io, lambda r: r["no_final"]))))
    P("| thinking-gate rate | %s | %s | |" % (pct(g(is_, lambda r: r["think"])), pct(g(io, lambda r: r["think"]))))
    P("| mean output tokens | %.0f | %.0f | |\n" % (sum(r["ctoks"] for r in is_) / len(is_), sum(r["ctoks"] for r in io) / len(io)))
# ---- tool json
to, ts = js("ours.tooljson.s0.summary.json"), js("stock.tooljson.s0.summary.json")
if to and ts:
    P("## Tool-call JSON (76 held-out prompts disjoint from training prompts; strict json.loads of the answer channel; seed 0)\n")
    P("| Subset | n | Stock strict pass | Ours strict pass | Stock fence rate | Ours fence rate | Stock trunc | Ours trunc | Stock mean tok | Ours mean tok |"); P("|---|---|---|---|---|---|---|---|---|---|")
    for k, nm in (("all", "ALL"), ("with_no_fence_instruction", "with 'no fences' line"), ("plain_no_instruction", "plain (no instruction)")):
        a, b = ts[k], to[k]
        P("| %s | %d | %s | %s | %s | %s | %s | %s | %.0f | %.0f |" % (nm, b["n"], pct(a["strict_json_pass"]), pct(b["strict_json_pass"]), pct(a["fence_rate"]), pct(b["fence_rate"]), pct(a["trunc_rate"]), pct(b["trunc_rate"]), a["mean_ctoks"], b["mean_ctoks"]))
    P("")
open(os.path.join(H, "..", "..", "EVAL_V4.body.md"), "w").write("\n".join(out)); print("\n".join(out))
