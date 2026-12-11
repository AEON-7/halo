#!/usr/bin/env python3
import json,os,hashlib,glob
HOME=os.path.expanduser("~"); STORE=os.path.join(HOME,"halo_data","store")
def load(p): return [json.loads(l) for l in open(p) if l.strip()] if os.path.exists(p) else []
d=os.path.join(STORE,"law_business","built")
v2=os.path.join(d,"cap_litigator_quoteverified_v2.jsonl")
proof=os.path.join(d,"cap_litigator_quoteverified_v1.jsonl")
if os.path.exists(proof):
    seen={}
    for x in load(v2)+load(proof): seen[x["id"]]=x
    rows=list(seen.values())
    open(v2,"w").write("\n".join(json.dumps(r,ensure_ascii=False) for r in rows)+"\n")
    for ext in (".jsonl",".meta.json"):
        pp=os.path.join(d,"cap_litigator_quoteverified_v1"+ext)
        if os.path.exists(pp): os.remove(pp)
    # refresh v2 meta rows/sha
    mp=v2.replace(".jsonl",".meta.json"); m=json.load(open(mp))
    m["rows"]=len(rows); m["sha256"]=hashlib.sha256(open(v2,"rb").read()).hexdigest()
    open(mp,"w").write(json.dumps(m,indent=2,ensure_ascii=False)+"\n")
    print("merged proof into v2; rows now",len(rows))
# add judge_pass numeric to new metas for index clarity
for mp in glob.glob(os.path.join(STORE,"*","built","*.meta.json")):
    m=json.load(open(mp))
    if "judge_pass" not in m and "pass_rate" not in m and isinstance(m.get("judge"),str):
        m["judge_pass"]="judge>=4 gate"
        open(mp,"w").write(json.dumps(m,indent=2,ensure_ascii=False)+"\n")
print("metas normalized")
