#!/usr/bin/env python3
import json,re,sys,urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
inp,outp=sys.argv[1],sys.argv[2]
MIN=int(sys.argv[3]) if len(sys.argv)>3 else 4
import os as _o
JUDGE=_o.environ.get("JUDGE_URL","http://aorus.taild83ae3.ts.net:18077/v1/chat/completions")
RUBRIC=("You are grading one example for a supervised fine-tuning dataset. Rate the ASSISTANT RESPONSE for the "
"USER PROMPT on a 1-5 scale: 5=accurate, directly answers, well-structured, technically correct, no fabrication; "
"4=solid with minor issues; 3=partially useful; 2=weak/largely off or unsupported; 1=wrong, evasive, or empty. "
"Output ONLY the integer.")
rows=[json.loads(l) for l in open(inp)]
def score(r):
    m=r["messages"]; prompt=m[0]["content"]; resp=m[1]["content"]
    body={"model":"gemma4-judge","messages":[{"role":"user","content":RUBRIC+"\n\nUSER PROMPT:\n"+prompt[:2500]+"\n\nASSISTANT RESPONSE:\n"+resp[:4500]}],"max_tokens":8,"temperature":0.0}
    try:
        req=urllib.request.Request(JUDGE,data=json.dumps(body).encode(),headers={"Content-Type":"application/json"})
        with urllib.request.urlopen(req,timeout=120) as rr: d=json.load(rr)
        txt=d["choices"][0]["message"]["content"]
        mm=re.search(r"[1-5]",txt); return (r,int(mm.group(0)) if mm else 0)
    except Exception as e: return (r,-1)
keep=0;drop=0;errs=0;dist={}
with open(outp,"w") as o, ThreadPoolExecutor(max_workers=4) as ex:
    for f in as_completed([ex.submit(score,r) for r in rows]):
        r,s=f.result()
        if s<0: errs+=1; continue
        dist[s]=dist.get(s,0)+1
        if s>=MIN:
            r=dict(r); r["judge_score"]=s; o.write(json.dumps(r)+"\n"); keep+=1
        else: drop+=1
print(f"JUDGE {inp}: keep(>={MIN})={keep} drop={drop} err={errs} dist={dict(sorted(dist.items()))}")
