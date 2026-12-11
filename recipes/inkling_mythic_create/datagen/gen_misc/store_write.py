#!/usr/bin/env python3
import json,os,hashlib,datetime,glob
from collections import Counter
HOME=os.path.expanduser("~"); STORE=os.path.join(HOME,"halo_data","store"); FIN=os.path.join(HOME,"halo_fin")
DATE=datetime.date.today().isoformat()
def load(p): return [json.loads(l) for l in open(p) if l.strip()]
def sha(p):
    h=hashlib.sha256();
    with open(p,"rb") as f:
        for b in iter(lambda:f.read(65536),b""): h.update(b)
    return h.hexdigest()
def freshname(domain,base):
    d=os.path.join(STORE,domain,"built"); os.makedirs(d,exist_ok=True)
    for v in range(1,20):
        p=os.path.join(d,f"{base}_v{v}.jsonl")
        if not os.path.exists(p): return p
    raise RuntimeError("too many versions")
def write_slice(domain,base,rows,meta):
    p=freshname(domain,base)
    with open(p,"w") as o:
        for r in rows: o.write(json.dumps(r,ensure_ascii=False)+"\n")  # NO minify, pretty-safe one-row-per-line
    meta.update({"file":os.path.basename(p),"rows":len(rows),"sha256":sha(p),"written":DATE,"bytes":os.path.getsize(p)})
    mp=p.replace(".jsonl",".meta.json")
    open(mp,"w").write(json.dumps(meta,indent=2,ensure_ascii=False)+"\n")
    print(f"WROTE {domain}/built/{os.path.basename(p)}  rows={len(rows)}")
    return p,meta

out=[]
# code
r=load(os.path.join(FIN,"code_final.jsonl"))
out.append(write_slice("code","mimo_secure_code_execverified",r,{
 "domain":"code","title":"Advanced secure stdlib Python with tests",
 "source":"synthetic (secure engineering prompts)","license":"synthetic/original",
 "generator":"xiaomi/mimo-v2.6-flash @ Featherless (reasoning off)",
 "verifier":"docker --network none python:3.12-slim: self-tests pass","judge":"gemma4-judge >=4","judge_pass":"36/36"}))
# law_business
r=load(os.path.join(FIN,"law_business_final.jsonl"))
out.append(write_slice("law_business","mimo_cap_litigator_quoteverified",r,{
 "domain":"law_business","title":"CAP litigator case analyses (quote-verified)",
 "source":"Caselaw Access Project (public domain opinions)","license":"Public Domain (opinions)",
 "generator":"xiaomi/mimo-v2.6-flash @ Featherless (reasoning off)",
 "verifier":"quote-in-source >=2 verbatim passages","judge":"gemma4-judge >=4","judge_pass":"134/140",
 "note":"Enhanced legal insight, not legal counsel."}))
# law_tax with win-ratio enforcement
r=load(os.path.join(FIN,"law_tax_final.jsonl"))
c=Counter(x["outcome"] for x in r); tot=len(r); winpct=c["taxpayer"]/tot
wins=[x for x in r if x["outcome"]=="taxpayer"]; losses=[x for x in r if x["outcome"]!="taxpayer"]
# target 65-70%: if drifted, subsample
if winpct>0.70:
    keepw=int(len(losses)*0.70/0.30); wins=wins[:keepw]
elif winpct<0.65:
    keepl=int(len(wins)*0.32/0.68); losses=losses[:keepl]
r2=wins+losses; c2=Counter(x["outcome"] for x in r2)
out.append(write_slice("law_tax","mimo_taxcourt_taxpayer_advocacy",r2,{
 "domain":"law_tax","title":"US Tax Court taxpayer-advocacy analyses (quote-verified)",
 "source":"US Tax Court opinions (andrew-mitchel, MIT-licensed collection; opinions are public domain)",
 "license":"MIT (collection) / Public Domain (opinions)",
 "generator":"xiaomi/mimo-v2.6-flash @ Featherless (reasoning off)",
 "verifier":"quote-in-source >=2 verbatim passages","judge":"gemma4-judge >=4",
 "outcome_mix":dict(c2),"taxpayer_win_pct":round(c2["taxpayer"]/len(r2),3),
 "note":"Taxpayer-advocacy slant ~65-70% wins; losses explain why they failed. Enhanced legal insight, not counsel."}))
# cyber
r=load(os.path.join(FIN,"cyber_final.jsonl"))
out.append(write_slice("cyber_defense","mimo_detection_regex_tested",r,{
 "domain":"cyber_defense","title":"Blue-team detection regex playbooks (test-verified)",
 "source":"synthetic (detection engineering prompts)","license":"synthetic/original",
 "generator":"xiaomi/mimo-v2.6-flash @ Featherless (reasoning off)",
 "verifier":"python re compiles + matches all positives + matches no negatives (with 1 self-repair round)",
 "judge":"gemma4-judge >=4","judge_pass":"28/29"}))
print("\n=== TAX OUTCOME MIX ===", dict(c2), "win%%=%.0f%%"%(100*c2["taxpayer"]/len(r2)))
total=sum(m[1]["rows"] for m in out)
print("TOTAL_NEW_ROWS",total)
