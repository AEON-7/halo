#!/usr/bin/env python3
"""score_offline_v3.py (v2 families via rewards.py, mix_v3 families via rewards_v3_portable.py) raw_groups.jsonl out_train.jsonl report.json
Adds verifiable rewards (rewards.py) to raw groups and writes Halo offline-GRPO rows
{prompt, completions, rewards, reasoning_effort, id, family}. Loop/truncation => -1; length penalty per family.
Reports per-family mean reward, pass rate, degenerate (all-equal) groups."""
import json, sys, os, collections, statistics, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rewards as RW
import rewards_v3_portable as R3   # mix_v3 families: math_v, phys_v, physsim
INP, OUT, REP = sys.argv[1:4]
def score(g):
    rs, infos = [], []
    for comp, raw in zip(g["completions"], g["raw"]):
        text = comp[0]["content"]
        if raw["looped"]: r, info = -1.0, {"penalty": "loop_or_truncated", "finish": raw["finish"]}
        else: r, info = (R3 if g["family"] in R3.FAM else RW).reward(g, text, raw["finish"], raw["nchars"] // 4)
        rs.append(float(r)); infos.append(info)
    return g, rs, infos
groups = [json.loads(l) for l in open(INP)]
groups = [g for g in groups if "error" not in g]
F = collections.defaultdict(lambda: {"groups": 0, "rews": [], "degenerate": 0, "loops": 0, "n": 0})
with open(OUT, "w") as fo, cf.ThreadPoolExecutor(int(os.environ.get("NPROC", "8"))) as ex:
    for g, rs, infos in ex.map(score, groups):
        f = F[g["family"]]; f["groups"] += 1; f["rews"] += rs; f["n"] += len(rs)
        f["degenerate"] += int(len(set(rs)) == 1); f["loops"] += sum(1 for i in infos if i.get("penalty"))
        fo.write(json.dumps({"id": g["id"], "family": g["family"], "prompt": g["prompt"], "reasoning_effort": g["reasoning_effort"],
                             "completions": g["completions"], "rewards": rs}, ensure_ascii=False) + "\n")
rep = {fam: {"groups": f["groups"], "completions": f["n"], "mean_reward": round(statistics.mean(f["rews"]), 4) if f["rews"] else None,
             "pass_rate(r>=1)": round(sum(r >= 0.999 for r in f["rews"]) / max(f["n"], 1), 4), "loop_or_trunc": f["loops"],
             "degenerate_groups": f["degenerate"]} for fam, f in F.items()}
json.dump(rep, open(REP, "w"), indent=1); print(json.dumps(rep, indent=1))
