#!/usr/bin/env python3
"""run_native.py --tag TAG --seeds 501,...  [--gold gold/]  : verify+render every results/<tag>/<id>/s<seed>/response.json (or gold/<id>.md). Local only; no model calls."""
import argparse, json, os, sys, shutil, time, traceback
import concurrent.futures as cf, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
TOKENS = ("<|end_message|>", "<|message_model|>", "<|content_thinking|>", "<|content_model_end_sampling|>", "<|content_text|>")
def split(c):
    k = c.rfind("<|content_text|>"); think = c[:k] if k >= 0 else c; final = c[k + len("<|content_text|>"):] if k >= 0 else ""
    for t in TOKENS: think = think.replace(t, ""); final = final.replace(t, "")
    return think.strip(), final.strip(), k >= 0
def process(item, d, tag, seed, gold):
    import native_lib as L
    if gold:
        raw = open(os.path.join(gold, item["id"] + ".md")).read(); rec = dict(raw="<|content_thinking|>(gold)<|content_text|>" + raw, finish="stop", ctoks=None)
        os.makedirs(d, exist_ok=True); json.dump(rec, open(os.path.join(d, "response.json"), "w"), indent=1)
    rec = json.load(open(os.path.join(d, "response.json")))
    think, final, has_final = split(rec.get("raw", ""))
    open(os.path.join(d, "answer.txt"), "w").write(final); open(os.path.join(d, "think.txt"), "w").write(think)
    work = os.path.join(d, "work")
    if os.path.isdir(work): shutil.rmtree(work)
    os.makedirs(work)
    out = dict(id=item["id"], tag=tag, seed=seed, category=item["category"], method=item["method"], title=item["title"], finish=rec.get("finish"), ctoks=rec.get("ctoks"),
               has_final=has_final, had_thinking="<|content_thinking|>" in rec.get("raw", "") and not gold, answer_chars=len(final))
    if rec.get("finish") == "error": out.update(stage="generation", pass_=False, pass_core=False, checks=[dict(name="generation", ok=False, value=rec.get("error", "")[:150])])
    elif not has_final or not final: out.update(stage="no_final", pass_=False, pass_core=False, checks=[dict(name="final answer channel present", ok=False, value=f"finish={rec.get('finish')}")])
    else:
        v = (L.verify_cad if item["kind"] == "cad" else L.verify_spice)(item, final, work)
        out["stage"] = "executed"; out.update({k: v[k] for k in ("pass_", "pass_core", "checks")}); out["exec"] = v.get("exec")
        out["metrics"] = {k: x for k, x in v.get("metrics", {}).items() if k not in ("probes", "own_stdout_tail")}
        try:
            if item["kind"] == "cad" and v.get("stl"): L.render_cad(v["stl"], os.path.join(work, "render.png")); out["media"] = [os.path.relpath(os.path.join(work, "render.png"), HERE)]
            elif item["kind"] == "spice" and v.get("netlist") and out["checks"] and any(c["name"].startswith("netlist runs") for c in out["checks"]):
                L.render_spice(item, v["metrics"], v["netlist"], work, os.path.join(work, "plot.png")); out["media"] = [os.path.relpath(os.path.join(work, "plot.png"), HERE)]
        except Exception as e: out["render_error"] = f"{type(e).__name__}: {str(e)[:200]}"
    out["pass"] = bool(out["pass_"]); out["check_frac"] = round(sum(c["ok"] for c in out["checks"]) / max(1, len(out["checks"])), 4)
    json.dump(out, open(os.path.join(d, "record.json"), "w"), indent=1)
    return out
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--seeds", default="501,502,503,504,505"); ap.add_argument("--gold", default=""); ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--results", default=os.path.join(HERE, "results")); ap.add_argument("--reprocess", action="store_true"); ap.add_argument("--ids", default="")
    a = ap.parse_args()
    items = [json.loads(l) for l in open(os.path.join(HERE, "prompts.jsonl"))]
    if a.ids: items = [i for i in items if i["id"] in a.ids.split(",")]
    seeds = [int(s) for s in a.seeds.split(",")]; root = os.path.join(a.results, a.tag)
    jobs = [(it, s, os.path.join(root, it["id"], f"s{s}")) for it in items for s in seeds]
    recs = []
    with cf.ProcessPoolExecutor(a.workers, mp_context=mp.get_context("spawn")) as pp:
        fut = {}
        for it, s, d in jobs:
            if not a.reprocess and os.path.exists(os.path.join(d, "record.json")): recs.append(json.load(open(os.path.join(d, "record.json")))); continue
            fut[pp.submit(process, it, d, a.tag, s, a.gold)] = (it, s)
        for f in cf.as_completed(fut):
            it, s = fut[f]
            try: r = f.result(); recs.append(r); print(f"[{a.tag}] {it['id']} s{s}: {'PASS' if r['pass'] else 'FAIL'} core={'Y' if r.get('pass_core') else 'n'} ({r['check_frac']:.2f}) media={len(r.get('media', []))}", flush=True)
            except Exception: print("PROC FAIL", it["id"], s, traceback.format_exc()[-600:], flush=True)
    print(json.dumps(dict(tag=a.tag, n=len(recs), passed=sum(r["pass"] for r in recs), core=sum(bool(r.get("pass_core")) for r in recs))))
if __name__ == "__main__": main()
