#!/usr/bin/env python3
"""run_side_by_side.py --url URL --tag {stock,ours} [--seeds 42,43,44] [--ids a,b] [--gold DIR] [--reprocess]
Runs the HALO v4 showcase battery (prompts.jsonl) against one OpenAI-compatible endpoint, saves raw responses, executes the
model's code in a sandbox (no network, rlimits, timeout), verifies it with lib/verify.py and renders it with lib/render.py.
Everything is written under results/<tag>/<id>/s<seed>/.  Fully deterministic given the endpoint: fixed seeds + logged decode params."""
import argparse, json, os, re, sys, time, shutil, subprocess, resource, signal, urllib.request, hashlib, traceback
import concurrent.futures as cf, multiprocessing as mp
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "lib"))
PY = os.environ.get("SHOWCASE_PY") or (os.path.join(HERE, "venv_showcase", "bin", "python") if os.path.exists(os.path.join(HERE, "venv_showcase", "bin", "python")) else sys.executable)  # venv_showcase preferred; else this interpreter
TOKENS = ("<|end_message|>", "<|message_model|>", "<|content_thinking|>", "<|content_model_end_sampling|>", "<|content_text|>")

def split(c):
    k = c.rfind("<|content_text|>"); think = c[:k] if k >= 0 else c; final = c[k + len("<|content_text|>"):] if k >= 0 else ""
    for t in TOKENS: think = think.replace(t, ""); final = final.replace(t, "")
    return think.strip(), final.strip(), k >= 0
def code_block(text):
    b = re.findall(r"```(?:python|py|Python)?[ \t]*\n(.*?)```", text, re.S)
    return max(b, key=len) if b else None
def post_stream(url, body, timeout):
    b = dict(body, stream=True, stream_options={"include_usage": True})
    r = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(b).encode(), headers={"Content-Type": "application/json"})
    parts, fin, ct = [], None, None
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        for line in resp:
            line = line.decode("utf-8", "replace").strip()
            if not line.startswith("data:"): continue
            pl = line[5:].strip()
            if pl == "[DONE]": break
            j = json.loads(pl)
            if j.get("usage"): ct = j["usage"].get("completion_tokens", ct)
            for ch in j.get("choices", []):
                d = (ch.get("delta") or {}).get("content")
                if d: parts.append(d)
                if ch.get("finish_reason"): fin = ch["finish_reason"]
    if fin is None: raise IOError("stream ended without finish_reason")
    return "".join(parts), fin, ct

def generate(a, item, seed, d):
    rp = os.path.join(d, "response.json")
    if os.path.exists(rp): return json.load(open(rp))
    os.makedirs(d, exist_ok=True)
    if a.gold:
        g = os.path.join(a.gold, item["id"] + ".md"); raw = open(g).read()
        if "<|content_text|>" not in raw: raw = "<|content_thinking|>(gold reference)<|content_text|>" + raw
        rec = dict(raw=raw, finish="stop", ctoks=None, seconds=0.0, source=os.path.relpath(g, HERE))
    else:
        body = dict(model=a.model, messages=[{"role": "user", "content": item["prompt"]}], max_tokens=a.max_tokens, temperature=a.temperature, top_p=a.top_p,
                    seed=seed, skip_special_tokens=False, chat_template_kwargs={"reasoning_effort": a.effort})
        json.dump(dict(url=a.url, body=body), open(os.path.join(d, "request.json"), "w"), indent=1)
        t0 = time.time(); err = ""
        for attempt in range(a.retries):
            try:
                raw, fin, ct = post_stream(a.url, body, a.timeout); rec = dict(raw=raw, finish=fin, ctoks=ct, seconds=round(time.time() - t0, 1), attempts=attempt + 1); break
            except Exception as e: err = f"{type(e).__name__}: {e}"; time.sleep(10)
        else: rec = dict(raw="", finish="error", ctoks=0, seconds=round(time.time() - t0, 1), error=err[:300])
    json.dump(rec, open(rp, "w"), indent=1)
    return rec

def _limits(mem_gb, cpu_s):
    def f():
        os.setsid(); resource.setrlimit(resource.RLIMIT_AS, (mem_gb << 30, mem_gb << 30)); resource.setrlimit(resource.RLIMIT_CPU, (cpu_s, cpu_s + 5))
        resource.setrlimit(resource.RLIMIT_FSIZE, (2 << 30, 2 << 30))
    return f
def execute(code, work, limit):
    open(os.path.join(work, "solution.py"), "w").write(code)
    env = {"PATH": os.path.dirname(PY) + ":/usr/bin:/bin", "HOME": work, "MPLBACKEND": "Agg", "OMP_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2", "MKL_NUM_THREADS": "2", "PYTHONHASHSEED": "0", "LANG": "C.UTF-8"}
    cmd = ["unshare", "-rn", PY, "solution.py"] if shutil.which("unshare") else [PY, "solution.py"]
    t0 = time.time()
    p = subprocess.Popen(cmd, cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, preexec_fn=_limits(6, limit * 2))
    try: so, se = p.communicate(timeout=limit); to = False
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL); so, se = p.communicate(); to = True
    open(os.path.join(work, "exec.log"), "w").write(f"$ {' '.join(cmd)}\nrc={p.returncode} timeout={to} secs={time.time() - t0:.1f}\n--stdout--\n{so[-20000:]}\n--stderr--\n{se[-20000:]}")
    return dict(rc=p.returncode, timeout=to, secs=round(time.time() - t0, 1), stderr_tail=(se or "")[-1500:])

def process(item, d, tag, seed, gold):
    """child process: exec + verify + render. Returns the per-item record."""
    import verify, render
    rec = json.load(open(os.path.join(d, "response.json")))
    think, final, has_final = split(rec.get("raw", ""))
    open(os.path.join(d, "answer.txt"), "w").write(final); open(os.path.join(d, "think.txt"), "w").write(think)
    work = os.path.join(d, "work")
    if os.path.isdir(work): shutil.move(work, work + f".old{int(time.time())}")
    os.makedirs(work)
    out = dict(id=item["id"], tag=tag, seed=seed, category=item["category"], method=item["method"], title=item["title"], finish=rec.get("finish"), ctoks=rec.get("ctoks"),
               gen_seconds=rec.get("seconds"), gen_error=rec.get("error", ""), has_final=has_final, answer_chars=len(final), gold=bool(gold))
    if rec.get("finish") == "error": out.update(stage="generation", verdict=verify.fail("generation error: " + rec.get("error", "")[:200]))
    elif not has_final or not final: out.update(stage="no_final", verdict=verify.fail("no final answer channel (finish=%s)" % rec.get("finish")))
    elif item["kind"] == "code":
        code = code_block(final)
        if code is None: out.update(stage="no_code", verdict=verify.fail("no ```python block in final answer"))
        else:
            ex = execute(code, work, item["time_limit_s"]); out["exec"] = ex
            out["stage"] = "executed"; out["verdict"] = verify.verify(item, work, final)
            if ex["timeout"] or ex["rc"] != 0:
                out["verdict"]["checks"].insert(0, dict(name="script runs to completion", ok=False, value=f"rc={ex['rc']} timeout={ex['timeout']}", target="rc=0 within limit"))
                out["verdict"]["pass"] = False
            else: out["verdict"]["checks"].insert(0, dict(name="script runs to completion", ok=True, value=f"{ex['secs']} s"))
            ch = out["verdict"]["checks"]; out["verdict"]["check_frac"] = round(sum(c["ok"] for c in ch) / max(1, len(ch)), 4)
    else:
        out["stage"] = "answered"; out["verdict"] = verify.verify(item, work, final)
    media = []
    try:
        ex = out.get("exec") or {}; art_fail = any((c["name"] == "artifact" or c["name"].endswith(" exists")) and not c["ok"] for c in out["verdict"].get("checks", []))
        if out["verdict"].get("checks") and (item["kind"] == "json" or (out.get("stage") == "executed" and ex.get("rc") == 0 and not ex.get("timeout") and not art_fail)):
            media = render.render(item, work, out["verdict"], final)
    except Exception as e: out["render_error"] = f"{type(e).__name__}: {str(e)[:200]}"
    out["media"] = [os.path.relpath(os.path.join(work, m), HERE) for m in media if os.path.exists(os.path.join(work, m))]
    out["pass"] = bool(out["verdict"]["pass"]); out["check_frac"] = out["verdict"].get("check_frac", 0.0)
    json.dump(out, open(os.path.join(d, "record.json"), "w"), indent=1)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default=""); ap.add_argument("--tag", required=True); ap.add_argument("--model", default="Inkling-2-Mini")
    ap.add_argument("--seeds", default="42,43,44"); ap.add_argument("--ids", default=""); ap.add_argument("--gold", default="")
    ap.add_argument("--temperature", type=float, default=0.6); ap.add_argument("--top-p", dest="top_p", type=float, default=0.95)
    ap.add_argument("--max-tokens", dest="max_tokens", type=int, default=12288); ap.add_argument("--effort", type=float, default=0.9)
    ap.add_argument("--conc", type=int, default=6); ap.add_argument("--workers", type=int, default=3); ap.add_argument("--timeout", type=int, default=1800); ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--reprocess", action="store_true"); ap.add_argument("--results", default=os.path.join(HERE, "results"))
    a = ap.parse_args()
    items = [json.loads(l) for l in open(os.path.join(HERE, "prompts.jsonl"))]
    if a.ids: items = [i for i in items if i["id"] in a.ids.split(",")]
    if a.gold: items = [i for i in items if os.path.exists(os.path.join(a.gold, i["id"] + ".md"))]
    seeds = [int(s) for s in a.seeds.split(",")]
    root = os.path.join(a.results, a.tag); os.makedirs(root, exist_ok=True)
    meta = dict(tag=a.tag, url=a.url, model=a.model, seeds=seeds, decode=dict(temperature=a.temperature, top_p=a.top_p, max_tokens=a.max_tokens, reasoning_effort=a.effort, skip_special_tokens=False),
                gold=a.gold, started=time.strftime("%F %T %Z"), prompts_sha256=hashlib.sha256(open(os.path.join(HERE, "prompts.jsonl"), "rb").read()).hexdigest(), n_items=len(items))
    if a.url and not a.gold:
        try: meta["served_models"] = json.loads(urllib.request.urlopen(a.url.rstrip("/") + "/v1/models", timeout=20).read())
        except Exception as e: meta["served_models_error"] = str(e)[:200]
    json.dump(meta, open(os.path.join(root, f"run_meta.{time.strftime('%Y%m%d_%H%M%S')}.json"), "w"), indent=1)
    jobs = [(it, s, os.path.join(root, it["id"], f"s{s}")) for it in items for s in seeds]
    recs = []; ctx = mp.get_context("spawn")
    with cf.ThreadPoolExecutor(a.conc) as gen, cf.ProcessPoolExecutor(a.workers, mp_context=ctx) as pp:
        pend = {}
        def todo(it, s, d): return a.reprocess or not os.path.exists(os.path.join(d, "record.json"))
        gfut = {gen.submit(generate, a, it, s, d): (it, s, d) for it, s, d in jobs if todo(it, s, d)}
        for it, s, d in jobs:
            if not todo(it, s, d): recs.append(json.load(open(os.path.join(d, "record.json"))))
        for f in cf.as_completed(gfut):
            it, s, d = gfut[f]
            try: f.result()
            except Exception as e: print("GEN FAIL", it["id"], s, e, flush=True); continue
            pend[pp.submit(process, it, d, a.tag, s, a.gold)] = (it, s)
        for f in cf.as_completed(pend):
            it, s = pend[f]
            try: r = f.result(); recs.append(r); print(f"[{a.tag}] {it['id']} s{s}: {'PASS' if r['pass'] else 'FAIL'} ({r['check_frac']:.2f}) stage={r.get('stage')} media={len(r['media'])}", flush=True)
            except Exception as e: print("PROC FAIL", it["id"], s, traceback.format_exc()[-800:], flush=True)
    S = {}
    for r in recs:
        S.setdefault(r["id"], dict(category=r["category"], method=r["method"], title=r["title"], runs={}))["runs"][str(r["seed"])] = dict(pass_=r["pass"], check_frac=r["check_frac"], stage=r.get("stage"), finish=r.get("finish"), ctoks=r.get("ctoks"))
    for k, v in S.items(): v["pass_rate"] = round(sum(x["pass_"] for x in v["runs"].values()) / max(1, len(v["runs"])), 4); v["mean_check_frac"] = round(sum(x["check_frac"] for x in v["runs"].values()) / max(1, len(v["runs"])), 4)
    tot = dict(n_runs=len(recs), pass_rate=round(sum(r["pass"] for r in recs) / max(1, len(recs)), 4), mean_check_frac=round(sum(r["check_frac"] for r in recs) / max(1, len(recs)), 4))
    json.dump(dict(meta=meta, overall=tot, items=S), open(os.path.join(root, "summary.json"), "w"), indent=1)
    print(json.dumps(dict(tag=a.tag, **tot)))
if __name__ == "__main__": main()
