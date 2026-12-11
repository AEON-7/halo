#!/usr/bin/env python3
"""score_eval_v4_local.py IN.json OUT_PREFIX : scores the Modal-generated eval_v4 raw outputs with the exact scorer used by recipe_final/eval/ab/run_v4.py
(eval_command_v4.score, answer-channel only). Writes OUT_PREFIX.jsonl (same fields as run_v4 results) and OUT_PREFIX.summary.json."""
import json, sys, os, importlib.util, concurrent.futures as cf, shutil, threading
EVD = os.environ.get("EVAL_V4_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "eval"))  # staged recipe eval/ harness (same scorer)
sys.path.insert(0, EVD)
from abcommon import split
spec = importlib.util.spec_from_file_location("ec", os.path.join(EVD, "eval_command_v4.py")); ec = importlib.util.module_from_spec(spec); spec.loader.exec_module(ec)
shutil.copy(ec.HERE / "assets" / "rec_1M17.pdbqt", "/tmp/v4_rec_1M17.pdbqt")
gen = {r["id"]: r for r in json.load(open(sys.argv[1]))["results"] if r["kind"] == "eval"}
work = []
for s in ec.SETS: work += [(s, json.loads(l)) for l in open(ec.HERE / (s + ".jsonl")) if l.strip()]
assert len(work) == 437 and all(it["id"] in gen for _, it in work)
sem = threading.Semaphore(int(os.environ.get("SCORE_W", "6"))); pcb = threading.Lock()
def one(x):
    s, it = x; r = gen[it["id"]]; th, fin, has = split(r["raw"]); reply = fin if fin else ""
    with sem:
        try:
            if it["family"] == "PCB_X":
                with pcb: ok, so, se = ec.score(it, reply)
            else: ok, so, se = ec.score(it, reply)
        except Exception as e: ok, so, se = False, "", str(e)[:200]
    return {"id": it["id"], "set": s, "family": it["family"], "pass": bool(ok), "finish": r["finish"], "ctoks": r["ctoks"], "think": bool(th), "no_final": fin == "",
            "no_code": "no python block" in (se or ""), "stderr": (se or "")[:200], "error": r.get("error", ""), "raw": r["raw"]}
with cf.ThreadPoolExecutor(12) as ex: res = list(ex.map(one, work))
with open(sys.argv[2] + ".jsonl", "w") as f:
    for r in res: f.write(json.dumps(r) + "\n")
def agg(rs):
    n = len(rs) or 1
    return {"n": len(rs), "pass": round(sum(r["pass"] for r in rs) / n, 4), "n_pass": sum(r["pass"] for r in rs), "trunc_rate": round(sum(r["finish"] == "length" for r in rs) / n, 4),
            "errors": sum(r["finish"] == "error" for r in rs), "no_final_rate": round(sum(r["no_final"] for r in rs) / n, 4), "no_code_rate": round(sum(r["no_code"] for r in rs) / n, 4),
            "think_gate_rate": round(sum(r["think"] for r in rs) / n, 4), "mean_ctoks": round(sum(r["ctoks"] for r in rs) / n, 1)}
S = {"overall": agg(res), "by_set": {s: agg([r for r in res if r["set"] == s]) for s in ec.SETS}, "by_family": {}}
for fam in sorted({r["family"] for r in res}): S["by_family"][fam] = agg([r for r in res if r["family"] == fam])
json.dump(S, open(sys.argv[2] + ".summary.json", "w"), indent=1); print(json.dumps(S["overall"]))
