#!/usr/bin/env python3
import os,json,re
HOME=os.path.expanduser("~"); STORE=os.path.join(HOME,"halo_data","store")
WORD=re.compile(r"^[A-Za-z][a-z]{1,}$")
def cr(t):
    toks=t.split()
    if len(toks)<80: return 0.0
    return sum(1 for w in toks if WORD.match(w))/len(toks)
tax=os.path.join(STORE,"law_tax","raw","tax-court-opinions","data.jsonl")
rows=[]
for l in open(tax):
    try: r=json.loads(l)
    except: continue
    t=r.get("text","")
    if not (1500<=len(t)<=9000): continue
    c=cr(t)
    if c>=0.55: rows.append((c,r))
rows.sort(key=lambda x:-x[0])
# skip first 500 (already used), take next 1300
nxt=rows[500:1800]
out=[{"id":r.get("filename","?"),"year":r.get("year",""),"text":r.get("text","")} for _,r in nxt]
open("/tmp/tax_more.jsonl","w").write("\n".join(json.dumps(r) for r in out)+"\n")
print("next tranche",len(out))
