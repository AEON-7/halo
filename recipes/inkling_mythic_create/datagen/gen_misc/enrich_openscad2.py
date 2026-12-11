#!/usr/bin/env python3
import json,re,os
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP_USD=float(os.environ.get("CAP_USD","0.8"))
OUT="openscad_enriched2.jsonl"
cand={json.loads(l)["id"]:json.loads(l) for l in open("openscad_candidates.jsonl")}
ver=[json.loads(l) for l in open("openscad_ver.jsonl")]   # 77 render-verified ids
done=set()
if os.path.exists(OUT):
    for l in open(OUT):
        try: done.add(json.loads(l)["id"])
        except: pass
todo=[v for v in ver if v["id"] not in done]
print(f"verified={len(ver)} already_done={len(done)} todo={len(todo)}",flush=True)
SYS=("You are a mechanical CAD engineer and technical writer. Given a VERIFIED-watertight OpenSCAD design, write a "
"thorough markdown explanation (NO code): ## Object, ## Parameters (name - purpose - typical value), ## How the "
"geometry is built, ## Why it stays manifold/watertight, ## Printing guidance (orientation, supports, layer height, "
"infill, tolerances), ## Variations. Be concrete and practical. Do NOT include any code block; the code is appended "
"separately.")
import threading
lock=threading.Lock()
f=open(OUT,"a")
def work(v):
    if or_client.spend()["usd"]>=CAP_USD: return "budget"
    c=cand.get(v["id"]); 
    if not c or not c.get("_scad"): return "noscad"
    scad=c["_scad"]; obj=c.get("object","this part")
    try:
        prose,_=or_client.chat([{"role":"system","content":SYS},
            {"role":"user","content":"OBJECT: "+obj+"\n\nVERIFIED OPENSCAD:\n```scad\n"+scad+"\n```"}],
            max_tokens=1300,temperature=0.3)
    except Exception as e: return "err"
    if len(prose)<200: return "short"
    answer=prose.strip()+"\n\n```scad\n"+scad+"\n```"
    row={"id":v["id"],"messages":[c["messages"][0],{"role":"assistant","content":answer}],
         "source":"synthetic (OpenSCAD / 3D printing)","generator":"qwen/qwen3-coder@openrouter",
         "verified_by":"openscad container render -> STL -> trimesh is_watertight, volume>0",
         "stl_volume_mm3":v.get("stl_volume_mm3"),"domain":"print3d","object":obj,"answer_enriched":True}
    with lock:
        f.write(json.dumps(row)+"\n"); f.flush()
    return "ok"
from collections import Counter
res=Counter()
with ThreadPoolExecutor(max_workers=4) as ex:
    for fu in as_completed([ex.submit(work,v) for v in todo]): res[fu.result()]+=1
f.close()
print("enrich2 results:",dict(res),"spend=$%.4f"%or_client.spend()["usd"], "total_out="+str(sum(1 for _ in open(OUT))))
