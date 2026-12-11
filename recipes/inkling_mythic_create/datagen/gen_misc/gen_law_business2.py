#!/usr/bin/env python3
import json,re,os,sys
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP_USD=float(os.environ.get("CAP_USD","2.0"))
N=int(os.environ.get("N","260"))
src=[json.loads(l) for l in open("cap_sel2.jsonl")][:N]
INSTR=("You are an experienced litigator. Read the court opinion and write a focused case analysis with: "
"(1) Issue; (2) each side's strongest argument; (3) the holding and the court's reasoning; (4) one "
"practical lesson for a lawyer in a similar matter. Ground it by quoting AT LEAST TWO short passages "
"VERBATIM from the opinion, each in double quotes. Be precise; do not invent facts. This is enhanced "
"legal insight, not legal advice.\n\nOPINION:\n")
def norm(s): return re.sub(r"\s+"," ",s).strip().lower()
def work(r):
    if or_client.spend()["usd"]>=CAP_USD: return None
    src_t=r["text"]
    try: resp,_=or_client.chat([{"role":"user","content":INSTR+src_t[:7000]}],max_tokens=900,temperature=0.3)
    except Exception as e: return {"ok":False,"err":str(e)[:80]}
    quotes=re.findall(r'"([^"]{15,})"',resp); sn=norm(src_t)
    ver=[q for q in quotes if norm(q)[:120] in sn]
    if len(ver)>=2:
        user=("Analyze this court opinion the way a litigator would - issue, both sides' best arguments, the "
               "holding and reasoning, and the practical lesson - quoting the key passages. (Enhanced legal "
               "insight, not legal advice.)\n\nOPINION:\n"+src_t[:7000])
        return {"ok":True,"row":{"id":"law-cap-"+str(r.get("id","?")).replace("/","_")[:40],
            "messages":[{"role":"user","content":user},{"role":"assistant","content":resp}],
            "source":"Caselaw Access Project","license":"Public Domain","generator":__import__("os").environ.get("OR_MODEL","xiaomi/mimo-v2.6-flash")+"@openrouter",
            "verified_by":"quote-in-source >=2 verbatim","quotes_verified":len(ver),"domain":"law_business"}}
    return {"ok":False,"quotes":len(quotes),"ver":len(ver)}
rows=[]; np=nf=0
with open("law_business2_candidates.jsonl","w") as o, ThreadPoolExecutor(max_workers=8) as ex:
    for f in as_completed([ex.submit(work,r) for r in src]):
        d=f.result()
        if d is None: continue
        if d.get("ok"): o.write(json.dumps(d["row"])+"\n"); o.flush(); np+=1
        else: nf+=1
        if (np+nf)%20==0: print(f"law_business pass={np} fail={nf} spend=${or_client.spend()['usd']:.3f}",flush=True)
print(f"LAW_BUSINESS DONE pass={np} fail={nf} spend=${or_client.spend()['usd']:.4f} calls={or_client.spend()['calls']}")
