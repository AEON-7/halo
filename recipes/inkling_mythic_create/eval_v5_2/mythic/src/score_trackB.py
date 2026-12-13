#!/usr/bin/env python3
"""score_trackB.py --raw RAW.jsonl --tag TAG [--workers 6] : deterministic local scoring of every Track B run (pillars 1-4). Writes
results/<tag>/<pillar>/<id>/s<seed>/{response.json,answer.txt,artifact.*,record.json} and results/<tag>/records.jsonl. A missing / errored
generation is scored as a fail (never dropped)."""
import argparse, json, os, re, sys, traceback, concurrent.futures as cf, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
TOKENS = ("<|end_message|>", "<|message_model|>", "<|content_thinking|>", "<|content_model_end_sampling|>", "<|content_text|>")
def split(c):
    k = c.rfind("<|content_text|>"); think = c[:k] if k >= 0 else c; final = c[k + len("<|content_text|>"):] if k >= 0 else ""
    for t in TOKENS: think = think.replace(t, ""); final = final.replace(t, "")
    return think.strip(), final.strip(), k >= 0
def extract(text, kind):
    F = chr(96) * 3
    langs = ("html", "htm") if kind == "html" else ("python", "py", "python3")
    bl = [m.group(2) for m in re.finditer(F + r"([A-Za-z0-9]*)[ \t]*\r?\n(.*?)" + F, text, re.S) if m.group(1).lower() in langs]
    if not bl and kind == "html":
        bl = [m.group(1) for m in re.finditer(F + r"[A-Za-z]*[ \t]*\r?\n(.*?)" + F, text, re.S) if re.search(r"<html|<!doctype|<canvas", m.group(1), re.I)]
        if not bl:
            m = re.search(r"(<!doctype html.*?</html>|<html.*?</html>)", text, re.S | re.I)
            if m: bl = [m.group(1)]
    return max(bl, key=len) if bl else None
def process(job, rec, d):
    import tasks_p1, tasks_p2
    os.makedirs(d, exist_ok=True); json.dump(rec, open(os.path.join(d, "response.json"), "w"))
    think, final, has_final = split(rec.get("raw", ""))
    open(os.path.join(d, "answer.txt"), "w").write(final)
    kind = "html" if job["bench"] == "p1_html" else "py"
    out = dict(pillar=job["bench"], id=job["id"], seed=job["seed"], finish=rec.get("finish"), ctoks=rec.get("ctoks"), has_final=has_final)
    if rec.get("finish") in (None, "error"): out.update(stage="generation", checks=[dict(name="generation", ok=False, value=str(rec.get("error", "missing"))[:150])])
    elif not has_final or not final: out.update(stage="no_final", checks=[dict(name="final answer channel present", ok=False, value=f"finish={rec.get('finish')}")])
    else:
        code = extract(final, kind)
        if code is None: out.update(stage="no_code", checks=[dict(name="one code block in the answer", ok=False, value="none found")])
        else:
            fn = os.path.join(d, "artifact." + kind); open(fn, "w").write(code)
            try:
                checks = tasks_p1.run_html(os.path.abspath(fn), job["id"], shot_png=os.path.join(d, "shot.png")) if kind == "html" else tasks_p2.verify(code, os.path.join(d, "work"), job["id"])
                out.update(stage="verified", checks=[dict(name="code block present", ok=True)] + checks)
            except Exception as e:
                out.update(stage="verify_error", checks=[dict(name="verifier ran", ok=False, value=f"{type(e).__name__}: {str(e)[:150]}")])
    out["pass"] = out.get("stage") == "verified" and all(c["ok"] for c in out["checks"])
    out["check_frac"] = round(sum(c["ok"] for c in out["checks"]) / len(out["checks"]), 4) if out.get("stage") == "verified" else 0.0
    json.dump(out, open(os.path.join(d, "record.json"), "w"), indent=1)
    return out
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--raw", required=True); ap.add_argument("--tag", required=True); ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--jobs", default=os.path.join(ROOT, "jobs", "trackB_jobs.jsonl")); ap.add_argument("--results", default=os.path.join(ROOT, "results")); ap.add_argument("--pillars", default="p1_html,p2_sim,p3_tool,p4_direct")
    a = ap.parse_args()
    import tasks_p3, tasks_p4
    jobs = [json.loads(l) for l in open(a.jobs)]; jobs = [j for j in jobs if j["bench"] in a.pillars.split(",")]
    R = {}
    for l in open(a.raw):
        r = json.loads(l)
        if r["job_id"] not in R or R[r["job_id"]].get("finish") == "error": R[r["job_id"]] = r
    root = os.path.join(a.results, a.tag); recs = []; miss = 0
    T3 = {t["id"]: t for t in tasks_p3.TASKS}; T4 = {t["id"]: t for t in tasks_p4.TASKS}
    heavy = []
    for j in jobs:
        rec = R.get(j["job_id"])
        if rec is None or rec.get("key") != j["key"]: miss += 1; rec = dict(raw="", finish="error", error="MISSING generation", ctoks=0)
        d = os.path.join(root, j["bench"], j["id"], f"s{j['seed']}")
        if j["bench"] in ("p3_tool", "p4_direct"):
            os.makedirs(d, exist_ok=True); json.dump(rec, open(os.path.join(d, "response.json"), "w"))
            sc = (tasks_p3.score(T3[j["id"]], rec) if j["bench"] == "p3_tool" else tasks_p4.score(T4[j["id"]], rec))
            out = dict(pillar=j["bench"], id=j["id"], seed=j["seed"], **sc); out["pass"] = sc["strict_pass"] if j["bench"] == "p3_tool" else sc["task_pass"]
            json.dump(out, open(os.path.join(d, "record.json"), "w"), indent=1); recs.append(out)
        else: heavy.append((j, rec, d))
    print(f"[{a.tag}] light pillars scored: {len(recs)}; heavy to verify: {len(heavy)}; missing generations: {miss}", flush=True)
    heavy.sort(key=lambda x: x[0]["bench"] != "p1_html")
    with cf.ProcessPoolExecutor(a.workers, mp_context=mp.get_context("spawn")) as pp:
        fut = {pp.submit(process, j, rec, d): j for j, rec, d in heavy}
        for f in cf.as_completed(fut):
            j = fut[f]
            try:
                r = f.result(); recs.append(r); bad = [c["name"][:40] for c in r["checks"] if not c["ok"]]
                print(f"[{a.tag}] {j['id']} s{j['seed']}: {'PASS' if r['pass'] else 'FAIL'} ({r['check_frac']:.2f}) {bad[:2]}", flush=True)
            except Exception:
                print("PROC FAIL", j["job_id"], traceback.format_exc()[-400:], flush=True)
                recs.append(dict(pillar=j["bench"], id=j["id"], seed=j["seed"], stage="proc_fail", checks=[], **{"pass": False}))
    with open(os.path.join(root, "records.jsonl"), "w") as f:
        for r in sorted(recs, key=lambda r: (r["pillar"], r["id"], r["seed"])): f.write(json.dumps(r) + "\n")
    print(json.dumps(dict(tag=a.tag, n=len(recs), expected=len(jobs), missing=miss, passed=sum(bool(r["pass"]) for r in recs))))
if __name__ == "__main__": main()
