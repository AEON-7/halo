#!/usr/bin/env python3
import json,re,os
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP_USD=float(os.environ.get("CAP_USD","0.7"))
OBJ=[
"a parametric rounded box with a snap-fit lid (wall thickness, inner dims as parameters)",
"a hexagonal pen/pencil holder with a honeycomb wall pattern",
"a parametric gear (number of teeth, module) usable as a demo involute approximation",
"a cable clip that screws to a wall, parametric cable diameter",
"a wall-mounted phone dock with a charging-cable slot",
"a stackable drawer organizer bin, parametric width/depth/height",
"a parametric threaded bottle cap (simplified trapezoidal thread)",
"a desk cable grommet ring with a removable cap",
"a fan grille/guard with radial slots, parametric diameter",
"a parametric funnel with a configurable spout",
"a keycap-style cap with a cross stem, parametric height",
"a camera tripod quick-mount plate with a 1/4-inch hole",
"a parametric bracket (L-bracket) with countersunk mounting holes",
"a honeycomb coaster with a raised rim",
"a parametric spool holder arm for a 3D printer",
"a modular wall hook with a keyhole mount",
"a parametric dice (rounded cube) with recessed pips",
"a watering-can nozzle with a grid of holes",
"a parametric vase using a twisted linear_extrude profile",
"a SD-card holder tray with labeled slots",
"a parametric knob with a grip texture and a D-shaft hole",
"a hinged box lid using a print-in-place living hinge (simplified)",
"a parametric spacer/standoff with through hole",
"a cookie-cutter outline from a simple polygon, with a handle rim",
]*5
SYS=("You are a mechanical CAD engineer who writes clean, parametric OpenSCAD. For the OBJECT produce valid OpenSCAD "
"that renders to a watertight solid (use hull/minkowski/difference correctly; avoid non-manifold results; use $fn). "
"Reply in EXACTLY this template:\n<SCAD>\nthe full OpenSCAD source with parameters at top\n</SCAD>\n<ANSWER>\nmarkdown: "
"## Object, ## Parameters, ## OpenSCAD (fenced), ## How it works, ## Printing notes\n</ANSWER>")
def grab(tag,s):
    m=re.search(r"<"+tag+r">\s*(.*?)\s*</"+tag+r">",s,re.S); return m.group(1).strip() if m else ""
def work(i_o):
    i,o=i_o
    if or_client.spend()["usd"]>=CAP_USD: return None
    try: resp,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"OBJECT: "+o}],max_tokens=1500,temperature=0.3)
    except Exception: return {"ok":False}
    scad=grab("SCAD",resp); ans=grab("ANSWER",resp)
    scad=re.sub(r"^```[a-zA-Z]*\n","",scad.strip()); scad=re.sub(r"\n```$","",scad)
    if not scad or len(ans)<150: return {"ok":False}
    if scad.count("{")!=scad.count("}") or scad.count("(")!=scad.count(")"): return {"ok":False}
    if not re.search(r"\b(module|cube|cylinder|sphere|hull|difference|union|linear_extrude|polygon)\b",scad): return {"ok":False}
    user=("Write clean parametric OpenSCAD for "+o+" that renders to a watertight, printable solid. Give the parameters, "
          "the source, how it works, and printing notes.")
    return {"ok":True,"row":{"id":f"scad-{i}","messages":[{"role":"user","content":user},{"role":"assistant","content":ans}],
        "source":"synthetic (OpenSCAD / 3D printing)","generator":os.environ.get("OR_MODEL","?")+"@openrouter",
        "verified_by":"pending: openscad container render -> trimesh watertight","domain":"print3d","object":o,"_scad":scad}}
np=nf=0
with open("openscad_candidates.jsonl","w") as o, ThreadPoolExecutor(max_workers=4) as ex:
    for f in as_completed([ex.submit(work,(i,ob)) for i,ob in enumerate(OBJ)]):
        d=f.result()
        if d is None: continue
        if d.get("ok"): o.write(json.dumps(d["row"])+"\n"); o.flush(); np+=1
        else: nf+=1
        if (np+nf)%20==0: print(f"openscad pass={np} fail={nf} spend=$%.3f"%or_client.spend()["usd"],flush=True)
        if np>=90: break
print(f"OPENSCAD DONE pass={np} fail={nf} spend=$%.4f"%or_client.spend()["usd"])
