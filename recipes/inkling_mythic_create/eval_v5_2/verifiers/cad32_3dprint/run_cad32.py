#!/usr/bin/env python3
"""run_cad32.py --tag TAG --seeds 601,602 [--gold DIR] : verify + render results/<tag>/<id>/s<seed>/response.json. Local only."""
import argparse, json, os, sys, shutil, traceback
import concurrent.futures as cf, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
TOKENS = ("<|end_message|>", "<|message_model|>", "<|content_thinking|>", "<|content_model_end_sampling|>", "<|content_text|>")
def split(c):
    k = c.rfind("<|content_text|>"); think = c[:k] if k >= 0 else c; final = c[k + len("<|content_text|>"):] if k >= 0 else ""
    for t in TOKENS: think = think.replace(t, ""); final = final.replace(t, "")
    return think.strip(), final.strip(), k >= 0
def process(item, d, tag, seed, gold):
    import cad_lib as L
    os.makedirs(d, exist_ok=True)
    if gold:
        json.dump(dict(raw="<|content_thinking|>(gold)<|content_text|>" + open(os.path.join(gold, item["id"] + ".md")).read(), finish="stop", ctoks=None), open(os.path.join(d, "response.json"), "w"))
    rec = json.load(open(os.path.join(d, "response.json")))
    think, final, has_final = split(rec.get("raw", ""))
    open(os.path.join(d, "answer.txt"), "w").write(final); open(os.path.join(d, "think.txt"), "w").write(think)
    work = os.path.join(d, "work")
    if os.path.isdir(work): shutil.rmtree(work)
    os.makedirs(work)
    out = dict(id=item["id"], tag=tag, seed=seed, category=item["category"], title=item["title"], finish=rec.get("finish"), ctoks=rec.get("ctoks"), has_final=has_final, answer_chars=len(final), media=[])
    if rec.get("finish") == "error": out.update(stage="generation", pass_=False, checks=[dict(name="generation", ok=False, value=rec.get("error", "")[:150])])
    elif not has_final or not final: out.update(stage="no_final", pass_=False, checks=[dict(name="final answer channel present", ok=False, value=f"finish={rec.get('finish')}")])
    else:
        v = L.verify(item, final, work); out.update(stage="executed", pass_=v["pass_"], checks=v["checks"], metrics=v["metrics"], exec=v["exec"])
        if v["stl"]:
            out["stl"] = os.path.relpath(v["stl"], HERE)
            try: L.render(v["stl"], os.path.join(work, "render.png")); out["media"] = [os.path.relpath(os.path.join(work, "render.png"), HERE)]
            except Exception as e: out["render_error"] = f"{type(e).__name__}: {str(e)[:200]}"
    out["pass"] = bool(out["pass_"]); out["check_frac"] = round(sum(c["ok"] for c in out["checks"]) / max(1, len(out["checks"])), 4)
    json.dump(out, open(os.path.join(d, "record.json"), "w"), indent=1)
    return out
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--seeds", default="601,602"); ap.add_argument("--gold", default=""); ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--results", default=os.path.join(HERE, "results")); ap.add_argument("--ids", default="")
    a = ap.parse_args()
    items = [json.loads(l) for l in open(os.path.join(HERE, "prompts.jsonl"))]
    if a.ids: items = [i for i in items if i["id"] in a.ids.split(",")]
    if a.gold: items = [i for i in items if os.path.exists(os.path.join(a.gold, i["id"] + ".md"))]
    seeds = [int(s) for s in a.seeds.split(",")]; root = os.path.join(a.results, a.tag)
    recs = []
    with cf.ProcessPoolExecutor(a.workers, mp_context=mp.get_context("spawn")) as pp:
        fut = {pp.submit(process, it, os.path.join(root, it["id"], f"s{s}"), a.tag, s, a.gold): (it, s) for it in items for s in seeds}
        for f in cf.as_completed(fut):
            it, s = fut[f]
            try:
                r = f.result(); recs.append(r); bad = [c["name"][:28] for c in r["checks"] if not c["ok"]]
                print(f"[{a.tag}] {it['id']} s{s}: {'PASS' if r['pass'] else 'FAIL'} ({r['check_frac']:.2f}) {bad[:3]}", flush=True)
            except Exception: print("PROC FAIL", it["id"], s, traceback.format_exc()[-600:], flush=True)
    print(json.dumps(dict(tag=a.tag, n=len(recs), passed=sum(r["pass"] for r in recs))))
if __name__ == "__main__": main()
