import json,os
HOME=os.path.expanduser("~"); S=os.path.join(HOME,"halo_data","store")
paths=["code/built/qwen_advanced_code_execverified_v1","pcb/built/qwen_spice_ngspice_verified_v1",
"print3d/built/qwen_openscad_stl_watertight_v1","law_business/built/cap_litigator_quoteverified_v2",
"law_tax/built/taxcourt_taxpayer_advocacy_v2","law_tax/built/taxcourt_contrasting_pairs_v2"]
for p in paths:
    fp=os.path.join(S,p+".jsonl"); rows=[json.loads(l) for l in open(fp)]
    avg=sum(len(r["messages"][1]["content"]) for r in rows)//len(rows)
    print(f"{p}: {len(rows)} rows OK, avg_ans {avg} chars")
print("addendum present:", os.path.exists(os.path.join(S,"SESSION_ADDENDUM_t339u_round2.md")))
