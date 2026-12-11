#!/usr/bin/env python3
import json,re,os
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP_USD=float(os.environ.get("CAP_USD","1.2"))  # incremental budget for this harvest
TARGET_WINS=int(os.environ.get("TARGET_WINS","55"))
src=[json.loads(l) for l in open("tax_more.jsonl")]
def norm(s): return re.sub(r"\s+"," ",s).strip().lower()
LABEL=("You are a tax litigation analyst. Read this US Tax Court opinion and output ONLY JSON: "
"{\"winner\":\"taxpayer\"|\"irs\"|\"split\"|\"unclear\",\"issue\":\"<=12 words\"}. winner=taxpayer only if the "
"taxpayer/petitioner prevailed in whole or substantial part.\n\nOPINION:\n")
def label(r):
    if or_client.spend()["usd"]>=CAP_USD: return None
    try: resp,_=or_client.chat([{"role":"user","content":LABEL+r["text"][:6000]}],max_tokens=70,temperature=0)
    except Exception: return None
    m=re.search(r'\{.*?\}',resp,re.S)
    if not m: return None
    try: j=json.loads(m.group(0))
    except: return None
    if j.get("winner")=="taxpayer": r["_issue"]=j.get("issue",""); return r
    return None
ask=("You are a tax attorney ADVOCATING FOR THE TAXPAYER. From this Tax Court opinion where the taxpayer "
"prevailed, write: (1) the issue; (2) the winning arguments and the evidence that carried them; (3) the IRS "
"counterarguments and why they failed; (4) the practical lesson for someone facing the IRS on a similar issue. "
"Quote AT LEAST TWO short passages VERBATIM in double quotes. Enhanced legal insight, not advice.\n\nOPINION:\n")
def gen(r):
    if or_client.spend()["usd"]>=CAP_USD: return None
    t=r["text"]
    try: resp,_=or_client.chat([{"role":"user","content":ask+t[:6500]}],max_tokens=950,temperature=0.3)
    except Exception: return None
    quotes=re.findall(r'"([^"]{15,})"',resp); sn=norm(t)
    ver=[q for q in quotes if norm(q)[:120] in sn]
    if len(ver)>=2:
        user=("Analyze this Tax Court opinion as a tax attorney advocating for the taxpayer: the issue, the winning "
        "arguments and evidence, the IRS position and why it failed, and the practical lesson. Quote the key "
        "passages. (Enhanced legal insight, not advice.)\n\nOPINION:\n"+t[:6500])
        return {"id":"law-tax-"+str(r.get("id","?")).replace("/","_")[:40],
            "messages":[{"role":"user","content":user},{"role":"assistant","content":resp}],
            "source":"US Tax Court opinions (andrew-mitchel, MIT)","license":"MIT/PD-opinion",
            "generator":"xiaomi/mimo-v2.6-flash@Featherless","outcome":"taxpayer",
            "verified_by":"quote-in-source >=2 verbatim","quotes_verified":len(ver),"domain":"law_tax"}
    return None
# PASS1 label -> collect wins (stop early once enough found)
wins=[]
with ThreadPoolExecutor(max_workers=8) as ex:
    futs=[ex.submit(label,r) for r in src]
    for f in as_completed(futs):
        d=f.result()
        if d: wins.append(d)
        if len(wins)>=int(TARGET_WINS*2.2): break
print(f"found {len(wins)} taxpayer-win opinions; label spend=$%.3f"%or_client.spend()["usd"],flush=True)
# PASS2 generate+verify
np=0
with open("law_tax_wins_extra.jsonl","w") as o, ThreadPoolExecutor(max_workers=8) as ex:
    for f in as_completed([ex.submit(gen,r) for r in wins]):
        d=f.result()
        if d: o.write(json.dumps(d)+"\n"); o.flush(); np+=1
        if np>=TARGET_WINS: break
print(f"WINS_HARVEST DONE verified_wins={np} spend=$%.4f"%or_client.spend()["usd"])
