#!/usr/bin/env python3
"""gen_offline_v3.py (mix_v3: adds math_v/phys_v/physsim caps; physsim 8192). URL prompts.jsonl out_groups.jsonl K [max_tokens_scale] [concurrency]
Samples K completions per prompt from OUR model (vLLM OpenAI server), splits thinking/final like reasoning_eval/score.py,
writes raw groups (prompt row + completions + finish/loop flags); score_offline.py adds rewards. Resumable (skips ids already in out)."""
import json, sys, os, time, hashlib, urllib.request, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.environ.get("MATHGRADE_DIR", "/workspace/halo/reasoning_eval"))
from mathgrade import looped as mg_looped
URL, INP, OUT, K = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
SCALE = float(sys.argv[5]) if len(sys.argv) > 5 else 1.0
CONC = int(sys.argv[6]) if len(sys.argv) > 6 else 32
MAXT = {"math": 4096, "code": 2048, "rdkit": 1536, "cad": 1536, "json": 1024,
        "math_v": 4096, "phys_v": 2048, "physsim": 8192}   # mix_v3: sim prompts get an 8192-token completion budget
def split(c):
    k = c.rfind("<|content_text|>")
    think = c[:k] if k >= 0 else c; final = c[k + len("<|content_text|>"):] if k >= 0 else ""
    for t in ("<|end_message|>", "<|message_model|>", "<|content_thinking|>", "<|content_model_end_sampling|>"):
        think = think.replace(t, ""); final = final.replace(t, "")
    return think.strip(), final.strip()
def run(row):
    hi = row["reasoning_effort"] == "high"
    body = {"model": "Inkling-2-Mini", "messages": [{"role": m["role"], "content": m["content"]} for m in row["prompt"]],
            "n": K, "max_tokens": int(MAXT[row["family"]] * SCALE), "temperature": 0.8, "top_p": 0.95,
            "seed": 4242 + int(hashlib.sha256(row["id"].encode()).hexdigest()[:6], 16) % 100000, "skip_special_tokens": False,
            "chat_template_kwargs": {"reasoning_effort": 0.9 if hi else 0}}
    for a in range(3):
        try:
            rq = urllib.request.Request(URL + "/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            d = json.load(urllib.request.urlopen(rq, timeout=3600)); break
        except Exception as e:
            err = str(e); time.sleep(5)
    else:
        return {"id": row["id"], "error": err}
    comps, raw = [], []
    for ch in d["choices"]:
        c = ch["message"]["content"] or ""; fin = ch["finish_reason"]
        think, final = split(c) if hi else ("", c.replace("<|message_model|>", "").replace("<|end_message|>", "").replace("<|content_text|>", "").strip())
        comps.append([{"role": "assistant", "content": final, "reasoning_content": think}])
        raw.append({"finish": fin, "looped": bool(mg_looped(c, fin)), "nchars": len(c)})
    out = {k: v for k, v in row.items()}
    out.update({"completions": comps, "raw": raw, "usage": d.get("usage", {})})
    return out
rows = [json.loads(l) for l in open(INP)]
done = set()
if os.path.exists(OUT):
    done = {json.loads(l)["id"] for l in open(OUT)}
todo = [r for r in rows if r["id"] not in done]
t0 = time.time(); n = 0
with open(OUT, "a") as f, cf.ThreadPoolExecutor(CONC) as ex:
    for res in ex.map(run, todo):
        f.write(json.dumps(res, ensure_ascii=False) + "\n"); f.flush(); n += 1
        if n % 20 == 0: print(f"{n}/{len(todo)} {time.time()-t0:.0f}s", flush=True)
print("GEN_DONE", n, f"{time.time()-t0:.0f}s")
