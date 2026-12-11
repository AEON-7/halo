#!/usr/bin/env python3
import json,re,os
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP_USD=float(os.environ.get("CAP_USD","0.6"))
rows=[json.loads(l) for l in open("openscad_ver.jsonl")]
def code_of(ans):
    m=re.search(r"```(?:scad|openscad)?\s*(.*?)```",ans,re.S)
    return m.group(1).strip() if m else ""
SYS=("You are a mechanical CAD engineer and technical writer. You are given an OpenSCAD design that has ALREADY been "
"rendered and verified watertight. Rewrite the answer into a thorough, well-structured response. You MUST include the "
"OpenSCAD source EXACTLY as given, unchanged, in a ```scad fenced block. Add: ## Object, ## Parameters (table: name - "
"purpose - typical value), ## How the geometry is built, ## Why it is watertight/manifold, ## Printing guidance "
"(orientation, supports, layer height, infill, tolerances), ## Variations. Be precise and practical.")
def work(r):
    if or_client.spend()["usd"]>=CAP_USD: return r  # budget guard: keep original
    code=code_of(r["messages"][1]["content"])
    if not code: return r
    obj=r.get("object","this part")
    try:
        resp,_=or_client.chat([{"role":"system","content":SYS},
            {"role":"user","content":"OBJECT: "+obj+"\n\nVERIFIED OPENSCAD (keep verbatim):\n```scad\n"+code+"\n```"}],
            max_tokens=1500,temperature=0.3)
    except Exception: return r
    # ensure the code survived verbatim; if not, re-inject
    if code[:60] not in resp:
        resp=resp.rstrip()+"\n\n```scad\n"+code+"\n```"
    r=dict(r); r["messages"]=[r["messages"][0],{"role":"assistant","content":resp}]; r["answer_enriched"]=True
    return r
out=[]
with ThreadPoolExecutor(max_workers=4) as ex:
    for f in as_completed([ex.submit(work,r) for r in rows]): out.append(f.result())
open("openscad_enriched.jsonl","w").write("\n".join(json.dumps(r) for r in out)+"\n")
print("enriched",sum(1 for r in out if r.get("answer_enriched")),"of",len(out),"spend=$%.4f"%or_client.spend()["usd"])
