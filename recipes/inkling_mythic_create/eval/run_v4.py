"""run_v4.py URL TAG SEED: eval_v4 437 holdouts, scored with eval_command_v4.score (executes model code with venv_eval). temp .6 top_p .95 effort .9 max 8192."""
import json, sys, os, importlib.util, concurrent.futures as cf, shutil
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from abcommon import chat, split
spec = importlib.util.spec_from_file_location("ec", os.path.join(os.path.dirname(os.path.abspath(__file__)), "eval_command_v4.py")); ec = importlib.util.module_from_spec(spec); spec.loader.exec_module(ec)
URL, TAG, SEED = sys.argv[1], sys.argv[2], int(sys.argv[3]); W = int(os.environ.get("CONC", "48")); SCORE_W = int(os.environ.get("SCORE_W", "6"))
shutil.copy(ec.HERE / "assets" / "rec_1M17.pdbqt", "/tmp/v4_rec_1M17.pdbqt")
work = []
for s in ec.SETS:
    p = ec.HERE / ("%s.jsonl" % s)
    work += [(s, json.loads(l)) for l in open(p) if l.strip()]
import threading
sem = threading.Semaphore(SCORE_W); pcb_lock = threading.Lock()   # PCB_X golds/model code write fixed /tmp/*.cir paths -> serialize those to avoid cross-item races
def one(x):
    s, it = x
    r = chat(URL, [{"role": "user", "content": it["prompt"]}], 1000 + SEED, 8192, 0.9)
    th, fin, has = split(r["raw"])
    reply = r["raw"] if False else (fin if fin else "")   # score the answer channel only (code block must be in the final answer)
    with sem:
        try:
            if it["family"] == "PCB_X":
                with pcb_lock: ok, so, se = ec.score(it, reply)
            else: ok, so, se = ec.score(it, reply)
        except Exception as e: ok, so, se = False, "", str(e)[:200]
    return {"id": it["id"], "set": s, "family": it["family"], "pass": bool(ok), "finish": r["finish"], "ctoks": r["ctoks"], "think": bool(th),
            "no_final": fin == "", "no_code": "no python block" in (se or ""), "stderr": (se or "")[:200], "error": r.get("error", ""), "raw": r["raw"]}
with cf.ThreadPoolExecutor(W) as ex: res = list(ex.map(one, work))
os.makedirs("results", exist_ok=True)
with open(f"results/{TAG}.v4.s{SEED}.jsonl", "w") as f:
    for r in res: f.write(json.dumps(r) + "\n")
def agg(rs):
    n = len(rs) or 1
    return {"n": len(rs), "pass": round(sum(r["pass"] for r in rs) / n, 4), "trunc_rate": round(sum(r["finish"] == "length" for r in rs) / n, 4),
            "no_final_rate": round(sum(r["no_final"] for r in rs) / n, 4), "think_gate_rate": round(sum(r["think"] for r in rs) / n, 4), "mean_ctoks": round(sum(r["ctoks"] for r in rs) / n, 1)}
S = {"overall": agg(res), "by_set": {s: agg([r for r in res if r["set"] == s]) for s in ec.SETS}}
json.dump(S, open(f"results/{TAG}.v4.s{SEED}.summary.json", "w"), indent=1); print(json.dumps(S["overall"]))
