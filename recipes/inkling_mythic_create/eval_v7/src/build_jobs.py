"""build_jobs.py -> prompts_190.jsonl + jobs/eval_v7_jobs.jsonl (ONE model-agnostic job file served to Stock and v5.2 in the same Modal app).
Request bodies identical in form to the discovery sweep / mythic eval (temperature 0.6, top_p 0.95, skip_special_tokens false, reasoning_effort per block); seeds 2001-2003."""
import json, os, sys, hashlib
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
import b1_dash, b2_svg, b3_data, b4_tool, b5_games
CAP = dict(B1=16384, B2=2048, B3=2048, B4=2048, B5=16384)
EFF = dict(B1=0.9, B2=0.0, B3=0.0, B4=0.0, B5=0.9)
SEEDS = [2001, 2002, 2003]
ALL = b1_dash.T + b2_svg.SV + b3_data.T + b4_tool.T + b5_games.T
SIZES = dict(B1=40, B2=40, B3=40, B4=40, B5=30)
assert len(ALL) == 190 and len({t["id"] for t in ALL}) == 190
c = Counter(t["block"] for t in ALL); assert dict(c) == SIZES, c
def body(messages, seed, max_tokens, effort):
    return dict(model="Inkling-2-Mini", messages=messages, max_tokens=max_tokens, temperature=0.6, top_p=0.95, seed=seed, skip_special_tokens=False, chat_template_kwargs={"reasoning_effort": effort})
def key(b): return hashlib.sha256(json.dumps([b["messages"], b["seed"], b["max_tokens"], b["chat_template_kwargs"]["reasoning_effort"]], sort_keys=True).encode()).hexdigest()
jobs = []; prompts = []
for t in ALL:
    msgs = t.get("messages") or [{"role": "user", "content": t["prompt"]}]
    blk = t["block"]
    prompts.append(dict(id=t["id"], block=blk, domain=t["domain"], kind=t["kind"], effort=EFF[blk], max_tokens=CAP[blk], messages=msgs))
    for s in SEEDS:
        b = body(msgs, s, CAP[blk], EFF[blk])
        jobs.append(dict(job_id=f"{blk}|{t['id']}|{s}", bench=blk, id=t["id"], seed=s, key=key(b), body=b))
texts = ["\n".join(m["content"] for m in p["messages"]) for p in prompts]
assert len(set(texts)) == 190, "duplicate prompt text"
os.makedirs(os.path.join(ROOT, "jobs"), exist_ok=True)
with open(os.path.join(ROOT, "jobs", "eval_v7_jobs.jsonl"), "w") as f:
    for j in jobs: f.write(json.dumps(j, ensure_ascii=False) + "\n")
with open(os.path.join(ROOT, "prompts_190.jsonl"), "w") as f:
    for p in prompts: f.write(json.dumps(p, ensure_ascii=False) + "\n")
print(dict(c), "jobs/model", len(jobs))
