"""run_tooljson.py URL TAG SEED: 76 held-out tool-call JSON prompts (disjoint from train prompts). Strict json.loads of the answer
channel (fences count as a failure); also reports fence rate and fence-parseable rate, split by prompts with/without a 'no fences' line."""
import json, sys, os, re, concurrent.futures as cf
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from abcommon import chat, split
URL, TAG, SEED = sys.argv[1], sys.argv[2], int(sys.argv[3])
items = [json.loads(l) for l in open(os.path.join(H, "tooljson76.jsonl"))]
FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.S)
def ok(s):
    try: json.loads(s); return True
    except Exception: return False
def run(it):
    r = chat(URL, it["prompt"], 1000 + SEED, int(os.environ.get("MAXTOK", "4096")), 0.9 if it["reasoning_effort"] == "high" else 0.0)
    th, fin, has = split(r["raw"])
    fenced = "```" in fin
    inner = FENCE.findall(fin)
    return {"id": it["id"], "fence_instr": it["fence_instr"], "finish": r["finish"], "ctoks": r["ctoks"], "think": bool(th), "no_final": fin == "",
            "strict_ok": ok(fin.strip()), "fenced": fenced, "fence_inner_ok": bool(inner) and ok(inner[-1].strip()), "final": fin[:1500]}
with cf.ThreadPoolExecutor(32) as ex: res = list(ex.map(run, items))
os.makedirs("results", exist_ok=True)
with open(f"results/{TAG}.tooljson.s{SEED}.jsonl", "w") as f:
    for r in res: f.write(json.dumps(r) + "\n")
def agg(rs):
    n = len(rs) or 1
    return {"n": len(rs), "strict_json_pass": round(sum(r["strict_ok"] for r in rs) / n, 4), "fence_rate": round(sum(r["fenced"] for r in rs) / n, 4),
            "parse_ok_after_unfence": round(sum(r["strict_ok"] or r["fence_inner_ok"] for r in rs) / n, 4),
            "trunc_rate": round(sum(r["finish"] == "length" for r in rs) / n, 4), "no_final_rate": round(sum(r["no_final"] for r in rs) / n, 4),
            "think_gate_rate": round(sum(r["think"] for r in rs) / n, 4), "mean_ctoks": round(sum(r["ctoks"] for r in rs) / n, 1)}
S = {"all": agg(res), "with_no_fence_instruction": agg([r for r in res if r["fence_instr"]]), "plain_no_instruction": agg([r for r in res if not r["fence_instr"]])}
json.dump(S, open(f"results/{TAG}.tooljson.s{SEED}.summary.json", "w"), indent=1); print(json.dumps(S))
