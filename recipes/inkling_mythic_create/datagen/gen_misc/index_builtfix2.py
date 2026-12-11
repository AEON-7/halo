#!/usr/bin/env python3
import os,json,glob,re
HOME=os.path.expanduser("~"); STORE=os.path.join(HOME,"halo_data","store")
IDX=os.path.join(STORE,"INDEX_t339u.md")
seen={}
# meta.json (new slices) + manifest.json (earlier slices)
for mp in glob.glob(os.path.join(STORE,"*","built","*.meta.json"))+glob.glob(os.path.join(STORE,"*","manifests","*.manifest.json")):
    m=json.load(open(mp))
    name=m.get("dataset") or os.path.basename(mp).replace(".meta.json","")
    if name in seen: continue
    seen[name]=(name,m.get("domain","?"),m.get("rows","?"),
        m.get("judge_pass") or m.get("pass_rate") or "-",
        (m.get("verifier","-"))[:70],m.get("judge","-"))
rows=sorted(seen.values(), key=lambda r:(str(r[1]),str(r[0])))
tbl=["| dataset | domain | rows | pass/judge | verifier | judge |","|---|---|---|---|---|---|"]
for r in rows: tbl.append("| "+" | ".join(str(x) for x in r)+" |")
tbl="\n".join(tbl)
txt=open(IDX).read()
sec="## Built & verified slices (NEW this session)\n\n"+tbl+"\n"
txt=re.sub(r"## Built & verified slices.*?(?=\n## )", sec+"\n", txt, flags=re.S)
open(IDX,"w").write(txt)
print("INDEX built-slices table now has",len(rows),"slices:")
for r in rows: print("  -",r[0],"|",r[1],"|",r[2],"rows | pass",r[3])
