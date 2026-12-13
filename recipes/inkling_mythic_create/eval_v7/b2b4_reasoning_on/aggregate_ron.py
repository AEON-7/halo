import json, os, random, statistics as st
D = os.path.dirname(os.path.abspath(__file__)); S0 = "/workspace/halo/eval_v7_final_b1b5"
SEEDS = [2001, 2002, 2003]; TAGS = ("stock", "v5_2")
P = [json.loads(l) for l in open(S0 + "/prompts_190.jsonl")]
IDS = {b: [p["id"] for p in P if p["block"] == b] for b in ["B1", "B2", "B3", "B4", "B5"]}
def load(path):
    d = {}
    for l in open(path): o = json.loads(l); d[(o["id"], o["seed"])] = o
    return d
RON = {m: load(f"{D}/results/scores_{m}.jsonl") for m in TAGS}        # B2-B4 effort 0.9 / 8k
FRZ = {m: load(f"{S0}/results/scores_{m}.jsonl") for m in TAGS}      # frozen B1..B5 as published (B2-B4 effort 0)
def src_for(b, kind):
    return RON if (kind == "ron" and b in ("B2", "B3", "B4")) or kind == "ron_only" else FRZ
def getter(kind):
    # kind: "ron" = B1/B5 frozen + B2-B4 new; "e0" = fully frozen (B2-B4 effort 0 strict)
    def g(m, b, i, s, k):
        o = (RON if (kind == "ron" and b in ("B2", "B3", "B4")) else FRZ)[m].get((i, s)); return o
    return g
def stats(blocks, kind, n=10000, key="pass"):
    g = getter(kind); items = [(b, i) for b in blocks for i in IDS[b]]; N = len(items); r = dict(n_prompts=N, n_rows_per_model=N * 3)
    pm = {m: [sum(bool((g(m, b, i, s, key) or {}).get(key)) for s in SEEDS) / 3 for b, i in items] for m in TAGS}
    for m in TAGS:
        per_seed = [100 * sum(bool((g(m, b, i, s, key) or {}).get(key)) for b, i in items) / N for s in SEEDS]
        rows = [g(m, b, i, s, key) for b, i in items for s in SEEDS]
        r[m] = dict(pass_pct=round(st.mean(per_seed), 1), seed_std=round(st.pstdev(per_seed), 1), per_seed=[round(v, 1) for v in per_seed],
                    missing_rows=sum(o is None for o in rows), cap_hits=sum(bool(o and o.get("cap_hit")) for o in rows),
                    mean_tokens=round(st.mean([(o or {}).get("ctoks") or 0 for o in rows])),
                    thinking_rate_pct=round(100 * sum(bool(o and o.get("thinking")) for o in rows) / len(rows), 1),
                    has_final_pct=round(100 * sum(bool(o and o.get("has_final")) for o in rows) / len(rows), 1))
    r["delta_pts"] = round(r["v5_2"]["pass_pct"] - r["stock"]["pass_pct"], 1)
    d = [a - b for a, b in zip(pm["v5_2"], pm["stock"])]; rng = random.Random(0); bs = sorted(sum(d[rng.randrange(N)] for _ in range(N)) / N for _ in range(n))
    r["delta_ci95"] = [round(100 * bs[int(0.025 * n)], 1), round(100 * bs[int(0.975 * n) - 1], 1)]
    w = sum(x > 0 for x in d); l = sum(x < 0 for x in d); r["prompt_wins"], r["prompt_losses"], r["prompt_ties"] = w, l, N - w - l
    return r
S = dict(seeds=SEEDS, settings="B2-B4: reasoning_effort=0.9, max_tokens=8192; B1/B5 frozen (effort 0.9, 16384)", ron={}, effort0_reference={}, combined_all_effort09={})
NAMES = dict(B1="Interactive science dashboards", B2="Direct SVG diagrams", B3="Direct data", B4="Unseen tool calling", B5="Playable HTML5 games")
for b in ("B2", "B3", "B4"): S["ron"][b] = dict(name=NAMES[b], **stats([b], "ron")); S["effort0_reference"][b] = dict(name=NAMES[b], **stats([b], "e0"))
S["ron"]["B2_B4_pooled"] = stats(["B2", "B3", "B4"], "ron"); S["effort0_reference"]["B2_B4_pooled"] = stats(["B2", "B3", "B4"], "e0")
for b in ("B1", "B5"): S["combined_all_effort09"][b] = dict(name=NAMES[b], **stats([b], "ron"))
for b in ("B2", "B3", "B4"): S["combined_all_effort09"][b] = S["ron"][b]
S["combined_all_effort09"]["B1_B5_pooled"] = stats(["B1", "B2", "B3", "B4", "B5"], "ron")
S["effort0_reference"]["B1_B5_published_mixed"] = stats(["B1", "B2", "B3", "B4", "B5"], "e0")
json.dump(S, open(D + "/summary.json", "w"), indent=1)
def row(n, r):
    a, b = r["stock"], r["v5_2"]
    return f"| {n} | {a['pass_pct']}±{a['seed_std']} | {b['pass_pct']}±{b['seed_std']} | {r['delta_pts']:+.1f} | [{r['delta_ci95'][0]:+.1f}, {r['delta_ci95'][1]:+.1f}] | {r['prompt_wins']}/{r['prompt_losses']}/{r['prompt_ties']} | {a['cap_hits']} → {b['cap_hits']} | {a['mean_tokens']} → {b['mean_tokens']} |"
H = "| Block | Stock pass % ±seed std | v5.2 pass % ±seed std | Δ pts | 95% CI (10k paired bootstrap) | W/L/T prompts | cap hits Stock→v5.2 | mean tokens Stock→v5.2 |\n|---|---|---|---|---|---|---|---|"
out = [H.replace("cap hits", "8k cap hits")]
for b in ("B2", "B3", "B4"): out.append(row(f"{b} {NAMES[b]}", S["ron"][b]))
out.append(row("**B2–B4 pooled**", S["ron"]["B2_B4_pooled"]))
ref = [H.replace("cap hits", "2k cap hits")]
for b in ("B2", "B3", "B4"): ref.append(row(f"{b} {NAMES[b]} (effort 0 strict)", S["effort0_reference"][b]))
ref.append(row("**B2–B4 pooled (effort 0 strict)**", S["effort0_reference"]["B2_B4_pooled"]))
comb = [H.replace("cap hits", "cap hits (8k B2–B4 / 16k B1,B5)")]
for b in ("B1", "B2", "B3", "B4", "B5"): comb.append(row(f"{b} {NAMES[b]}", S["combined_all_effort09"][b]))
comb.append(row("**B1–B5 pooled, all effort 0.9**", S["combined_all_effort09"]["B1_B5_pooled"]))
comb.append(row("B1–B5 pooled as published (B2–B4 effort 0 strict)", S["effort0_reference"]["B1_B5_published_mixed"]))
open(D + "/_tables.md", "w").write("### A. B2–B4 with reasoning ON (effort 0.9, 8192 cap)\n" + "\n".join(out) + "\n\n### B. Reference: same prompts at effort 0 strict (2048 cap), published\n" + "\n".join(ref) + "\n\n### C. Combined B1–B5, all effort 0.9\n" + "\n".join(comb) + "\n")
print(open(D + "/_tables.md").read())
