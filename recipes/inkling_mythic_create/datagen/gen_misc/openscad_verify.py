#!/usr/bin/env python3
import json,sys,os,subprocess,tempfile
HOME=os.path.expanduser("~")
sys.path.insert(0,HOME+"/halo_dl_venv/lib/python3.12/site-packages")
try: import trimesh
except Exception:
    import glob
    for p in glob.glob(HOME+"/halo_dl_venv/lib/*/site-packages"): sys.path.insert(0,p)
    import trimesh
inp,outp=sys.argv[1],sys.argv[2]
rows=[json.loads(l) for l in open(inp)]
ok=bad=0
with open(outp,"w") as o:
    for r in rows:
        scad=r.get("_scad")
        if not scad: bad+=1; continue
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d,"in.scad"),"w").write(scad)
            try:
                p=subprocess.run(["docker","run","--rm","--network","none","--memory","1g","-v",f"{d}:/w",
                    "openscad/openscad:latest","openscad","/w/in.scad","-o","/w/out.stl"],
                    capture_output=True,text=True,timeout=90)
            except Exception: bad+=1; continue
            stl=os.path.join(d,"out.stl")
            if p.returncode!=0 or not os.path.exists(stl) or os.path.getsize(stl)<200: bad+=1; continue
            try:
                m=trimesh.load(stl)
                water=bool(getattr(m,"is_watertight",False)); vol=float(getattr(m,"volume",0) or 0)
            except Exception: bad+=1; continue
            if water and vol>0:
                r=dict(r); r.pop("_scad",None)
                r["verified_by"]="openscad container render -> STL -> trimesh is_watertight, volume>0"
                r["stl_volume_mm3"]=round(vol,2)
                o.write(json.dumps(r)+"\n"); ok+=1
            else: bad+=1
tot=ok+bad
print(f"OPENSCAD_VERIFY pass={ok} fail={bad} rate={ok/tot:.2%}" if tot else "no rows")
