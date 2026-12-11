#!/usr/bin/env python3
import json,re,os
from collections import Counter,defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP_USD=float(os.environ.get("CAP_USD","1.6"))
excl=set(x.strip() for x in open("v1_tax_ids.txt") if x.strip())
pool={}
for fn in ["tax_sel.jsonl","tax_more.jsonl"]:
    for l in open(fn):
        r=json.loads(l); i=str(r.get("id","?"))
        if i in excl or i in pool: continue
        if 1500<=len(r.get("text",""))<=9000: pool[i]=r
pool=list(pool.values())[:900]
print("pool (excl v1):",len(pool),flush=True)
def norm(s): return re.sub(r"\s+"," ",s).strip().lower()
TOPICS=["business expense substantiation","hobby loss / profit motive","charitable contribution & valuation",
"innocent spouse relief","reasonable cause penalty abatement","accuracy-related penalty","worker classification",
"unreported income / bank deposits","alimony","casualty/theft loss","retirement/IRA distribution",
"gift vs income","gambling losses","home office deduction","depreciation/section 179","passthrough (S-corp/partnership)",
"collection due process","statute of limitations","fraud penalty","foreign income/FBAR","EITC eligibility",
"dependency/filing status","basis/capital gain","bad debt deduction","self-employment tax","other"]
LBL=("Read this US Tax Court opinion and output ONLY JSON: {\"winner\":\"taxpayer\"|\"irs\"|\"split\"|\"unclear\","
"\"topic\":\"<pick the single closest from the list>\"}. winner=taxpayer only if the taxpayer prevailed in whole "
"or substantial part. List: "+"; ".join(TOPICS)+".\n\nOPINION:\n")
def label(r):
    if or_client.spend()["usd"]>=CAP_USD: return None
    try: resp,_=or_client.chat([{"role":"user","content":LBL+r["text"][:6000]}],max_tokens=60,temperature=0)
    except Exception: return None
    m=re.search(r'\{.*?\}',resp,re.S)
    if not m: return None
    try: j=json.loads(m.group(0))
    except: return None
    if j.get("winner") in ("taxpayer","irs","split","unclear"):
        r["_w"]=j["winner"]; r["_t"]=j.get("topic","other"); return r
    return None
labeled=[]
with ThreadPoolExecutor(max_workers=4) as ex:
    for f in as_completed([ex.submit(label,r) for r in pool]):
        d=f.result()
        if d and d["_w"]!="unclear": labeled.append(d)
c=Counter(r["_w"] for r in labeled)
print("LABELED",len(labeled),dict(c),"spend=$%.3f"%or_client.spend()["usd"],flush=True)

# ---- SINGLES top-up (slant 68%) ----
wins=[r for r in labeled if r["_w"]=="taxpayer"]; losses=[r for r in labeled if r["_w"] in ("irs","split")]
NSW=min(len(wins),70); NSL=min(len(losses),int(NSW*0.32/0.68))
singles=wins[:NSW]+losses[:NSL]
def gen_single(r):
    if or_client.spend()["usd"]>=CAP_USD: return None
    t=r["text"]; w=r["_w"]
    if w=="taxpayer":
        ask=("You are a tax attorney ADVOCATING FOR THE TAXPAYER. From this Tax Court opinion where the taxpayer "
        "prevailed, write: (1) issue; (2) the winning arguments and the evidence that carried them; (3) the IRS "
        "counterarguments and why they failed; (4) the practical lesson for someone facing the IRS. Quote AT LEAST "
        "TWO short passages VERBATIM in double quotes. Enhanced legal insight, not advice.\n\nOPINION:\n")
    else:
        ask=("You are a tax attorney. From this Tax Court opinion where the taxpayer did NOT fully prevail, write: "
        "(1) issue; (2) the taxpayer's arguments and WHY they failed; (3) what evidence or framing could have changed "
        "the result; (4) the practical lesson to avoid the loss. Quote AT LEAST TWO short passages VERBATIM in double "
        "quotes. Enhanced legal insight, not advice.\n\nOPINION:\n")
    try: resp,_=or_client.chat([{"role":"user","content":ask+t[:6500]}],max_tokens=950,temperature=0.3)
    except Exception: return None
    q=[x for x in re.findall(r'"([^"]{15,})"',resp) if norm(x)[:120] in norm(t)]
    if len(q)>=2:
        user=("Analyze this Tax Court opinion as a tax attorney advocating for the taxpayer: the issue, the winning (or "
        "failing) arguments and evidence, the IRS position, and the practical lesson. Quote the key passages. "
        "(Enhanced legal insight, not advice.)\n\nOPINION:\n"+t[:6500])
        return {"id":"law-tax-"+str(r.get("id","?")).replace("/","_")[:40],
          "messages":[{"role":"user","content":user},{"role":"assistant","content":resp}],
          "source":"US Tax Court opinions (andrew-mitchel, MIT)","license":"MIT/PD-opinion",
          "generator":__import__("os").environ.get("OR_MODEL","xiaomi/mimo-v2.6-flash")+"@openrouter","outcome":w,"topic":r["_t"],
          "verified_by":"quote-in-source >=2 verbatim","quotes_verified":len(q),"domain":"law_tax"}
    return None
ns=0
with open("law_tax_singles_v2.jsonl","w") as o, ThreadPoolExecutor(max_workers=4) as ex:
    for f in as_completed([ex.submit(gen_single,r) for r in singles]):
        d=f.result()
        if d: o.write(json.dumps(d)+"\n"); o.flush(); ns+=1
print("SINGLES v2",ns,"spend=$%.3f"%or_client.spend()["usd"],flush=True)

# ---- CONTRASTING PAIRS ----
by=defaultdict(lambda:{"w":[],"l":[]})
for r in labeled:
    by[r["_t"]]["w" if r["_w"]=="taxpayer" else "l"].append(r)
pairs=[]
for topic,d in by.items():
    if topic=="other": continue
    for i in range(min(2,len(d["w"]),len(d["l"]))):
        pairs.append((topic,d["w"][i],d["l"][i]))
print("candidate pairs:",len(pairs),flush=True)
def gen_pair(args):
    if or_client.spend()["usd"]>=CAP_USD: return None
    topic,wr,lr=args
    ask=("You are a tax litigation analyst. Here are TWO US Tax Court opinions on a similar issue ("+topic+"): in CASE A "
    "the taxpayer PREVAILED; in CASE B the taxpayer did NOT. Write a contrasting analysis: (1) the shared issue; (2) "
    "what the winning side did differently - framing, evidence, substantiation, the record, the setting; (3) why the "
    "losing side fell short; (4) the actionable lesson on HOW to argue this to win. Quote AT LEAST ONE short passage "
    "VERBATIM (in double quotes) from EACH case. Enhanced legal insight, not advice.\n\n=== CASE A (taxpayer won) ===\n"
    +wr["text"][:4200]+"\n\n=== CASE B (taxpayer lost) ===\n"+lr["text"][:4200])
    try: resp,_=or_client.chat([{"role":"user","content":ask}],max_tokens=1100,temperature=0.3)
    except Exception: return None
    qa=[x for x in re.findall(r'"([^"]{15,})"',resp) if norm(x)[:120] in norm(wr["text"])]
    qb=[x for x in re.findall(r'"([^"]{15,})"',resp) if norm(x)[:120] in norm(lr["text"])]
    if qa and qb:
        user=("Compare these two Tax Court opinions on "+topic+" - one the taxpayer won, one they lost - and explain what "
        "made the difference and how to argue it to win. Quote from each. (Enhanced legal insight, not advice.)\n\n"
        "=== CASE A (won) ===\n"+wr["text"][:4200]+"\n\n=== CASE B (lost) ===\n"+lr["text"][:4200])
        return {"id":"law-tax-pair-"+re.sub(r'\W+','',topic)[:20]+"-"+str(wr.get("id","?"))[:12],
          "messages":[{"role":"user","content":user},{"role":"assistant","content":resp}],
          "source":"US Tax Court opinions (andrew-mitchel, MIT)","license":"MIT/PD-opinion",
          "generator":__import__("os").environ.get("OR_MODEL","xiaomi/mimo-v2.6-flash")+"@openrouter","outcome":"contrasting_pair","topic":topic,
          "verified_by":"quote-in-source: >=1 verbatim from each case","domain":"law_tax"}
    return None
npair=0
with open("law_tax_pairs_v1.jsonl","w") as o, ThreadPoolExecutor(max_workers=4) as ex:
    for f in as_completed([ex.submit(gen_pair,p) for p in pairs]):
        d=f.result()
        if d: o.write(json.dumps(d)+"\n"); o.flush(); npair+=1
print(f"PAIRS v1 {npair} spend=$%.4f"%or_client.spend()["usd"])
