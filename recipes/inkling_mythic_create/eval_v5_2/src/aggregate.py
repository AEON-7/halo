"""aggregate.py ROOT TAG_BASE TAG_TUNED OUT.json : matched scorecard from the local scorer outputs under ROOT.
Per suite: per-seed pass rate for each model, mean and sample std over seeds, delta of means, and a paired bootstrap 95% CI over prompts
(all seeds of a prompt resampled together; 4000 resamples, rng seed 0). Pure stdlib."""
import json, os, sys, glob, random, statistics as st
ROOT, B, T, OUT = sys.argv[1:5]
SEEDS = dict(ifeval=(0, 1, 2), math=(0, 1, 2), tooljson=(0, 1, 2), pathfinder=(801, 802, 803), cad32=(601, 602, 603), cad_complex=(901, 902, 903),
             direct_eda=(401, 402, 403, 404, 405), native=(501, 502, 503, 504, 505))
def load_text(tag):
    d = {}
    for s in SEEDS["ifeval"]:
        for r in map(json.loads, open(f"{ROOT}/ab/results/{tag}.ifeval.s{s}.jsonl")):
            d.setdefault("ifeval", {}).setdefault(r["id"], {})[s] = dict(ok=r["strict_p"], loose=r["loose_p"], cap=r["finish"] == "length", ctoks=r["ctoks"],
                                                                        ninst=len(r["strict_i"]), sinst=sum(r["strict_i"]))
    for r in map(json.loads, open(f"{ROOT}/ab/results/{tag}_math.jsonl")):
        sub = "gsm8k" if r["src"].startswith("gsm8k") else "math500"
        rec = dict(ok=bool(r["correct"]), cap=r["finish"] == "length", loop=bool(r.get("loop")), ctoks=r["ctoks"], err=r["finish"] == "error")
        d.setdefault("math", {}).setdefault(r["id"], {})[r["s"]] = rec
        d.setdefault(sub, {}).setdefault(r["id"], {})[r["s"]] = rec
    for s in SEEDS["tooljson"]:
        for r in map(json.loads, open(f"{ROOT}/ab/results/{tag}.tooljson.s{s}.jsonl")):
            rec = dict(ok=r["strict_ok"], cap=r["finish"] == "length", ctoks=r["ctoks"])
            d.setdefault("tooljson", {}).setdefault(r["id"], {})[s] = rec
            if not r["fence_instr"]: d.setdefault("tooljson_plain", {}).setdefault(r["id"], {})[s] = rec
    return d
def load_art(tag):
    d = {}
    for bench in ("pathfinder", "cad32", "cad_complex", "direct_eda", "native"):
        for p in glob.glob(f"{ROOT}/{bench}/results/{tag}/*/s*/record.json"):
            r = json.load(open(p)); s = int(os.path.basename(os.path.dirname(p))[1:])
            if s not in SEEDS[bench]: continue
            m = r.get("metrics") or {}
            rec = dict(ok=bool(r["pass"]), cap=r.get("finish") == "length", ctoks=r.get("ctoks") or 0, cat=r.get("category"),
                       wt=bool(m.get("stl_watertight")) if isinstance(m, dict) else False)
            d.setdefault(bench, {}).setdefault(r["id"], {})[s] = rec
            if bench == "pathfinder": d.setdefault("pathfinder_" + str(r.get("category")), {}).setdefault(r["id"], {})[s] = rec
    return d
def seed_rates(items, seeds, key="ok"):
    return [sum(items[i][s][key] for i in items if s in items[i]) / max(1, sum(1 for i in items if s in items[i])) for s in seeds]
def boot(bi, ti, seeds, n=4000):
    ids = sorted(set(bi) & set(ti)); rng = random.Random(0)
    def m(x, sel): 
        v = [x[i][s]["ok"] for i in sel for s in seeds if s in x[i]]; return sum(v) / max(1, len(v))
    ds = []
    for _ in range(n):
        sel = [ids[rng.randrange(len(ids))] for _ in ids]; ds.append(m(ti, sel) - m(bi, sel))
    ds.sort(); return [round(ds[int(0.025 * n)], 4), round(ds[int(0.975 * n) - 1], 4)]
base = {**load_text(B), **load_art(B)}; tuned = {**load_text(T), **load_art(T)}
out = {}
for suite in sorted(set(base) & set(tuned)):
    root = suite.split("_")[0] if suite.startswith(("pathfinder_",)) else suite
    seeds = SEEDS.get(root, SEEDS.get({"gsm8k": "math", "math500": "math", "tooljson_plain": "tooljson"}.get(suite, suite), (0, 1, 2)))
    b, t = base[suite], tuned[suite]
    bs, ts = seed_rates(b, seeds), seed_rates(t, seeds)
    row = dict(n_prompts=len(t), seeds=list(seeds), runs_per_model=sum(len(v) for v in t.values()),
               base_per_seed=[round(x, 4) for x in bs], tuned_per_seed=[round(x, 4) for x in ts],
               base_mean=round(st.mean(bs), 4), base_std=round(st.stdev(bs), 4) if len(bs) > 1 else 0.0,
               tuned_mean=round(st.mean(ts), 4), tuned_std=round(st.stdev(ts), 4) if len(ts) > 1 else 0.0,
               base_pass=sum(v[s]["ok"] for v in b.values() for s in v), tuned_pass=sum(v[s]["ok"] for v in t.values() for s in v),
               base_runs=sum(len(v) for v in b.values()),
               base_caps=sum(v[s]["cap"] for v in b.values() for s in v), tuned_caps=sum(v[s]["cap"] for v in t.values() for s in v),
               base_mean_ctoks=round(st.mean([v[s]["ctoks"] for v in b.values() for s in v]), 1), tuned_mean_ctoks=round(st.mean([v[s]["ctoks"] for v in t.values() for s in v]), 1))
    row["delta"] = round(row["tuned_mean"] - row["base_mean"], 4); row["ci95"] = boot(b, t, seeds)
    if suite in ("math", "gsm8k", "math500"):
        row["base_loop"] = sum(v[s]["loop"] for v in b.values() for s in v); row["tuned_loop"] = sum(v[s]["loop"] for v in t.values() for s in v)
        row["base_err"] = sum(v[s]["err"] for v in b.values() for s in v); row["tuned_err"] = sum(v[s]["err"] for v in t.values() for s in v)
    if suite == "ifeval":
        row["base_loose_mean"] = round(st.mean(seed_rates(b, seeds, "loose")), 4); row["tuned_loose_mean"] = round(st.mean(seed_rates(t, seeds, "loose")), 4)
        for nm, x in (("base", b), ("tuned", t)):
            row[nm + "_inst_strict"] = round(sum(v[s]["sinst"] for v in x.values() for s in v) / sum(v[s]["ninst"] for v in x.values() for s in v), 4)
            fin = [v[s]["ok"] for v in x.values() for s in v if not v[s]["cap"]]; row[nm + "_strict_finished_only"] = round(sum(fin) / max(1, len(fin)), 4)
    if suite in ("cad32", "cad_complex"):
        row["base_watertight"] = sum(v[s]["wt"] for v in b.values() for s in v); row["tuned_watertight"] = sum(v[s]["wt"] for v in t.values() for s in v)
    out[suite] = row
json.dump(out, open(OUT, "w"), indent=1)
for k, v in out.items():
    print(f"{k:22s} base {v['base_mean']:.4f}±{v['base_std']:.4f}  tuned {v['tuned_mean']:.4f}±{v['tuned_std']:.4f}  d {v['delta']:+.4f} {v['ci95']}  pass {v['base_pass']}/{v['base_runs']} vs {v['tuned_pass']}/{v['runs_per_model']}  caps {v['base_caps']}/{v['tuned_caps']}")
