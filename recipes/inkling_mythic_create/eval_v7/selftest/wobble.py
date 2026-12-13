#!/usr/bin/env python3
"""wobble.py -- repeat-consistency check: re-scores a fixed subset of B1/B5 HTML fixtures (10 dashboards + 10 games, valid + broken-artifact)
twice more with the frozen scorer and asserts every pass flag and every individual check outcome is identical to the r1 self-test run."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
PWPY = "/workspace/halo/final_pack/pathfinder_5cat/pwvenv/bin/python"
rows = [json.loads(l) for l in open(os.path.join(HERE, "fixtures_valid.jsonl"))] + [json.loads(l) for l in open(os.path.join(HERE, "fixtures_broken.jsonl"))]
b1 = [r for r in rows if r["id"].startswith("e")]; b5 = [r for r in rows if r["id"].startswith("h")]
pick = sorted({r["id"] for r in b1})[::4][:10] + sorted({r["id"] for r in b5})[::3][:10]
sub = [r for r in rows if r["id"] in pick and r["seed"] in (1, 2)]
p = os.path.join(HERE, "wobble_subset.jsonl"); open(p, "w").write("".join(json.dumps(r) + "\n" for r in sub))
def key(o): return (o["id"], o["seed"])
def sig(o): return (o["pass"], tuple((c["name"], c["ok"]) for c in o["checks"]))
ref = {}
for tag in ("valid_r1", "broken_r1"):
    for l in open(os.path.join(HERE, "results", f"scores_{tag}.jsonl")):
        o = json.loads(l); ref[key(o)] = sig(o)
res = dict(n_rows=len(sub), ids=pick, runs={})
for rep in ("w1", "w2"):
    out = os.path.join(HERE, "results", f"scores_wobble_{rep}.jsonl")
    if os.path.exists(out): os.remove(out)
    subprocess.run([PWPY, os.path.join(ROOT, "src", "score.py"), "--raw", p, "--tag", f"wobble_{rep}", "--rdir", os.path.join(HERE, "results"), "--procs-html", "5"], check=True, capture_output=True)
    got = {key(o): sig(o) for o in map(json.loads, open(out))}
    diff = [list(k) for k in ref if k in got and got[k] != ref[k]]
    res["runs"][rep] = dict(rows=len(got), mismatches_vs_r1=diff)
res["wobble"] = sum(len(v["mismatches_vs_r1"]) for v in res["runs"].values()); res["ok"] = res["wobble"] == 0 and all(v["rows"] == len(sub) for v in res["runs"].values())
json.dump(res, open(os.path.join(HERE, "wobble_result.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "ids"}))
