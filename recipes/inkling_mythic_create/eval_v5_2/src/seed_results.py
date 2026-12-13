"""seed_results.py TAG : unpack results/raw/TAG_raw.jsonl into results/<bench>/TAG/<id>/s<seed>/{response,request}.json for the artifact verifiers."""
import json, os, sys
TAG = sys.argv[1]; H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
jobs = {j["job_id"]: j for j in map(json.loads, open(os.path.join(H, "jobs", "eval_jobs_matched.jsonl")))}
n = {}
for l in open(os.path.join(H, "results", "raw", f"{TAG}_raw.jsonl")):
    r = json.loads(l)
    if r["bench"] not in ("pathfinder", "direct_eda", "native", "cad32", "cad_complex"): continue
    d = os.path.join(H, "results", r["bench"], TAG, r["id"], f"s{r['seed']}"); os.makedirs(d, exist_ok=True)
    json.dump({k: r[k] for k in ("raw", "finish", "ctoks", "seconds", "attempts", "error") if k in r}, open(os.path.join(d, "response.json"), "w"), indent=1)
    json.dump(dict(body=jobs[r["job_id"]]["body"]), open(os.path.join(d, "request.json"), "w"), indent=1)
    n[r["bench"]] = n.get(r["bench"], 0) + 1
print(TAG, n)
