#!/usr/bin/env python3
"""contam_check.py -- word 8/13-gram overlap of the 190 eval-v7 prompts vs ALL training text (Data-v4 phase1-3 + smpo_pairs, v5.x GRPO optB_rep8,
v5 prompt pool), vs Track A + Track B (Mythic Eval-v5_2) prompts, vs the 300-prompt discovery sweep AND vs the 220-prompt eval v6 B1-B6 suite. Tokeniser [a-z0-9]+ lowercased (same as mythic/discovery)."""
import json, glob, re, collections, os
H = "/workspace/halo"; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())
def grams(t, n): return {" ".join(t[i:i+n]) for i in range(len(t)-n+1)}
ev = {}
for l in open(ROOT + "/prompts_190.jsonl"):
    p = json.loads(l); ev[(p["block"], p["id"])] = "\n".join(m["content"] for m in p["messages"])
E8 = {k: grams(tok(t), 8) for k, t in ev.items()}; E13 = {k: grams(tok(t), 13) for k, t in ev.items()}
idx8 = collections.defaultdict(list); idx13 = collections.defaultdict(list)
for k in ev:
    for g in E8[k]: idx8[g].append(k)
    for g in E13[k]: idx13[g].append(k)
hit8 = collections.defaultdict(collections.Counter); hit13 = collections.defaultdict(collections.Counter); ex13 = collections.defaultdict(set)
def strings(o):
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for v in o.values(): yield from strings(v)
    elif isinstance(o, list):
        for v in o: yield from strings(v)
def scan(path, label):
    n = 0
    for l in open(path):
        try: o = json.loads(l)
        except Exception: continue
        n += 1
        for s in strings(o):
            if len(s) < 40: continue
            w = tok(s)
            seen8 = set(); seen13 = set()
            for i in range(len(w) - 7):
                g = " ".join(w[i:i+8])
                if g in idx8 and g not in seen8:
                    seen8.add(g)
                    for k in idx8[g]: hit8[label][k] += 1
            for i in range(len(w) - 12):
                g = " ".join(w[i:i+13])
                if g in idx13 and g not in seen13:
                    seen13.add(g)
                    for k in idx13[g]: hit13[label][k] += 1; ex13[(label, k)].add(g)
    return n
SETS = {
 "data_v4": sorted(glob.glob(H + "/submit_sandbox/v4_staged/hf_dataset_data/phase*/*.jsonl") + glob.glob(H + "/submit_sandbox/v4_staged/hf_dataset_data/smpo_pairs/*.jsonl")),
 "grpo_optB_rep8": [H + "/v5_2_run/grpo_v5_1_train_optB_rep8.p2048.jsonl"],
 "v5_prompt_pool": [H + "/v5_run/prompts_v5.jsonl", H + "/v5_run/prompts_v5.candidates.jsonl"],
 "trackA_trackB_mythic": [H + "/final_pack_v5_2/mythic_eval_v5_2/jobs/mythic_jobs.jsonl"],
 "discovery_sweep_300": [H + "/discovery_sweep_300/prompts_300.jsonl"],
 "eval_v6_b1b6_220": [H + "/eval_v6_b1b6/prompts_220.jsonl"],
}
for lab, files in SETS.items():
    for f in files: assert os.path.exists(f), f
rows = {}
for lab, files in SETS.items():
    rows[lab] = dict(files=len(files), rows=sum(scan(f, lab) for f in files)); print(lab, rows[lab], flush=True)
out = dict(method="word 8/13-gram overlap, tokeniser [a-z0-9]+ lowercased; same as mythic/discovery contam_check", n_prompts=len(ev),
           sets={k: dict(v, paths=[os.path.relpath(p, H) for p in SETS[k]]) for k, v in rows.items()}, blocks={})
tot13 = 0
for b in sorted({k[0] for k in ev}):
    ks = [k for k in ev if k[0] == b]
    for lab in SETS:
        h8 = [k[1] for k in ks if hit8[lab][k]]; h13 = [k[1] for k in ks if hit13[lab][k]]; tot13 += len(h13)
        mx = max([len([g for g in E8[k]]) and 0 for k in ks] or [0])
        out["blocks"].setdefault(b, {})[lab] = dict(n=len(ks), any_8gram=len(h8), any_13gram=len(h13), ids_13gram=h13,
                                                  example_13grams={k[1]: sorted(ex13[(lab, k)])[:3] for k in ks if ex13.get((lab, k))})
        print("%-3s %-21s n=%2d 8g=%2d 13g=%2d %s" % (b, lab, len(ks), len(h8), len(h13), [(k[1], sorted(ex13[(lab, k)])[:2]) for k in ks if ex13.get((lab, k))][:4]))
out["total_13gram_prompt_hits"] = tot13
print("TOTAL 13-gram prompt hits:", tot13)
json.dump(out, open(ROOT + "/contam_check.json", "w"), indent=1)
