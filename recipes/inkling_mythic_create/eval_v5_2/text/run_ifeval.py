"""run_ifeval.py URL TAG SEED -> results/TAG.ifeval.sSEED.jsonl + summary (official lm_eval ifeval checker; answer channel only)."""
import json, sys, os, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from abcommon import chat, split
from lm_eval.tasks.ifeval import utils as U
URL, TAG, SEED = sys.argv[1], sys.argv[2], int(sys.argv[3]); CONC = int(os.environ.get("CONC", "64"))
items = [json.loads(l) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ifeval541.jsonl"))]
def run(it):
    r = chat(URL, [{"role": "user", "content": it["prompt"]}], 1000 + SEED, int(os.environ.get("MAXTOK", "8192")), 0.9)
    th, fin, has = split(r["raw"])
    doc = {"key": it["id"], "prompt": it["prompt"], "instruction_id_list": it["instruction_id_list"], "kwargs": [{k: v for k, v in kw.items() if v is not None} for kw in it["kwargs"]]}
    try:
        res = U.process_results(doc, [fin])
        sp = bool(res["prompt_level_strict_acc"]); lp = bool(res["prompt_level_loose_acc"]); si = list(res["inst_level_strict_acc"]); li = list(res["inst_level_loose_acc"])
    except Exception as e:   # never silently swallow scorer errors
        raise RuntimeError("IFEval scorer failed on %s: %r" % (it["id"], e))
    return {"id": it["id"], "finish": r["finish"], "ctoks": r["ctoks"], "think": bool(th), "no_final": fin == "", "strict_p": sp, "loose_p": lp, "strict_i": si, "loose_i": li, "final": fin}
with cf.ThreadPoolExecutor(CONC) as ex: res = list(ex.map(run, items))
os.makedirs("results", exist_ok=True)
with open(f"results/{TAG}.ifeval.s{SEED}.jsonl", "w") as f:
    for r in res: f.write(json.dumps(r) + "\n")
n = len(res); ni = sum(len(r["strict_i"]) for r in res)
S = {"n": n, "strict_prompt": round(sum(r["strict_p"] for r in res) / n, 4), "loose_prompt": round(sum(r["loose_p"] for r in res) / n, 4),
     "strict_inst": round(sum(sum(r["strict_i"]) for r in res) / ni, 4), "loose_inst": round(sum(sum(r["loose_i"]) for r in res) / ni, 4),
     "trunc_rate": round(sum(r["finish"] == "length" for r in res) / n, 4), "error_rate": round(sum(r["finish"] == "error" for r in res) / n, 4),
     "no_final_rate": round(sum(r["no_final"] for r in res) / n, 4), "think_gate_rate": round(sum(r["think"] for r in res) / n, 4),
     "mean_ctoks": round(sum(r["ctoks"] for r in res) / n, 1)}
json.dump(S, open(f"results/{TAG}.ifeval.s{SEED}.summary.json", "w"), indent=1); print(json.dumps(S))
