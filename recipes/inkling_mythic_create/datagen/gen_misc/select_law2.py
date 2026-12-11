#!/usr/bin/env python3
import os,json,re
HOME=os.path.expanduser("~"); STORE=os.path.join(HOME,"halo_data","store")
WORD=re.compile(r"^[A-Za-z][a-z]{1,}$")
def cr(t):
    toks=t.split()
    if len(toks)<80: return 0.0
    return sum(1 for w in toks if WORD.match(w))/len(toks)
# CAP tranche 2: clean moderate opinions, skip first 400 already used
cap=os.path.join(STORE,"law_business","raw","caselaw-cap-slice","data.jsonl")
co=[]; seen=0
for l in open(cap):
    try: r=json.loads(l)
    except: continue
    t=r.get("text","")
    if 1500<=len(t)<=7000 and cr(t)>=0.6:
        seen+=1
        if seen<=400: continue   # skip first 400 used in round 1
        co.append({"id":r.get("id","?"),"text":t})
    if len(co)>=900: break
open("/tmp/cap_sel2.jsonl","w").write("\n".join(json.dumps(r) for r in co)+"\n")
print("CAP tranche2",len(co))
