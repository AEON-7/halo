import json, os, time, urllib.request
MODEL = os.environ.get("AB_MODEL", "Inkling-2-Mini")
def split(c):
    k = c.rfind("<|content_text|>")
    think = c[:k] if k >= 0 else c
    final = c[k + len("<|content_text|>"):] if k >= 0 else ""
    for t in ("<|end_message|>", "<|message_model|>", "<|content_thinking|>", "<|content_model_end_sampling|>", "<|content_text|>"):
        think = think.replace(t, ""); final = final.replace(t, "")
    return think.strip(), final.strip(), k >= 0
def post_stream(url, body, timeout=1800):
    """SSE streaming call (keeps bytes flowing so intermediaries do not drop long non-streaming requests). Returns (content, finish_reason, completion_tokens)."""
    b = dict(body); b["stream"] = True; b["stream_options"] = {"include_usage": True}
    r = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(b).encode(), headers={"Content-Type": "application/json"})
    parts = []; fin = None; ct = None; nchunk = 0
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        for line in resp:
            line = line.decode("utf-8", "replace").strip()
            if not line.startswith("data:"): continue
            p = line[5:].strip()
            if p == "[DONE]": break
            j = json.loads(p)
            if j.get("usage"): ct = j["usage"].get("completion_tokens", ct)
            for ch in j.get("choices", []):
                d = ch.get("delta", {}).get("content")
                if d: parts.append(d); nchunk += 1
                if ch.get("finish_reason"): fin = ch["finish_reason"]
    if fin is None: raise IOError("stream ended without finish_reason")
    return "".join(parts), fin, (ct if ct is not None else nchunk)
def chat(url, messages, seed, max_tokens=8192, effort=0.9, temperature=0.6, top_p=0.95, tries=3):
    body = {"model": MODEL, "messages": messages, "max_tokens": max_tokens, "temperature": temperature, "top_p": top_p,
            "seed": seed, "skip_special_tokens": False, "chat_template_kwargs": {"reasoning_effort": effort}}
    err = ""
    for _ in range(tries):
        try:
            c, f, n = post_stream(url, body, int(os.environ.get("REQ_TIMEOUT", "240")))
            return {"raw": c, "finish": f, "ctoks": n}
        except Exception as e:
            err = str(e); time.sleep(5)
    return {"raw": "", "finish": "error", "ctoks": 0, "error": err}
def loop_flag(raw, finish):
    return finish == "length"   # generation hit the cap (runaway/loop or too-long); stricter text-loop detector used for math via mathgrade.looped
