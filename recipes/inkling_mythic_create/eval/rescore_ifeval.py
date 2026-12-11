"""rescore_ifeval.py TAG SEED: offline re-score of results/TAG.ifeval.sSEED.jsonl with the official checker (uses stored final answer channel)."""
import json, sys
sys.path.insert(0, ".")
from lm_eval.tasks.ifeval import utils as U
TAG, SEED = sys.argv[1], sys.argv[2]
items = {json.loads(l)["id"]: json.loads(l) for l in open("ifeval541.jsonl")}
p = f"results/{TAG}.ifeval.s{SEED}.jsonl"; res = [json.loads(l) for l in open(p)]
trunc_stored = 0
for r in res:
    it = items[r["id"]]; fin = r["final"]
    if len(fin) >= 3000: trunc_stored += 1
    doc = {"key": it["id"], "prompt": it["prompt"], "instruction_id_list": it["instruction_id_list"], "kwargs": [{k: v for k, v in kw.items() if v is not None} for kw in it["kwargs"]]}
    o = U.process_results(doc, [fin])   # raises on error
    r.update({"strict_p": bool(o["prompt_level_strict_acc"]), "loose_p": bool(o["prompt_level_loose_acc"]), "strict_i": list(o["inst_level_strict_acc"]), "loose_i": list(o["inst_level_loose_acc"])})
with open(p, "w") as f:
    for r in res: f.write(json.dumps(r) + "\n")
n = len(res); ni = sum(len(r["strict_i"]) for r in res)
S = {"n": n, "strict_prompt": round(sum(r["strict_p"] for r in res) / n, 4), "loose_prompt": round(sum(r["loose_p"] for r in res) / n, 4),
     "strict_inst": round(sum(sum(r["strict_i"]) for r in res) / ni, 4), "loose_inst": round(sum(sum(r["loose_i"]) for r in res) / ni, 4),
     "trunc_rate": round(sum(r["finish"] == "length" for r in res) / n, 4), "error_rate": round(sum(r["finish"] == "error" for r in res) / n, 4),
     "no_final_rate": round(sum(r["no_final"] for r in res) / n, 4), "think_gate_rate": round(sum(r["think"] for r in res) / n, 4),
     "mean_ctoks": round(sum(r["ctoks"] for r in res) / n, 1), "rescored_offline": True, "stored_final_cut_at_3000_chars": trunc_stored}
json.dump(S, open(f"results/{TAG}.ifeval.s{SEED}.summary.json", "w"), indent=1); print(json.dumps(S))
