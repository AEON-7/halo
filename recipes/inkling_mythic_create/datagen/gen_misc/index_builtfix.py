#!/usr/bin/env python3
import os,json,glob,re
HOME=os.path.expanduser("~"); STORE=os.path.join(HOME,"halo_data","store")
IDX=os.path.join(STORE,"INDEX_t339u.md")
rows=[]
for mp in sorted(glob.glob(os.path.join(STORE,"*","built","*.meta.json"))):
    m=json.load(open(mp))
    name=os.path.basename(mp).replace(".meta.json","")
    rows.append((name,m.get("domain","?"),m.get("rows","?"),
        m.get("judge_pass") or m.get("pass_rate") or "-",
        (m.get("verifier","-"))[:70],m.get("judge","-")))
tbl=["| dataset | domain | rows | pass/judge | verifier | judge |","|---|---|---|---|---|---|"]
for r in rows: tbl.append("| "+" | ".join(str(x) for x in r)+" |")
tbl="\n".join(tbl)
txt=open(IDX).read()
sec="## Built & verified slices (NEW this session)\n\n"+tbl+"\n"
# replace from that header up to the next "## "
txt=re.sub(r"## Built & verified slices.*?(?=\n## )", sec+"\n", txt, flags=re.S)
open(IDX,"w").write(txt)
print("INDEX built-slices table now has",len(rows),"slices:")
for r in rows: print("  -",r[0],r[1],r[2],"rows")
