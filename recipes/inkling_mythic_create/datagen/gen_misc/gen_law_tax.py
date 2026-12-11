#!/usr/bin/env python3
import json,re,os
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP_USD=float(os.environ.get("CAP_USD","2.5"))
src=[json.loads(l) for l in open("tax_sel.jsonl")]
def norm(s): return re.sub(r"\s+"," ",s).strip().lower()
# PASS 1: outcome labeling
LABEL=("You are a tax litigation analyst. Read this US Tax Court opinion and output ONLY JSON: "
"{\"winner\":\"taxpayer\"|\"irs\"|\"split\"|\"unclear\",\"issue\":\"<=12 words\",\"confidence\":0-1}. "
"winner=taxpayer if the taxpayer/petitioner prevailed in whole or substantial part (incl. penalty abatement, "
"reversal, burden/procedural win); irs if the Commissioner prevailed; split if mixed.\n\nOPINION:\n")
def label(r):
    if or_client.spend()["usd"]>=CAP_USD: return None
    try: resp,_=or_client.chat([{"role":"user","content":LABEL+r["text"][:6000]}],max_tokens=80,temperature=0)
    except Exception: return None
    m=re.search(r'\{.*?\}',resp,re.S)
    if not m: return None
    try: j=json.loads(m.group(0))
    except: return None
    r["_label"]=j; return r
labeled=[]
with ThreadPoolExecutor(max_workers=8) as ex:
    for f in as_completed([ex.submit(label,r) for r in src]):
        d=f.result()
        if d and d.get("_label",{}).get("winner") in ("taxpayer","irs","split"): labeled.append(d)
from collections import Counter
c=Counter(r["_label"]["winner"] for r in labeled)
print("LABELS:",dict(c),"labeled",len(labeled),"spend=$%.3f"%or_client.spend()["usd"],flush=True)
wins=[r for r in labeled if r["_label"]["winner"]=="taxpayer"]
losses=[r for r in labeled if r["_label"]["winner"] in ("irs","split")]
# win-slant ~68%: pick targets
TARGET=min(200, len(labeled))
nwin=int(round(TARGET*0.68)); nloss=TARGET-nwin
sel=wins[:nwin]+losses[:nloss]
print(f"selected {len(sel)} = {min(nwin,len(wins))} wins + {min(nloss,len(losses))} losses",flush=True)
# PASS 2: generate taxpayer-advocacy analysis
def gen(r):
    if or_client.spend()["usd"]>=CAP_USD: return None
    w=r["_label"]["winner"]; t=r["text"]
    if w=="taxpayer":
        ask=("You are a tax attorney ADVOCATING FOR THE TAXPAYER. From this Tax Court opinion where the "
        "taxpayer prevailed, write: (1) the issue; (2) the winning arguments and the evidence that carried them; "
        "(3) the IRS counterarguments and why they failed; (4) the practical lesson for someone facing the IRS on "
        "a similar issue. Quote AT LEAST TWO short passages VERBATIM in double quotes. Enhanced legal insight, not advice.")
    else:
        ask=("You are a tax attorney. From this Tax Court opinion where the taxpayer did NOT fully prevail, write: "
        "(1) the issue; (2) the taxpayer's arguments and WHY they failed; (3) what evidence or framing could have "
        "changed the result; (4) the practical lesson so someone can avoid the same loss. Quote AT LEAST TWO short "
        "passages VERBATIM in double quotes. Enhanced legal insight, not advice.")
    try: resp,_=or_client.chat([{"role":"user","content":ask+"\n\nOPINION:\n"+t[:6500]}],max_tokens=950,temperature=0.3)
    except Exception as e: return {"ok":False,"err":str(e)[:80]}
    quotes=re.findall(r'"([^"]{15,})"',resp); sn=norm(t)
    ver=[q for q in quotes if norm(q)[:120] in sn]
    if len(ver)>=2:
        user=("Analyze this Tax Court opinion as a tax attorney advocating for the taxpayer: the issue, the "
        "winning (or failing) arguments and evidence, the IRS position, and the practical lesson. Quote the key "
        "passages. (Enhanced legal insight, not advice.)\n\nOPINION:\n"+t[:6500])
        return {"ok":True,"row":{"id":"law-tax-"+str(r.get("id","?")).replace("/","_")[:40],
            "messages":[{"role":"user","content":user},{"role":"assistant","content":resp}],
            "source":"US Tax Court opinions (andrew-mitchel, MIT)","license":"MIT/PD-opinion","generator":"xiaomi/mimo-v2.6-flash@Featherless",
            "outcome":w,"verified_by":"quote-in-source >=2 verbatim","quotes_verified":len(ver),"domain":"law_tax"}}
    return {"ok":False,"ver":len(ver)}
rows=[]; np=nf=0; wk=Counter()
with open("law_tax_candidates.jsonl","w") as o, ThreadPoolExecutor(max_workers=8) as ex:
    for f in as_completed([ex.submit(gen,r) for r in sel]):
        d=f.result()
        if d is None: continue
        if d.get("ok"): o.write(json.dumps(d["row"])+"\n"); o.flush(); np+=1; wk[d["row"]["outcome"]]+=1
        else: nf+=1
print(f"LAW_TAX DONE pass={np} fail={nf} outcomes={dict(wk)} spend=$%.4f"%or_client.spend()["usd"])
