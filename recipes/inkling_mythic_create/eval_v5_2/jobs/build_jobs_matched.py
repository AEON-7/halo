"""build_jobs_matched.py -> eval_jobs_matched.jsonl : ONE model-agnostic job file for the IF-61 matched Stock vs v5.2 eval.
Request bodies are built exactly like v5_2_eval/src/build_jobs.py (same prompts, temperature 0.6, top_p 0.95, skip_special_tokens false,
reasoning_effort per suite); only the per-suite caps and seed lists follow the staged plan (final_pack_v5_2/SUBMISSION_EVAL_PLAN_V5_2.md s2-s3).
The SAME file is served to both models in the SAME Modal app run, so sampling and caps are identical by construction."""
import json, os, hashlib
from collections import Counter
H = "/workspace/halo"; OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AB = H + "/recipe_final/eval/ab"; FP = H + "/final_pack"
def body(messages, seed, max_tokens, effort):
    return dict(model="Inkling-2-Mini", messages=messages, max_tokens=max_tokens, temperature=0.6, top_p=0.95, seed=seed,
                skip_special_tokens=False, chat_template_kwargs={"reasoning_effort": effort})
def key(b):
    return hashlib.sha256(json.dumps([b["messages"], b["seed"], b["max_tokens"], b["chat_template_kwargs"]["reasoning_effort"]], sort_keys=True).encode()).hexdigest()
CAPS = dict(ifeval=16384, math=8192, tooljson=2048, pathfinder=16384, direct_eda=4096, native=8192, cad32=12288, cad_complex=16384)
SEEDS = dict(ifeval=(1000, 1001, 1002), math=(1000, 1001, 1002), tooljson=(1000, 1001, 1002), pathfinder=(801, 802, 803),
             direct_eda=(401, 402, 403, 404, 405), native=(501, 502, 503, 504, 505), cad32=(601, 602, 603), cad_complex=(901, 902, 903))
jobs = []
def add(bench, iid, seed, b):
    jobs.append(dict(job_id=f"{bench}|{iid}|{seed}", bench=bench, id=iid, seed=seed, key=key(b), body=b))
for s in SEEDS["ifeval"]:
    for it in map(json.loads, open(AB + "/ifeval541.jsonl")):
        add("ifeval", it["id"], s, body([{"role": "user", "content": it["prompt"]}], s, CAPS["ifeval"], 0.9))
for s in SEEDS["math"]:
    for it in map(json.loads, open(AB + "/eval_set_v1.jsonl")):
        add("math", it["id"], s, body([{"role": "user", "content": it["question"] + "\n\nPut the final answer in \\boxed{}."}], s, CAPS["math"], 0.9))
for s in SEEDS["tooljson"]:
    for it in map(json.loads, open(AB + "/tooljson76.jsonl")):
        add("tooljson", it["id"], s, body(it["prompt"], s, CAPS["tooljson"], 0.9 if it["reasoning_effort"] == "high" else 0.0))
for bench, d, eff in (("pathfinder", "pathfinder_5cat", 0.9), ("direct_eda", "direct_eda_test", 0.0), ("native", "native_cad_spice", 0.0), ("cad32", "cad32_3dprint", 0.9)):
    for it in map(json.loads, open(f"{FP}/{d}/prompts.jsonl")):
        for s in SEEDS[bench]: add(bench, it["id"], s, body([{"role": "user", "content": it["prompt"]}], s, CAPS[bench], eff))
for it in map(json.loads, open(H + "/v5_eval/cad_complex_prompts.jsonl")):
    for s in SEEDS["cad_complex"]: add("cad_complex", it["id"], s, body([{"role": "user", "content": it["prompt"]}], s, CAPS["cad_complex"], 0.9))
assert len({j["job_id"] for j in jobs}) == len(jobs)
with open(os.path.join(OUT, "eval_jobs_matched.jsonl"), "w") as f:
    for j in jobs: f.write(json.dumps(j, ensure_ascii=False) + "\n")
print(dict(Counter(j["bench"] for j in jobs)), len(jobs))
json.dump(dict(caps=CAPS, seeds=SEEDS, n_jobs_per_model=len(jobs), per_bench=dict(Counter(j["bench"] for j in jobs))), open(os.path.join(OUT, "eval_plan_matched.json"), "w"), indent=1)
