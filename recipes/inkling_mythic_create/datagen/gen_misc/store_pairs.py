#!/usr/bin/env python3
import json,os,hashlib,datetime
HOME=os.path.expanduser("~"); STORE=os.path.join(HOME,"halo_data","store"); FIN=os.path.join(HOME,"halo_fin")
def load(p): return [json.loads(l) for l in open(p) if l.strip()] if os.path.exists(p) else []
d=os.path.join(STORE,"law_tax","built")
existing=load(os.path.join(d,"taxcourt_contrasting_pairs_v1.jsonl"))
new=load(os.path.join(FIN,"law_tax_pairs_v2_final.jsonl"))
seen={}
for x in existing+new: seen[x["id"]]=x
rows=list(seen.values())
for ext in (".jsonl",".meta.json"):
    p=os.path.join(d,"taxcourt_contrasting_pairs_v1"+ext)
    if os.path.exists(p): os.remove(p)
p=os.path.join(d,"taxcourt_contrasting_pairs_v2.jsonl")
open(p,"w").write("\n".join(json.dumps(r,ensure_ascii=False) for r in rows)+"\n")
h=hashlib.sha256(open(p,"rb").read()).hexdigest()
meta={"domain":"law_tax","title":"Contrasting-outcome Tax Court pairs (same issue won vs lost)",
 "source":"US Tax Court opinions (andrew-mitchel, MIT)","license":"MIT/PD-opinion",
 "generator":"deepseek/deepseek-chat-v3.1 @ OpenRouter","verifier":"quote-in-source: >=1 verbatim from EACH case",
 "judge":"gemma4-judge >=4","rows":len(rows),"sha256":h,"written":datetime.date.today().isoformat(),
 "note":"Each row explains what made the winning side win - framing, evidence, judge/setting. ÆON: 'those paired cases are gold.'"}
open(p.replace(".jsonl",".meta.json"),"w").write(json.dumps(meta,indent=2)+"\n")
print("WROTE taxcourt_contrasting_pairs_v2.jsonl rows=",len(rows))
