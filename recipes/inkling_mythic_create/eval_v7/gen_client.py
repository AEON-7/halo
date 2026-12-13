#!/usr/bin/env python3
"""gen_client.py URL TAG OUT [CONC]: send every request body in jobs/eval_v7_jobs.jsonl (570 per model) verbatim to an OpenAI-compatible endpoint and save
OUT/raw/TAG_raw.jsonl (raw text incl. special tokens, finish_reason, token counts). Bodies carry temperature 0.6, top_p 0.95, the seed, reasoning_effort and
max_tokens, so both models get identical requests. Resumable. Stdlib only."""
import json, os, sys, time, threading, urllib.request, concurrent.futures as cf
H = os.path.dirname(os.path.abspath(__file__))
URL, TAG, OUT = sys.argv[1].rstrip("/"), sys.argv[2], sys.argv[3]; CONC = int(sys.argv[4]) if len(sys.argv) > 4 else 128
jobs = [json.loads(l) for l in open(os.path.join(H, "jobs", "eval_v7_jobs.jsonl"))]
os.makedirs(os.path.join(OUT, "raw"), exist_ok=True); outp = os.path.join(OUT, "raw", TAG + "_raw.jsonl")
have = set()
if os.path.exists(outp):
    for l in open(outp):
        try: r = json.loads(l)
        except Exception: continue
        if r.get("finish") != "error": have.add(r["job_id"])
todo = sorted([j for j in jobs if j["job_id"] not in have], key=lambda j: -j["body"]["max_tokens"])
print("[%s] %d saved, %d to run, conc %d" % (TAG, len(have), len(todo), CONC), flush=True)
lock = threading.Lock(); fo = open(outp, "a"); done = [0]; t0 = time.time()
def call(j, tries=3):
    err = ""; t = time.time()
    for a in range(tries):
        try:
            req = urllib.request.Request(URL + "/v1/chat/completions", data=json.dumps(j["body"]).encode(), headers={"Content-Type": "application/json"})
            r = json.loads(urllib.request.urlopen(req, timeout=3000).read()); ch = r["choices"][0]
            return dict(raw=ch["message"].get("content") or "", finish=ch.get("finish_reason"), ctoks=r["usage"]["completion_tokens"], ptoks=r["usage"]["prompt_tokens"], seconds=round(time.time() - t, 1), attempts=a + 1)
        except Exception as e:
            err = "%s: %s" % (type(e).__name__, e); time.sleep(5)
    return dict(raw="", finish="error", ctoks=0, ptoks=0, seconds=round(time.time() - t, 1), error=err[:300])
def one(j):
    r = call(j); r.update(job_id=j["job_id"], bench=j["bench"], id=j["id"], seed=j["seed"], key=j["key"], model=TAG)
    with lock:
        fo.write(json.dumps(r, ensure_ascii=False) + "\n"); fo.flush(); done[0] += 1
        if done[0] % 100 == 0: print("[%s] %d/%d %.0fs" % (TAG, done[0], len(todo), time.time() - t0), flush=True)
with cf.ThreadPoolExecutor(CONC) as ex: list(ex.map(one, todo))
fo.close(); print("[%s] DONE %d in %.0fs -> %s" % (TAG, done[0], time.time() - t0, outp), flush=True)
