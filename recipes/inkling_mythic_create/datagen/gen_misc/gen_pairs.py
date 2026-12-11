#!/usr/bin/env python3
import json,re,os
from collections import defaultdict,Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP_USD=float(os.environ.get("CAP_USD","1.0"))
OUT="law_tax_pairs_v2.jsonl"
pool={}
for fn in ["tax_sel.jsonl","tax_more.jsonl"]:
    for l in open(fn):
        r=json.loads(l); i=str(r.get("id","?"))
        if i in pool: continue
        if 1500<=len(r.get("text",""))<=9000: pool[i]=r
pool=list(pool.values())[:1000]
def norm(s): return re.sub(r"\s+"," ",s).strip().lower()
TOPICS=["business expense substantiation","hobby loss / profit motive","charitable contribution & valuation",
"innocent spouse relief","reasonable cause penalty abatement","accuracy-related penalty","worker classification",
"unreported income / bank deposits","alimony","casualty/theft loss","retirement/IRA distribution","gift vs income",
"gambling losses","home office deduction","depreciation/section 179","passthrough (S-corp/partnership)",
"collection due process","statute of limitations","fraud penalty","foreign income/FBAR","EITC eligibility",
"dependency/filing status","basis/capital gain","bad debt deduction","self-employment tax","medical expense deduction","other"]
LBL=("Read this US Tax Court opinion and output ONLY JSON: {\"winner\":\"taxpayer\"|\"irs\"|\"split\"|\"unclear\","
"\"topic\":\"<closest from list>\"}. winner=taxpayer only if taxpayer prevailed wholly/substantially. List: "+"; ".join(TOPICS)+".\n\nOPINION:\n")
def label(r):
    if or_client.spend()["usd"]>=CAP_USD: return None
    try: resp,_=or_client.chat([{"role":"user","content":LBL+r["text"][:5800]}],max_tokens=55,temperature=0)
    except Exception: return None
    m=re.search(r'\{.*?\}',resp,re.S)
    if not m: return None
    try: j=json.loads(m.group(0))
    except: return None
    if j.get("winner") in ("taxpayer","irs","split"): r["_w"]=j["winner"]; r["_t"]=j.get("topic","other"); return r
    return None
labeled=[]
with ThreadPoolExecutor(max_workers=6) as ex:
    for f in as_completed([ex.submit(label,r) for r in pool]):
        d=f.result()
        if d: labeled.append(d)
print("labeled",len(labeled),dict(Counter(x["_w"] for x in labeled)),"spend=$%.3f"%or_client.spend()["usd"],flush=True)
by=defaultdict(lambda:{"w":[],"l":[]})
for r in labeled: by[r["_t"]]["w" if r["_w"]=="taxpayer" else "l"].append(r)
pairs=[]
for topic,d in by.items():
    if topic=="other": continue
    n=min(len(d["w"]),len(d["l"]),4)   # up to 4 pairs per topic
    for i in range(n): pairs.append((topic,d["w"][i],d["l"][i]))
print("candidate pairs",len(pairs),flush=True)
done=set()
if os.path.exists(OUT):
    for l in open(OUT):
        try: done.add(json.loads(l)["id"])
        except: pass
import threading; lock=threading.Lock(); fo=open(OUT,"a")
def gen(args):
    if or_client.spend()["usd"]>=CAP_USD: return "budget"
    topic,wr,lr=args
    pid="law-tax-pair2-"+re.sub(r'\W+','',topic)[:18]+"-"+str(wr.get("id","?"))[:12]
    if pid in done: return "skip"
    ask=("You are a tax litigation analyst. Here are TWO US Tax Court opinions on a similar issue ("+topic+"): in CASE A "
    "the taxpayer PREVAILED; in CASE B the taxpayer did NOT. Write a contrasting analysis: (1) the shared issue; (2) what "
    "the winning side did differently - framing, evidence, substantiation, the record, the setting; (3) why the losing "
    "side fell short; (4) the actionable lesson on HOW to argue this to win. Quote AT LEAST ONE short passage VERBATIM "
    "(double quotes) from EACH case. Enhanced legal insight, not advice.\n\n=== CASE A (won) ===\n"+wr["text"][:4200]+
    "\n\n=== CASE B (lost) ===\n"+lr["text"][:4200])
    try: resp,_=or_client.chat([{"role":"user","content":ask}],max_tokens=1100,temperature=0.3)
    except Exception: return "err"
    qa=[x for x in re.findall(r'"([^"]{12,})"',resp) if norm(x)[:110] in norm(wr["text"])]
    qb=[x for x in re.findall(r'"([^"]{12,})"',resp) if norm(x)[:110] in norm(lr["text"])]
    if qa and qb:
        user=("Compare these two Tax Court opinions on "+topic+" - one the taxpayer won, one lost - and explain what made "
        "the difference and how to argue it to win. Quote from each. (Enhanced legal insight, not advice.)\n\n"
        "=== CASE A (won) ===\n"+wr["text"][:4200]+"\n\n=== CASE B (lost) ===\n"+lr["text"][:4200])
        row={"id":pid,"messages":[{"role":"user","content":user},{"role":"assistant","content":resp}],
          "source":"US Tax Court opinions (andrew-mitchel, MIT)","license":"MIT/PD-opinion",
          "generator":"deepseek/deepseek-chat-v3.1 @ OpenRouter","outcome":"contrasting_pair","topic":topic,
          "verified_by":"quote-in-source: >=1 verbatim from each case","domain":"law_tax"}
        with lock: fo.write(json.dumps(row)+"\n"); fo.flush()
        return "ok"
    return "noquote"
res=Counter()
with ThreadPoolExecutor(max_workers=6) as ex:
    for f in as_completed([ex.submit(gen,p) for p in pairs]): res[f.result()]+=1
fo.close()
print("PAIRS v2:",dict(res),"spend=$%.4f"%or_client.spend()["usd"],"total_out="+str(sum(1 for _ in open(OUT))))
