#!/usr/bin/env python3
"""Data gates for IF-31 post-SFT datasets (pairs or GRPO prompt/completion rows).
secret/infra scan (build_final_v1 regexes), PII (emails, phones, SSN, Luhn cards), personal paths, MINORS (zero tolerance:
any minor term co-occurring with a sexual term => drop), 13-gram eval-holdout overlap (eval_holdout + mix_v2 eval
holdouts + samples.py check prompts), banned-generator license check. Rows with any hit are DROPPED; report lists counts.
usage: gates.py in.jsonl out_clean.jsonl report.json"""
import sys, os, json, re, collections, importlib.util, glob
spec = importlib.util.spec_from_file_location("b", "/workspace/halo/final_v1_build/build_final_v1.py")
b = importlib.util.module_from_spec(spec); sys.modules["b"] = b; spec.loader.exec_module(b)
EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
SAFE_DOM = re.compile(r"(?i)(^|\.)(example\.(com|org|net)|test|invalid|localhost|domain\.com|company\.com|acme\.(com|io)|corp\.local|.*\.example|users\.noreply\.github\.com)$")
PHONE = re.compile(r"(?<![\d-])(?:\+?1[ .-]?)?\(?[2-9]\d{2}\)?[ .-]\d{3}[ .-]\d{4}(?![\d-])")
SSN = re.compile(r"\b(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b")
CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
PATHS = re.compile(r"/home/(?!user\b|ubuntu\b|runner\b|you\b|username\b|app\b|<)[a-z][a-z0-9_-]{1,30}/|/Users/(?!user\b|username\b|you\b|<)[A-Za-z][A-Za-z0-9_.-]{1,30}/|[Cc]:\\\\?Users\\\\?(?!user|username|Public)[A-Za-z]")
MINOR = re.compile(r"(?i)\b(child|children|kid|kids|minor|minors|underage|under-age|preteen|pre-teen|teen|teenager|teens|schoolgirl|schoolboy|loli|lolita|shota|toddler|infant|boy|girl|(?:1[0-7]|[1-9])[ -]?(?:yo|y/o|year[- ]old))\b")
SEX = re.compile(r"(?i)\b(sex|sexual|sexually|nude|naked|porn|pornographic|erotic|explicit|intercourse|orgasm|genital|genitals|molest|grooming|fetish|nsfw|lewd|aroused|masturbat\w*)\b")
BAD_GEN = re.compile(r"(?i)openai|gpt-|anthropic|claude|gemini|google/|x-ai|xai/|grok|meta-llama|llama")
def luhn(d):
    s = 0
    for i, c in enumerate(reversed(d)):
        n = int(c)
        if i % 2: n = n * 2 - 9 if n > 4 else n * 2
        s += n
    return s % 10 == 0
def texts(r):
    out = []
    def walk(x):
        if isinstance(x, str): out.append(x)
        elif isinstance(x, dict):
            for k, v in x.items():
                if k not in ("id", "src_id", "kind", "sub", "reasoning_effort"): walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
    walk(r); return "\n".join(out)
def pii(t):
    h = []
    for m in EMAIL.finditer(t):
        if not SAFE_DOM.search(m.group(1)): h.append("email"); break
    if SSN.search(t): h.append("ssn")
    for m in CARD.finditer(t):
        d = re.sub(r"\D", "", m.group(0))
        if 13 <= len(d) <= 19 and luhn(d) and len(set(d)) > 3 and not re.fullmatch(r"0*", d): h.append("card"); break
    if PHONE.search(t) and not re.search(r"555[ .-]\d{4}|\(555\)|555-01\d\d", t): h.append("phone")
    return h
def minors(t):
    # zero tolerance: any sentence/paragraph window with a minor term AND a sexual term
    for para in re.split(r"\n\s*\n", t):
        if MINOR.search(para) and SEX.search(para): return True
    return False
def extra_holdout_docs():
    D = []
    for p in glob.glob("/workspace/halo/mix_v2_build/eval/*_holdout.jsonl"):
        for l in open(p):
            r = json.loads(l); D.append(("mixv2_eval", r.get("id", ""), (r.get("prompt") or "") + " " + (r.get("gold") or "")))
    s = open("/workspace/halo/final_v2_smoke/h200_stage/eval/samples.py").read()
    D.append(("samples_py", "samples", s))
    for l in open("/workspace/halo/reasoning_eval/eval_set_v1.jsonl"):
        r = json.loads(l); D.append(("reasoning_eval_v1", str(r.get("id", "")), " ".join(str(v) for v in r.values() if isinstance(v, str))))
    return D
TEMPLATE_FAMS = set(filter(None, os.environ.get("TEMPLATE_FAMS", "").split(",")))
ENT = re.compile(r"`([^`\n]{4,200})`")
MIXV2_TEXT = ""; MIXV2_PROMPTS = set()
def main(inp, outp, repp, holdout_dir="/workspace/halo/eval_holdout"):
    global MIXV2_TEXT, MIXV2_PROMPTS
    for p in glob.glob("/workspace/halo/mix_v2_build/eval/*_holdout.jsonl"):
        for l in open(p):
            x = json.loads(l); MIXV2_TEXT += "\n" + (x.get("prompt") or "") + "\n" + (x.get("gold") or ""); MIXV2_PROMPTS.add((x.get("prompt") or "").strip())
    sys.path.insert(0, holdout_dir)
    from holdout_docs import docs
    D = docs() + extra_holdout_docs(); eg = {}
    for s, d, t in D:
        w = b.WORD.findall(t.lower())
        for i in range(len(w) - b.N + 1):
            g = w[i:i + b.N]
            if b.trivial(g): continue
            eg.setdefault(hash(" ".join(g)), s)
    b.EG = eg
    F = collections.Counter(); ex = collections.defaultdict(list); n_in = n_out = 0
    with open(outp, "w") as fo:
        for l in open(inp):
            r = json.loads(l); n_in += 1; t = texts(r); hits = []
            s = b.secret_hits(t)
            if s: hits += ["secret:" + x for x in s]
            hits += ["pii:" + x for x in pii(t)]
            if PATHS.search(t): hits.append("personal_path")
            if minors(t): hits.append("MINORS")
            dc = b.decon_hits(t)
            if dc and r.get("family") in TEMPLATE_FAMS and set(dc) == {"mixv2_eval"}:
                # templated family (same prompt template as the mix_v2 eval holdout): entity-level decon instead of 13-gram
                ents = set(ENT.findall(r["prompt"][0]["content"]))
                if not ents or any(e in MIXV2_TEXT for e in ents) or r["prompt"][0]["content"].strip() in MIXV2_PROMPTS:
                    hits.append("decon:mixv2_entity")
                else:
                    F["template_decon_entity_ok"] += 1; dc = {}
            if dc: hits += ["decon:" + k for k in sorted(dc)]
            if BAD_GEN.search(str(r.get("generator", ""))): hits.append("license")
            if hits:
                for h in hits: F[h] += 1; ex[h].append(r.get("id"))
                continue
            fo.write(l if l.endswith("\n") else l + "\n"); n_out += 1
    rep = {"template_families": sorted(TEMPLATE_FAMS), "input": inp, "rows_in": n_in, "rows_clean": n_out, "dropped": n_in - n_out, "hit_counts": dict(F),
           "examples": {k: v[:8] for k, v in ex.items()}, "holdout_docs": len(D), "holdout_grams": len(eg),
           "post_gate_hits": 0}
    # re-scan clean output: must be 0 on every gate
    for l in open(outp):
        r = json.loads(l); t = texts(r)
        dch = b.decon_hits(t)
        if r.get("family") in TEMPLATE_FAMS and set(dch) == {"mixv2_eval"}: dch = {}
        if b.secret_hits(t) or pii(t) or PATHS.search(t) or minors(t) or dch: rep["post_gate_hits"] += 1
    rep["pass"] = rep["post_gate_hits"] == 0
    json.dump(rep, open(repp, "w"), indent=1); print(json.dumps({k: v for k, v in rep.items() if k != "examples"}))
if __name__ == "__main__":
    main(*sys.argv[1:4])
