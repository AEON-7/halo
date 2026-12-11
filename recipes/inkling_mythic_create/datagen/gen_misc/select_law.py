#!/usr/bin/env python3
import os,json,re
HOME=os.path.expanduser("~"); STORE=os.path.join(HOME,"halo_data","store")
WORD=re.compile(r"^[A-Za-z][a-z]{1,}$")
def clean_ratio(t):
    toks=t.split()
    if len(toks)<80: return 0.0
    good=sum(1 for w in toks if WORD.match(w))
    return good/len(toks)
# tax-court: OCR-clean filter
tax=os.path.join(STORE,"law_tax","raw","tax-court-opinions","data.jsonl")
out=[]
for l in open(tax):
    try: r=json.loads(l)
    except: continue
    t=r.get("text","")
    if not (1500<=len(t)<=9000): continue
    cr=clean_ratio(t)
    if cr>=0.55:
        out.append({"id":r.get("filename","?"),"opinion_name":r.get("opinion_name",""),
                    "year":r.get("year",""),"judge":r.get("judge_name",""),"clean_ratio":round(cr,3),"text":t})
out.sort(key=lambda x:-x["clean_ratio"])
out=out[:500]
open("/tmp/tax_sel.jsonl","w").write("\n".join(json.dumps(r) for r in out)+"\n")
print("tax-court kept",len(out),"of clean-enough; clean_ratio range",
      round(out[-1]["clean_ratio"],3) if out else 0,"-",round(out[0]["clean_ratio"],3) if out else 0)
# CAP: select clean moderate-length
cap=os.path.join(STORE,"law_business","raw","caselaw-cap-slice","data.jsonl")
co=[]
for l in open(cap):
    try: r=json.loads(l)
    except: continue
    t=r.get("text","")
    if 1500<=len(t)<=7000 and clean_ratio(t)>=0.6:
        co.append({"id":r.get("id","?"),"text":t})
    if len(co)>=400: break
open("/tmp/cap_sel.jsonl","w").write("\n".join(json.dumps(r) for r in co)+"\n")
print("CAP selected",len(co))
