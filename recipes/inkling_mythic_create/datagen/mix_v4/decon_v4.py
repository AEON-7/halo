#!/usr/bin/env python3
"""Decontaminate final_v4 training vs rebuilt holdouts (eval_v4 + eval_holdout_v3), BOTH ways.
Methods: 13-gram verbatim overlap (boilerplate-suppressed), number-masked prompt skeleton (exact),
MinHash near-dup (signature agreement >=0.8 ~ Jaccard), entity/canonical-SMILES overlap, plus public
benchmarks (mmlu_pro, ifeval) vs training. Reports per-method collision counts; target ~0."""
import json, re, os, glob, collections, hashlib, random, time
MV4='/workspace/halo/mix_v4'; t0=time.time()
def log(*a): print('[%5.0fs]'%(time.time()-t0),*a,flush=True)
TRAIN=[('sft_p1',f'{MV4}/final_v4/phase1_le8k_v4.jsonl'),('sft_p2',f'{MV4}/final_v4/phase2_mix_v4.jsonl'),
       ('sft_p3',f'{MV4}/final_v4/phase3_le32k_v4.jsonl'),('smpo',f'{MV4}/final_v4/pairs_train_v4.jsonl'),
       ('grpo',f'{MV4}/final_v4/prompts_train_v4.jsonl')]
HOLD=[('eval_v4',p) for p in sorted(glob.glob(f'{MV4}/eval_v4/*_v4.jsonl'))]+[('eval_v3',p) for p in sorted(glob.glob(f'{MV4}/eval_holdout_v3/*_holdout.jsonl'))]
WORD=re.compile(r'[a-z0-9]+'); N=13
def astext(t):
    if t is None: return ''
    if isinstance(t,str): return t
    if isinstance(t,list): return ' '.join(astext(x) for x in t)
    if isinstance(t,dict): return astext(t.get('content') or t.get('text') or '')
    return str(t)
def words(t): return WORD.findall(astext(t).lower())
def grams(ws,n=N):
    return (hash(' '.join(ws[i:i+n])) for i in range(len(ws)-n+1))
def skeleton(t):
    s=re.sub(r'-?\d+\.?\d*(e-?\d+)?','#',astext(t).lower()); return hashlib.md5(' '.join(WORD.findall(s)).encode()).hexdigest()
def shingles(ws,k=5): return {hash(' '.join(ws[i:i+k])) for i in range(0,max(1,len(ws)-k+1))}
NH=48
rng=random.Random(1); PERMS=[(rng.randint(1,2**31-1),rng.randint(0,2**31-1)) for _ in range(NH)]
MOD=(1<<31)-1
def minhash(sh):
    if not sh: return tuple([0]*NH)
    return tuple(min(((a*(h&0x7fffffff)+b)%MOD) for h in sh) for a,b in PERMS)
SMI=re.compile(r'`([^`\s]{3,120})`'); OKSMI=re.compile(r'^[A-Za-z0-9@+\-\[\]()=#/\\%.]+$')
try:
    from rdkit import Chem; from rdkit import RDLogger; RDLogger.DisableLog('rdApp.*')
except Exception: Chem=None
def canon_smis(t):
    out=set()
    if not Chem: return out
    for s in SMI.findall(astext(t)):
        if not OKSMI.match(s) or not re.search(r'[cnosCNOS]',s): continue
        try:
            m=Chem.MolFromSmiles(s.replace('\\\\','\\'))
            if m and m.GetNumAtoms()>=4: out.add(Chem.MolToSmiles(m))
        except Exception: pass
    return out
def user_of(r):
    msgs=r.get('messages')
    if isinstance(msgs,list): return ' '.join(m.get('content') or '' for m in msgs if m.get('role')=='user')
    return astext(r.get('prompt'))
def full_of(r):
    msgs=r.get('messages')
    if isinstance(msgs,list): return ' '.join((m.get('content') or '')+' '+(m.get('reasoning_content') or '') for m in msgs)
    return astext(r.get('prompt'))+' '+astext(r.get('chosen'))+' '+astext(r.get('rejected'))

log('indexing train prompts...')
train_df=collections.Counter(); train_gset=set(); train_skel=set(); train_smi=set()
train_sig=[]; train_shset=[]   # signatures + shingle sets (exact jaccard)
ntrain=0
for tag,p in TRAIN:
    if not os.path.exists(p): continue
    for l in open(p):
        r=json.loads(l); ntrain+=1
        ut=user_of(r); ws=words(ut)
        gg=set(grams(ws))
        for g in gg: train_gset.add(g); train_df[g]+=1
        train_skel.add(skeleton(ut))
        _sh=shingles(ws); train_shset.append(frozenset(_sh)); train_sig.append(minhash(_sh))
        train_smi|=canon_smis(full_of(r))
        if ntrain%8000==0: log(' train',ntrain,'grams',len(train_gset),'smiles',len(train_smi))
BOILER={g for g,c in train_df.items() if c>=15}
# LSH over train signatures: band -> set of row idx (band=4 rows -> 12 bands)
BANDS=12; RPB=NH//BANDS
lsh=collections.defaultdict(list)
for idx,sig in enumerate(train_sig):
    for b in range(BANDS): lsh[(b,sig[b*RPB:(b+1)*RPB])].append(idx)
log('train rows',ntrain,'13-grams',len(train_gset),'boiler',len(BOILER),'skeletons',len(train_skel),'SMILES',len(train_smi))

def sig_sim(a,b): return sum(1 for x,y in zip(a,b) if x==y)/NH
rep=collections.defaultdict(collections.Counter); hits=[]
nhold=0
for tag,p in HOLD:
    for l in open(p):
        r=json.loads(l); nhold+=1; hid=r.get('id'); fam=r.get('family')
        up=astext(r.get('prompt')) or user_of(r); ws=words(up)
        shared=[g for g in set(grams(ws)) if g in train_gset and g not in BOILER]
        if len(shared)>=3: rep[tag]['ngram13']+=1; hits.append((tag,hid,fam,'ngram13',len(shared)))
        if skeleton(up) in train_skel: rep[tag]['skeleton']+=1; hits.append((tag,hid,fam,'skeleton',1))
        hsh=frozenset(shingles(ws)); sig=minhash(hsh); cand=set()
        for b in range(BANDS):
            cand.update(lsh.get((b,sig[b*RPB:(b+1)*RPB]),()))
        def _j(i):
            a=train_shset[i]; return len(hsh&a)/len(hsh|a) if (hsh or a) else 0.0
        best=max((_j(i) for i in cand),default=0.0)
        if best>=0.70: rep[tag]['nearjaccard70']+=1; hits.append((tag,hid,fam,'nearjaccard70',round(best,3)))
        hs=canon_smis(astext(r.get('prompt'))+' '+astext(r.get('gold'))+' '+astext(r.get('hidden_tests')))
        inter=hs&train_smi
        if inter: rep[tag]['smiles']+=1; hits.append((tag,hid,fam,'smiles',sorted(inter)[:3]))
log('holdout items',nhold)
# public benchmarks vs train (contamination of TRAIN by public test sets)
bench={}
mq=f'{MV4}/mmlu_pro_questions.jsonl'   # extracted from decon_corpora/mmlu_pro/test.parquet
if os.path.exists(mq):
    bq=bh=0
    for l in open(mq):
        ws=words(json.loads(l)['q']); bq+=1
        if len([g for g in set(grams(ws)) if g in train_gset and g not in BOILER])>=5: bh+=1
    bench['mmlu_pro']=dict(n=bq,train_collisions=bh)
ife=f'/workspace/halo/mix_v3_mathphys/decon_corpora/ifeval/ifeval_input_data.jsonl'
if os.path.exists(ife):
    bq=bh=0
    for l in open(ife):
        ws=words(json.loads(l)['prompt']); bq+=1
        if len([g for g in set(grams(ws)) if g in train_gset and g not in BOILER])>=5: bh+=1
    bench['ifeval']=dict(n=bq,train_collisions=bh)
out=dict(train_rows=ntrain,holdout_items=nhold,
         methods=['ngram13(>=3 non-boiler shared 13-gram windows, prompt)','skeleton(number-masked prompt, exact md5)','nearjaccard70(EXACT 5-shingle Jaccard>=0.70 via LSH candidates)','smiles(canonical SMILES overlap, prompt+gold vs all train text)'],
         per_holdout_set={k:dict(v) for k,v in rep.items()},
         total_holdout_collisions={m:sum(rep[s][m] for s in rep) for m in ['ngram13','skeleton','nearjaccard70','smiles']},
         public_benchmarks_vs_train=bench, sample_hits=hits[:60])
json.dump(out,open(f'{MV4}/decon_v4.json','w'),indent=1)
log('DONE'); print(json.dumps(out['total_holdout_collisions'],indent=1))
print('per set:',json.dumps(out['per_holdout_set'])); print('benchmarks:',json.dumps(bench))
print('nhits',len(hits));
for h in hits[:30]: print(h)
