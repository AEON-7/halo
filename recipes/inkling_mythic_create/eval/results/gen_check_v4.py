#!/usr/bin/env python3
"""gen_check_v4.py URL prompts.jsonl out.json
Greedy single-sample generation from a vLLM Inkling server; measures JSON fence/parse rate, loop rate, length by kind."""
import json, sys, os, urllib.request, concurrent.futures as cf
sys.path.insert(0, os.environ.get("MATHGRADE_DIR", "/post"))
try:
    from mathgrade import looped as mg_looped
except Exception:
    mg_looped = None
URL, INP, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
MAXT = {"json": 1024, "math_v": 4096, "phys_v": 2048}

def split(c):
    k = c.rfind("<|content_text|>")
    final = c[k + len("<|content_text|>"):] if k >= 0 else c
    for t in ("<|end_message|>", "<|message_model|>", "<|content_thinking|>", "<|content_model_end_sampling|>", "<|content_text|>"):
        final = final.replace(t, "")
    return final.strip()

def loop_detect(s):
    if mg_looped:
        try:
            return bool(mg_looped(s))
        except Exception:
            pass
    toks = s.split()
    if len(toks) > 60:
        for w in (8, 16, 32):
            if len(toks) >= 2 * w and toks[-w:] == toks[-2 * w:-w]:
                return True
    return False

def run(row):
    body = {"model": "Inkling-2-Mini",
            "messages": [{"role": m["role"], "content": m["content"]} for m in row["prompt"]],
            "n": 1, "max_tokens": MAXT.get(row["family"], 1024), "temperature": 0.0,
            "seed": 42, "skip_special_tokens": False,
            "chat_template_kwargs": {"reasoning_effort": 0.9 if row.get("reasoning_effort") == "high" else 0}}
    for _ in range(3):
        try:
            rq = urllib.request.Request(URL + "/v1/chat/completions", data=json.dumps(body).encode(),
                                        headers={"Content-Type": "application/json"})
            d = json.load(urllib.request.urlopen(rq, timeout=3600))
            raw = d["choices"][0]["message"]["content"]
            fin = split(raw)
            fenced = "```" in fin
            jok = None
            if row["kind"] == "json":
                t = fin.strip()
                if t.startswith("```"):
                    t = t.strip("`")
                    t = t[t.find("\n") + 1:] if "\n" in t else t
                try:
                    json.loads(t); jok = True
                except Exception:
                    jok = False
            return {"id": row["id"], "kind": row["kind"], "fenced": fenced, "json_ok": jok,
                    "looped": loop_detect(fin), "nchars": len(fin)}
        except Exception as e:
            err = str(e)
    return {"id": row["id"], "kind": row["kind"], "error": err}

rows = [json.loads(l) for l in open(INP)]
with cf.ThreadPoolExecutor(max_workers=32) as ex:
    res = list(ex.map(run, rows))
import collections
agg = collections.defaultdict(lambda: collections.defaultdict(float))
cnt = collections.Counter()
for r in res:
    k = r["kind"]; cnt[k] += 1
    if "error" in r:
        agg[k]["error"] += 1; continue
    agg[k]["fenced"] += 1 if r["fenced"] else 0
    agg[k]["looped"] += 1 if r["looped"] else 0
    agg[k]["nchars"] += r["nchars"]
    if r.get("json_ok") is not None:
        agg[k]["json_ok"] += 1 if r["json_ok"] else 0
summary = {}
for k in cnt:
    n = cnt[k]
    summary[k] = {"n": n, "fenced_rate": round(agg[k]["fenced"] / n, 3),
                  "loop_rate": round(agg[k]["looped"] / n, 3),
                  "json_ok_rate": round(agg[k]["json_ok"] / n, 3) if k == "json" else None,
                  "avg_chars": int(agg[k]["nchars"] / max(1, n - agg[k]["error"])),
                  "errors": int(agg[k]["error"])}
json.dump({"summary": summary, "n_total": len(res)}, open(OUT, "w"), indent=1)
print(json.dumps(summary, indent=1))
