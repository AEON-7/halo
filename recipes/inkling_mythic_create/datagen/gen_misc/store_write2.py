#!/usr/bin/env python3
import json,os,hashlib,datetime
from collections import Counter
HOME=os.path.expanduser("~"); STORE=os.path.join(HOME,"halo_data","store"); FIN=os.path.join(HOME,"halo_fin")
DATE=datetime.date.today().isoformat()
def load(p): return [json.loads(l) for l in open(p) if l.strip()] if os.path.exists(p) else []
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda:f.read(65536),b""): h.update(b)
    return h.hexdigest()
def write(domain,name,rows,meta):
    d=os.path.join(STORE,domain,"built"); os.makedirs(d,exist_ok=True)
    p=os.path.join(d,name+".jsonl")
    with open(p,"w") as o:
        for r in rows: o.write(json.dumps(r,ensure_ascii=False)+"\n")
    meta.update({"file":name+".jsonl","rows":len(rows),"sha256":sha(p),"written":DATE,"bytes":os.path.getsize(p)})
    open(p.replace(".jsonl",".meta.json"),"w").write(json.dumps(meta,indent=2,ensure_ascii=False)+"\n")
    print(f"WROTE {domain}/built/{name}.jsonl rows={len(rows)}")
def rm(domain,name):
    for ext in (".jsonl",".meta.json"):
        p=os.path.join(STORE,domain,"built",name+ext)
        if os.path.exists(p): os.remove(p); print("removed",os.path.basename(p))

# 1. advanced code (new)
r=load(os.path.join(FIN,"code_adv_final.jsonl"))
for x in r: x.pop("_exec",None)
write("code","qwen_advanced_code_execverified_v1",r,{
 "domain":"code","title":"Advanced secure code & architecture (web/async/crypto/validation), exec-verified",
 "source":"synthetic (advanced secure engineering prompts)","license":"synthetic/original",
 "generator":"qwen/qwen3-coder @ OpenRouter (Apache-2.0 weights)",
 "verifier":"docker --network none codeverify image (cryptography/fastapi/flask/pydantic/numpy/httpx): offline tests pass",
 "judge":"gemma4-judge >=4","note":"Featherless mimo was rate-limited; switched to user-sanctioned qwen3-coder."})

# 2. SPICE (new)
r=load(os.path.join(FIN,"spice_final.jsonl"))
for x in r: x.pop("_netlist",None)
write("pcb","qwen_spice_ngspice_verified_v1",r,{
 "domain":"pcb/spice","title":"Analog circuit netlists with analysis (ngspice-verified)",
 "source":"synthetic (SPICE)","license":"synthetic/original","generator":"qwen/qwen3-coder @ OpenRouter",
 "verifier":"ngspice -b runs clean with numeric output, no errors (micromamba userland, no sudo)",
 "judge":"gemma4-judge >=4"})

# 3. OpenSCAD (new)
r=load(os.path.join(FIN,"openscad_final.jsonl"))
for x in r: x.pop("_scad",None)
write("print3d","qwen_openscad_stl_watertight_v1",r,{
 "domain":"print3d","title":"Parametric OpenSCAD -> STL (render + watertight verified)",
 "source":"synthetic (OpenSCAD / 3D printing)","license":"synthetic/original","generator":"qwen/qwen3-coder @ OpenRouter",
 "verifier":"openscad container (--network none) render -> STL -> trimesh is_watertight & volume>0",
 "judge":"gemma4-judge >=4 (note: general judge is strict on CAD; render+watertight is the hard gate)"})

# 4. law_business v2 = v1 + v2 deduped
v1=load(os.path.join(STORE,"law_business","built","mimo_cap_litigator_quoteverified_v1.jsonl"))
v2=load(os.path.join(FIN,"law_business2_final.jsonl"))
seen={}; 
for x in v1+v2: seen[x["id"]]=x
lb=list(seen.values())
rm("law_business","mimo_cap_litigator_quoteverified_v1")
write("law_business","cap_litigator_quoteverified_v2",lb,{
 "domain":"law_business","title":"CAP litigator case analyses (quote-verified) - merged v1+v2",
 "source":"Caselaw Access Project (public domain opinions)","license":"Public Domain (opinions)",
 "generator":"xiaomi/mimo-v2.6-flash @ Featherless (reasoning off)","verifier":"quote-in-source >=2 verbatim passages",
 "judge":"gemma4-judge >=4","supersedes":"mimo_cap_litigator_quoteverified_v1","note":"Enhanced legal insight, not counsel."})

# 5. law_tax: split v2 into singles + pairs
tv=load(os.path.join(FIN,"law_tax_v2_final.jsonl"))
pairs=[x for x in tv if x.get("outcome")=="contrasting_pair"]
sing2=[x for x in tv if x.get("outcome")!="contrasting_pair"]
tv1=load(os.path.join(STORE,"law_tax","built","mimo_taxcourt_taxpayer_advocacy_v1.jsonl"))
seen={}
for x in tv1+sing2: seen[x["id"]]=x
allsing=list(seen.values())
wins=[x for x in allsing if x.get("outcome")=="taxpayer"]; loss=[x for x in allsing if x.get("outcome") in ("irs","split")]
# enforce 65-70% slant (target 0.68)
import math
if len(wins)/(len(wins)+len(loss))>0.70:
    loss_keep=loss; wins=wins[:int(len(loss)*0.70/0.30)]
elif len(wins)/(len(wins)+len(loss))<0.65:
    loss=loss[:int(len(wins)*0.32/0.68)]
sing=wins+loss; cs=Counter(x["outcome"] for x in sing)
rm("law_tax","mimo_taxcourt_taxpayer_advocacy_v1")
write("law_tax","taxcourt_taxpayer_advocacy_v2",sing,{
 "domain":"law_tax","title":"US Tax Court taxpayer-advocacy analyses (quote-verified) - merged v1+v2",
 "source":"US Tax Court opinions (andrew-mitchel, MIT)","license":"MIT/PD-opinion",
 "generator":"mimo-v2.6-flash@Featherless (v1) + deepseek-chat-v3.1@OpenRouter (v2)","verifier":"quote-in-source >=2 verbatim",
 "judge":"gemma4-judge >=4","outcome_mix":dict(cs),"taxpayer_win_pct":round(cs["taxpayer"]/len(sing),3),
 "supersedes":"mimo_taxcourt_taxpayer_advocacy_v1","note":"Taxpayer slant 65-70% wins; losses explain why. Not counsel."})
write("law_tax","taxcourt_contrasting_pairs_v1",pairs,{
 "domain":"law_tax","title":"Contrasting-outcome Tax Court pairs (same issue won vs lost)",
 "source":"US Tax Court opinions (andrew-mitchel, MIT)","license":"MIT/PD-opinion",
 "generator":"deepseek-chat-v3.1 @ OpenRouter","verifier":"quote-in-source: >=1 verbatim from each case",
 "judge":"gemma4-judge >=4","note":"Each row explains what made the winning side win - framing, evidence, setting."})
print("\nTAX singles mix:",dict(cs),"win%%=%.0f%%"%(100*cs["taxpayer"]/len(sing)),"| pairs:",len(pairs))
