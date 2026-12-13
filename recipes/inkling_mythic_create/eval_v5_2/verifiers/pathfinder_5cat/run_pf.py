#!/usr/bin/env python3
"""run_pf.py --tag TAG [--seeds 801,802] [--gold DIR] : verify results/<tag>/<id>/s<seed>/response.json. Local only."""
import argparse, json, os, re, sys, traceback, concurrent.futures as cf, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
TOKENS = ("<|end_message|>", "<|message_model|>", "<|content_thinking|>", "<|content_model_end_sampling|>", "<|content_text|>")
def split(c):
    k = c.rfind("<|content_text|>"); think = c[:k] if k >= 0 else c; final = c[k + len("<|content_text|>"):] if k >= 0 else ""
    for t in TOKENS: think = think.replace(t, ""); final = final.replace(t, "")
    return think.strip(), final.strip(), k >= 0
def extract(text, kind):
    langs = ("html", "HTML") if kind == "html" else ("python", "py", "Python", "python3")
    bl = [m.group(2) for m in re.finditer(r"```([A-Za-z0-9]*)[ \t]*\r?\n(.*?)```", text, re.S) if m.group(1) in langs]
    if not bl and kind == "html":
        bl = [m.group(1) for m in re.finditer(r"```[A-Za-z]*[ \t]*\r?\n(.*?)```", text, re.S) if re.search(r"<html|<!doctype|<canvas", m.group(1), re.I)]
    return max(bl, key=len) if bl else None
def process(item, d, tag, seed, gold):
    import html_verify, py_verify
    os.makedirs(d, exist_ok=True); ext = "html" if item["kind"] == "html" else "py"
    if gold:
        src = open(os.path.join(gold, f"{item['id']}.{ext}")).read(); lang = "html" if ext == "html" else "python"
        json.dump(dict(raw=f"<|content_thinking|>(reference)<|content_text|>```{lang}\n{src}\n```", finish="stop", ctoks=None), open(os.path.join(d, "response.json"), "w"))
    rec = json.load(open(os.path.join(d, "response.json")))
    think, final, has_final = split(rec.get("raw", ""))
    open(os.path.join(d, "answer.txt"), "w").write(final); open(os.path.join(d, "think.txt"), "w").write(think)
    out = dict(id=item["id"], category=item["category"], tag=tag, seed=seed, title=item["title"], finish=rec.get("finish"), ctoks=rec.get("ctoks"), has_final=has_final, answer_chars=len(final))
    if rec.get("finish") == "error": out.update(stage="generation", checks=[dict(name="generation", ok=False, value=rec.get("error", "")[:150])])
    elif not has_final or not final: out.update(stage="no_final", checks=[dict(name="final answer channel present", ok=False, value=f"finish={rec.get('finish')}")])
    else:
        code = extract(final, item["kind"])
        if code is None: out.update(stage="no_code", checks=[dict(name=f"one ```{'html' if ext == 'html' else 'python'} code block in the answer", ok=False, value="none found")])
        else:
            fn = os.path.join(d, f"artifact.{ext}"); open(fn, "w").write(code)
            try:
                if ext == "html": checks, _ = html_verify.run_html(os.path.abspath(fn), item["id"])
                else: checks = py_verify.verify_py(code, os.path.join(d, "work"), item["id"])
                out.update(stage="verified", checks=[dict(name="code block present", ok=True)] + checks)
            except Exception as e:
                out.update(stage="verify_error", checks=[dict(name="verifier ran", ok=False, value=f"{type(e).__name__}: {str(e)[:150]}")])
    out["pass"] = out.get("stage") == "verified" and all(c["ok"] for c in out["checks"])
    out["check_frac"] = round(sum(c["ok"] for c in out["checks"]) / len(out["checks"]), 4) if out.get("stage") == "verified" else 0.0
    json.dump(out, open(os.path.join(d, "record.json"), "w"), indent=1)
    return out
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", required=True); ap.add_argument("--seeds", default="801,802"); ap.add_argument("--gold", default="")
    ap.add_argument("--workers", type=int, default=4); ap.add_argument("--results", default=os.path.join(HERE, "results")); ap.add_argument("--ids", default="")
    a = ap.parse_args(); items = [json.loads(l) for l in open(os.path.join(HERE, "prompts.jsonl"))]
    if a.ids: items = [i for i in items if i["id"] in a.ids.split(",")]
    if a.gold: items = [i for i in items if os.path.exists(os.path.join(a.gold, i["id"] + (".html" if i["kind"] == "html" else ".py")))]
    seeds = [int(s) for s in a.seeds.split(",")]; root = os.path.join(a.results, a.tag); recs = []
    jobs = sorted([(it, s) for it in items for s in seeds], key=lambda j: j[0]["kind"] != "html")
    with cf.ProcessPoolExecutor(a.workers, mp_context=mp.get_context("spawn")) as pp:
        fut = {pp.submit(process, it, os.path.join(root, it["id"], f"s{s}"), a.tag, s, os.path.abspath(a.gold) if a.gold else ""): (it, s) for it, s in jobs}
        for f in cf.as_completed(fut):
            it, s = fut[f]
            try:
                r = f.result(); recs.append(r); bad = [c["name"][:40] for c in r["checks"] if not c["ok"]]
                print(f"[{a.tag}] {it['id']} s{s}: {'PASS' if r['pass'] else 'FAIL'} ({r['check_frac']:.2f}) {bad[:3]}", flush=True)
            except Exception: print("PROC FAIL", it["id"], s, traceback.format_exc()[-600:], flush=True)
    print(json.dumps(dict(tag=a.tag, n=len(recs), passed=sum(r["pass"] for r in recs))))
if __name__ == "__main__": main()
