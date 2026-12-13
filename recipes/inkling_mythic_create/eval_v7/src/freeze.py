#!/usr/bin/env python3
"""freeze.py [--verify] -- write (or verify) FROZEN_MANIFEST.json: SHA256 of prompts_190.jsonl, the job file, every scorer/task/vendor script,
the self-test harness and the Modal script. Written BEFORE any Modal call; verified again before scoring. Thresholds/verifiers are never edited after outputs."""
import hashlib, json, os, sys, glob, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
FILES = ["prompts_190.jsonl", "jobs/eval_v7_jobs.jsonl", "modal_eval_v7.py", "contam_check.json"] + sorted(
    os.path.relpath(p, ROOT) for p in glob.glob(ROOT + "/src/*.py") + glob.glob(ROOT + "/src/vendor/*.py") + glob.glob(ROOT + "/selftest/*.py") + glob.glob(ROOT + "/selftest/*.sh"))
if "--verify" in sys.argv:
    m = json.load(open(os.path.join(ROOT, "FROZEN_MANIFEST.json")))
    bad = {f: (h[:12], sha(os.path.join(ROOT, f))[:12] if os.path.exists(os.path.join(ROOT, f)) else "MISSING") for f, h in m["sha256"].items() if not os.path.exists(os.path.join(ROOT, f)) or sha(os.path.join(ROOT, f)) != h}
    print("MANIFEST OK" if not bad else "MANIFEST MISMATCH", len(m["sha256"]), "files", bad); sys.exit(1 if bad else 0)
st = [json.load(open(os.path.join(ROOT, "selftest", f"selftest_result{s}.json"))) for s in ("_r1",)]
assert all(x["ok"] for x in st), "self-test not green"
c = json.load(open(os.path.join(ROOT, "contam_check.json"))); assert c["total_13gram_prompt_hits"] == 0
man = dict(frozen_at=time.strftime("%Y-%m-%d %H:%M:%S %Z"), n_prompts=190, seeds=[2001, 2002, 2003], jobs_per_model=570, blocks=dict(B1=40, B2=40, B3=40, B4=40, B5=30),
           models=dict(stock=dict(hf="thinkingmachines/Inkling-2-Mini", shard_sha256="65e60f51aa1284d4fb022584908c315270334d991828bb774af60584523539d1"),
                       v5_2=dict(hf="AEON-7/Inkling-Mythic-Create", hf_revisions=["db35e6f0654fa6c6800130f4efbe76fef67d067b", "6af0d616a88f988702e9b9e0393084e88bcb8ab7"],
                                 note="both revisions carry identical LFS shard oids; 6af0d616 is a model-card-only commit", shard1_sha256="bf3af0290e9d9f7dd341d579bee5cf437c00acb0bf21b831343843cf9aacbbe9")),
           serving=dict(image="vllm/vllm-openai:v0.35.0-x86_64", gpu="H200", max_model_len=20480, max_num_seqs=256, prefix_caching=True, temperature=0.6, top_p=0.95),
           selftest=[dict(run=s, valid_pass_rate=x["valid_pass_rate"], broken_pass_rate=x["broken_pass_rate"], n_valid=x["n_valid"], n_broken=x["n_broken"]) for s, x in zip(("r1",), st)],
           contamination_13gram_hits=0, repeat_wobble=json.load(open(os.path.join(ROOT, "selftest", "wobble_result.json"))), sha256={f: sha(os.path.join(ROOT, f)) for f in FILES})
json.dump(man, open(os.path.join(ROOT, "FROZEN_MANIFEST.json"), "w"), indent=1)
print("FROZEN", len(FILES), "files; prompts", man["sha256"]["prompts_190.jsonl"][:16], "jobs", man["sha256"]["jobs/eval_v7_jobs.jsonl"][:16])
