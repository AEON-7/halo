#!/usr/bin/env python3
"""Build final_v4 (deterministic, seed 42). Inputs:
  base_v2fixed/*_v4base (C1 bare-json rewrite + all accepted SFT cuts M1,C2-C9 already applied; M2 twins NOT dropped -- holdouts rebuilt instead),
  mix_v4/v3_short (sft_all = ALL verified+deconned math/physics/sim rows folded in; smpo_pairs; grpo_prompts),
  mix_v3_mathphys/longform (LF_DOCQA capped ~150 most-diverse by distinct CPython module; other LF kept),
  post_sft stageA/B clean pairs/prompts (base) + v3 pairs/prompts.
Decisions (documented in BUILD_V4.json): PHYS_V cap REMOVED (parent asked to fold in all math/physics); M1 ids filtered from every SFT source defensively.
Writes bucket files, meta_v4.jsonl, BUILD_V4.json, SHA256SUMS, README_v4.md. Nothing uploaded/published."""
import json, os, random, hashlib, collections, re
MV4='/workspace/halo/mix_v4'; V2=f'{MV4}/base_v2fixed'; V3S=f'{MV4}/v3_short'
LF='/workspace/halo/mix_v3_mathphys/longform'; POST='/workspace/halo/post_sft'
OUT=os.environ.get('OUT', f'{MV4}/final_v4')
P1_MAX,P2_MAX,P3_MAX,P3F_MAX=8000,15900,32000,24000
DOCQA_CAP=150; SEED=42
def J(p): return [json.loads(l) for l in open(p)]
def W(name, rows):
    with open(f'{OUT}/{name}','w') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False)+'\n')
    return len(rows)
def main():
    os.makedirs(OUT, exist_ok=True); rng=random.Random(SEED)
    m1=json.load(open('/workspace/halo/mix_audit/ids/M1_pd_minor_courtship.json'))
    M1=set(m1['ids'] if isinstance(m1,dict) else m1)
    _c9=json.load(open(f'{MV4}/C9extra_mmlu_verbatim.json'))
    M1=M1|set(_c9['ids'])  # C9-extra: verbatim MMLU-Pro math questions found by decon
    # ---- meta (v2fixed covers both phases) ----
    v2meta={d['id']:int(float(d['n_tokens'])) for d in J(f'{V2}/meta_v4base.jsonl')}
    v2p1=[r for r in J(f'{V2}/phase1_le8k_v4base.jsonl') if r['id'] not in M1]
    v2p2=[r for r in J(f'{V2}/phase2_8k_16k_v4base.jsonl') if r['id'] not in M1]
    # ---- v3 short: ALL verified math/physics/sim (PHYS_V cap removed) ----
    m3={m['id']:m for m in J(f'{V3S}/meta_all.jsonl')}
    s3=[r for r in J(f'{V3S}/sft_all.jsonl') if r['id'] not in M1]
    # ---- long-form: cap LF_DOCQA to most-diverse by distinct source module ----
    lm={m['id']:m for m in J(f'{LF}/final/meta_longform.jsonl')}
    lf_all=[r for r in J(f'{LF}/final/sft_longform.jsonl') if r['id'] not in M1]
    def module_of(r):
        u=next((m['content'] for m in r['messages'] if m['role']=='user'),'')
        mm=re.search(r'`([\w/]+\.py)`', u); return mm.group(1) if mm else r['id']
    docqa=[r for r in lf_all if lm[r['id']]['family']=='LF_DOCQA']
    other_lf=[r for r in lf_all if lm[r['id']]['family']!='LF_DOCQA']
    # greedy: cover distinct modules first (round-robin), fill to DOCQA_CAP
    bym=collections.OrderedDict()
    for r in sorted(docqa, key=lambda r:r['id']): bym.setdefault(module_of(r),[]).append(r)
    order=sorted(bym, key=lambda k:(-len(bym[k]), k))  # diverse: one per module, modules by size
    picked=[]; i=0
    while len(picked)<min(DOCQA_CAP,len(docqa)):
        prog=False
        for k in order:
            if i<len(bym[k]): picked.append(bym[k][i]); prog=True
            if len(picked)>=DOCQA_CAP: break
        i+=1
        if not prog: break
    lf=picked+other_lf
    n=lambda r: int(float(lm[r['id']]['n_tokens']))
    lf_p1=[r for r in lf if n(r)<=P1_MAX]; lf_p2=[r for r in lf if P1_MAX<n(r)<=P2_MAX]
    lf_p3=[r for r in lf if P2_MAX<n(r)<=P3_MAX]; lf_p3f=[r for r in lf_p3 if n(r)<=P3F_MAX]; lf_over=[r for r in lf if n(r)>P3_MAX]
    # ---- buckets (full reproduce path) ----
    p1=v2p1+s3+lf_p1; rng.shuffle(p1)
    reg=rng.sample(v2p1,1500); v3rep=rng.sample(s3,min(200,len(s3)))
    p2=v2p2+lf_p2+reg+v3rep; rng.shuffle(p2)
    long_rep=rng.sample(v2p2+lf_p2,min(300,len(v2p2)+len(lf_p2))); short_rep=rng.sample(v2p1,300)
    p3=lf_p3+long_rep+short_rep; rng.shuffle(p3)
    p3f=lf_p3f+long_rep+short_rep; rng.shuffle(p3f)
    tu16=s3+lf_p1+lf_p2+rng.sample(v2p1,2000)+rng.sample(v2p2,min(200,len(v2p2))); rng.shuffle(tu16)
    smoke=sorted(lf_p3,key=n,reverse=True)[:16]
    counts={'phase1_le8k_v4.jsonl':W('phase1_le8k_v4.jsonl',p1),'phase2_mix_v4.jsonl':W('phase2_mix_v4.jsonl',p2),
            'phase3_le32k_v4.jsonl':W('phase3_le32k_v4.jsonl',p3),'phase3_le24k_v4.jsonl':W('phase3_le24k_v4.jsonl',p3f),
            'topup16_v4.jsonl':W('topup16_v4.jsonl',tu16),'smoke_p3_longest.jsonl':W('smoke_p3_longest.jsonl',smoke)}
    # ---- post-SFT data ----
    pairs=[p for p in J(f'{V2}/pairs_train_v4base.jsonl') if p.get('id') not in M1]+J(f'{V3S}/smpo_pairs.jsonl')
    g3=[g for g in J(f'{V3S}/grpo_prompts.jsonl') if not g.get('in_sft')]
    prompts=[p for p in J(f'{V2}/prompts_train_v4base.jsonl') if p.get('id') not in M1]+g3
    counts['pairs_train_v4.jsonl']=W('pairs_train_v4.jsonl',pairs); counts['prompts_train_v4.jsonl']=W('prompts_train_v4.jsonl',prompts)
    # ---- meta + token totals ----
    def tok(r):
        i=r['id']
        return (int(float(lm[i]['n_tokens'])) if i in lm else int(float(m3[i]['n_tokens'])) if i in m3 else v2meta.get(i,0))
    bucketof=lambda r:('p1' if n(r)<=P1_MAX else 'p2' if n(r)<=P2_MAX else 'p3' if n(r)<=P3_MAX else 'excluded_over32k')
    W('meta_v4.jsonl',[dict(m3[r['id']],bucket='p1') for r in s3]+[dict(lm[r['id']],bucket=bucketof(r)) for r in lf])
    tokens={k:sum(tok(r) for r in v) for k,v in [('phase1',p1),('phase2',p2),('phase3_32k',p3),('phase3_24k',p3f),('topup16',tu16)]}
    fam=collections.Counter(g['family'] for g in g3)
    v3fam=collections.Counter(m3[r['id']]['family'] for r in s3)
    rep=dict(counts=counts, tokens=tokens, v3_short_rows=len(s3), v3_short_families=dict(v3fam),
             phys_v_cap='REMOVED (fold in all verified math/physics/sim per parent)',
             v2fixed=dict(phase1=len(v2p1),phase2=len(v2p2)),
             longform=dict(docqa_total=len(docqa),docqa_kept=len(picked),docqa_distinct_modules=len(bym),
                           other_lf=len(other_lf),p1=len(lf_p1),p2=len(lf_p2),p3=len(lf_p3),p3_le24k=len(lf_p3f),excluded_over32k=len(lf_over)),
             pairs=len(pairs),prompts=len(prompts),grpo_v3_prompts=dict(fam),
             m1_filtered=len(M1), m1_plato=29, c9extra_mmlu=4,seed=SEED,bucket_limits=dict(p1=P1_MAX,p2=P2_MAX,p3=P3_MAX,p3_fallback=P3F_MAX))
    json.dump(rep,open(f'{OUT}/BUILD_V4.json','w'),indent=1)
    with open(f'{OUT}/SHA256SUMS','w') as f:
        for name in sorted(list(counts)+['meta_v4.jsonl']):
            f.write(hashlib.sha256(open(f'{OUT}/{name}','rb').read()).hexdigest()+'  '+name+'\n')
    print(json.dumps(rep,indent=1))
if __name__=='__main__': main()
