#!/usr/bin/env python3
"""Apply the IF-59 audit fixes to final_v2 + post_sft data. Reads originals read-only, writes mix_v4/base_v2fixed/."""
import json, re, collections, sys
A='/workspace/halo/mix_audit/ids'; V2='/workspace/halo/mix_v2_build/final_v2'; POST='/workspace/halo/post_sft'; OUT='/workspace/halo/mix_v4/base_v2fixed'
from tokenizers import Tokenizer
TOK=Tokenizer.from_file('/workspace/halo/audit/tok/tokenizer.json'); nt=lambda s: len(TOK.encode(s).ids)
ids=lambda n: set(json.load(open(f'{A}/{n}.json'))['ids'])
DROP={k:ids(k) for k in ['M1_pd_minor_courtship','C2_phys_sim_templated','C3a_rsn_think_loops','C3b_rsn_overthink','C4_templated_families_downsample',
      'C5_pd_dialogue_roleplay','C5b_pd_excerpt_truncated','C6_spice_format_instruction_ignored','C7_genlaw_ungrounded_quotes','C8_codex_fails_own_tests','C9_mmlu_pro_verbatim_sft']}
REWRITE=ids('C1a_tc_prose_fenced_toolcalls')|ids('C1b_tca_fenced_toolcall_turns')
alldrop=set().union(*DROP.values())
JB=re.compile(r"```(?:json)?\s*\n(.*?)```",re.S)
def is_call(o):
    if isinstance(o,dict): return 'name' in o and ('arguments' in o or 'parameters' in o)
    return isinstance(o,list) and len(o)>0 and all(isinstance(x,dict) and 'name' in x and 'arguments' in x for x in o)
def bare(content):
    """fenced tool call (+ optional prose) -> bare pretty JSON. Returns None if not a single tool-call block."""
    bl=JB.findall(content)
    if len(bl)!=1: return None
    try: o=json.loads(bl[0])
    except Exception: return None
    if not is_call(o): return None
    return json.dumps(o,indent=2,ensure_ascii=False)
meta={}
for l in open(f'{V2}/meta.jsonl'):
    m=json.loads(l); meta[m['id']]=m
st=collections.Counter(); newmeta={}
def fix_row(r):
    if r['id'] in alldrop: return None
    m=dict(meta[r['id']])
    if m['family'].startswith('PD') and not m.get('generator'): m['generator']='none (public-domain source text)'
    if r['id'] in REWRITE:
        delta=0; ch=0; msgs=[]
        for x in r['messages']:
            if x['role']=='assistant' and '```' in x['content']:
                b=bare(x['content'])
                if b is not None:
                    delta+=nt(b)-nt(x['content']); x=dict(x,content=b); ch+=1
            msgs.append(x)
        if ch==0: st['rewrite_nochange']+=1
        if any(x['role']=='assistant' and JB.search(x['content']) and bare(x['content']) is None and is_toolish(x['content']) for x in msgs):
            st['rewrite_unparseable_drop']+=1; return None
        r=dict(r,messages=msgs); st['rewritten_rows']+=1; st['rewritten_turns']+=ch
        m['n_tokens']=int(m['n_tokens'])+delta; m['n_trained']=int(m['n_trained'])+delta; m['fix']='C1_bare_json_toolcalls'
    newmeta[r['id']]=m
    return r
def is_toolish(c):
    for b in JB.findall(c):
        if '"name"' in b and '"arguments"' in b: return True
    return False
for fn in ['phase1_le8k.jsonl','phase2_8k_16k.jsonl']:
    n_in=n_out=0
    with open(f'{OUT}/{fn.replace(".jsonl","_v4base.jsonl")}','w') as f:
        for l in open(f'{V2}/{fn}'):
            r=json.loads(l); n_in+=1; r2=fix_row(r)
            if r2 is None: continue
            n_out+=1; f.write(json.dumps(r2,ensure_ascii=False)+'\n')
    st[f'{fn}_in']=n_in; st[f'{fn}_out']=n_out
with open(f'{OUT}/meta_v4base.jsonl','w') as f:
    for m in newmeta.values(): f.write(json.dumps(m,ensure_ascii=False)+'\n')
# ---- SMPO ----
c9s=ids('C9_mmlu_pro_verbatim_smpo'); c9g=ids('C9_mmlu_pro_verbatim_grpo')
txt=lambda side: side if isinstance(side,str) else side[-1]['content']
ps=collections.Counter(); pairs=[]
for l in open(f'{POST}/stageA/data/pairs_train.clean.jsonl'):
    p=json.loads(l)
    if p['id'] in c9s or p['src_id'] in (DROP['M1_pd_minor_courtship']): ps['drop_c9_or_m1']+=1; continue
    if p['src_id'] in alldrop: ps['drop_src_dropped']+=1; continue
    if p['kind']=='json':
        c=txt(p['chosen']); rj=txt(p['rejected'])
        try: json.loads(c); ok_c=True
        except Exception: ok_c=False
        if not ok_c:
            b=bare(c)
            if b is None: ps['drop_json_chosen_unparseable']+=1; continue
            p['chosen']=[dict(p['chosen'][-1],content=b)]; ps['json_chosen_fixed']+=1
        if '```' not in rj:
            # make the rejected the fenced form, consistently
            p['rejected']=[dict(p['rejected'][-1],content='```json\n'+txt(p['chosen']).strip()+'\n```')]; ps['json_rejected_set_fenced']+=1
        ps['json_kept']+=1
    elif p['src_id'] in REWRITE:
        for side in ('chosen','rejected'):
            s=p[side]; new=[]
            for x in s:
                b=bare(x['content']) if '```' in x['content'] else None
                new.append(dict(x,content=b) if b else x)
            p[side]=new
        ps['nonjson_on_toolrows_rewritten']+=1
    pairs.append(p)
with open(f'{OUT}/pairs_train_v4base.jsonl','w') as f:
    for p in pairs: f.write(json.dumps(p,ensure_ascii=False)+'\n')
ps['out']=len(pairs)
# ---- GRPO ----
gs=collections.Counter(); prompts=[]
for l in open(f'{POST}/stageB/data/prompts_train.clean.jsonl'):
    g=json.loads(l); src=g['id'].split(':',1)[1]
    if g['id'] in c9g: gs['drop_c9']+=1; continue
    if src in alldrop: gs['drop_src_dropped_'+g['family']]+=1; continue
    prompts.append(g)
with open(f'{OUT}/prompts_train_v4base.jsonl','w') as f:
    for g in prompts: f.write(json.dumps(g,ensure_ascii=False)+'\n')
gs['out']=len(prompts)
rep=dict(sft=dict(st),drops={k:len(v) for k,v in DROP.items()},union_drop=len(alldrop),rewrite_targets=len(REWRITE),smpo=dict(ps),grpo=dict(gs))
json.dump(rep,open(f'{OUT}/FIX_REPORT.json','w'),indent=1); print(json.dumps(rep,indent=1))
