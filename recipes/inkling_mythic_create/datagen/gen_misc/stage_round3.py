#!/usr/bin/env python3
# Stage round-3 verified+judged slices into a box store (Spark SSH is down this session), with manifests + index.
import json,os,hashlib,glob,time
STAGE="/workspace/halo/round3_staged"
os.makedirs(STAGE,exist_ok=True)
# (final_file, slice_name, domain, verified_by, source, generator)
SLICES=[
("tooljson_final.jsonl","toolcall_json_schema_validated_v1","code","jsonschema Draft2020-12 validate + judge>=4","synthetic (tool-call JSON)","qwen/qwen3-coder"),
("bash_final.jsonl","bash_shellcheck_clean_v1","code","shellcheck -S warning + bash -n + judge>=4","synthetic (bash scripting)","qwen/qwen3-coder"),
("js_final.jsonl","javascript_node_execverified_v1","code","node --permission sandbox tests pass + judge>=4","synthetic (JavaScript/Node)","qwen/qwen3-coder"),
("code_py2_final.jsonl","advanced_python_execverified_v2","code","bwrap exec sandbox (no net) tests pass + judge>=4","synthetic (advanced secure engineering)","qwen/qwen3-coder"),
("code_py3_final.jsonl","advanced_python_execverified_v3","code","bwrap exec sandbox (no net) tests pass + judge>=4","synthetic (advanced/refactor/tradeoff)","deepseek/deepseek-chat-v3.1"),
("py4_final.jsonl","advanced_python_execverified_v4","code","bwrap exec sandbox (no net) tests pass + judge>=4","synthetic (advanced algorithms)","deepseek/deepseek-chat-v3.1"),
("go_final.jsonl","go_execverified_v1","code","go run in bwrap sandbox (no net) compiles+passes + judge>=4","synthetic (Go)","deepseek/deepseek-chat-v3.1"),
("go2_final.jsonl","go_execverified_v2","code","go run in bwrap sandbox (no net) compiles+passes + judge>=4","synthetic (Go)","deepseek/deepseek-chat-v3.1"),
("cyber_v2_final.jsonl","cyber_defense_playbooks_v2","cyber_defense","sigma:yaml-structure / logparse:regex pos-neg / harden:structure+>=3 consequence notes + judge>=4","synthetic (Sigma / log parsing / hardening)","deepseek + qwen3-coder"),
("go3_final.jsonl","go_execverified_v3","code","go run in bwrap sandbox (no net) compiles+passes + judge>=4","synthetic (Go)","deepseek/deepseek-chat-v3.1"),
("arch_final.jsonl","architecture_decisions_v1","code","judge gate >=4 (design-reasoning row)","synthetic (architecture decision)","deepseek/deepseek-chat-v3.1"),
("tooljson2_final.jsonl","toolcall_json_schema_validated_v2","code","jsonschema Draft2020-12 validate + judge>=4","synthetic (tool-call JSON)","qwen/qwen3-coder"),
]
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda:f.read(65536),b""): h.update(b)
    return h.hexdigest()
idx=[]; total=0
for fn,name,dom,vb,src,gen in SLICES:
    if not os.path.exists(fn):
        print("MISSING",fn); continue
    rows=[json.loads(l) for l in open(fn) if l.strip()]
    n=len(rows)
    if n==0:
        print("EMPTY",fn); continue
    ddir=os.path.join(STAGE,dom); os.makedirs(ddir,exist_ok=True)
    outp=os.path.join(ddir,name+".jsonl")
    with open(outp,"w") as o:
        for r in rows: o.write(json.dumps(r)+"\n")
    sub={}
    for r in rows: sub[r.get("subdomain","-")]=sub.get(r.get("subdomain","-"),0)+1
    man={"slice":name,"domain":dom,"rows":n,"license":"generated/synthetic (no third-party text)","source":src,
         "generator":gen,"verified_by":vb,"subdomain_counts":sub,"sha256":sha(outp),
         "created":time.strftime("%Y-%m-%d %H:%M %Z"),"round":"t339u-round3","store_target":"DGX Spark ~/halo_data/store (pending SSH reconnect)"}
    json.dump(man,open(os.path.join(ddir,name+".manifest.json"),"w"),indent=2)
    idx.append(man); total+=n
    print(f"{name}: {n} rows -> {outp}")
json.dump({"round":"t339u-round3","total_rows":total,"slices":idx,"note":"Staged on box; Spark SSH unreachable this session (box key not authorized on Aorus jump). Ready to rsync to ~/halo_data/store when connectivity returns. Judge: gemma4-judge via tailscale, gate>=4."},
          open(os.path.join(STAGE,"ROUND3_INDEX.json"),"w"),indent=2)
print("TOTAL staged:",total)
