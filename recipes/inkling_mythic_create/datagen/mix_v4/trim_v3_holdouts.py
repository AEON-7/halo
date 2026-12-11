#!/usr/bin/env python3
"""One-shot: exact-Jaccard trim of the carried-over v3 holdouts (math_v, phys_v, phys_sim_v) against ALL final_v4
training prompts. Drops any holdout item whose exact max Jaccard (5-word shingles) vs any train prompt >= 0.70.
Uses LSH to gather candidates then computes EXACT Jaccard. Writes trimmed files in place in eval_holdout_v3/."""
import json, re, os, glob, collections, random, time
MV4='/workspace/halo/mix_v4'; t0=time.time()
def log(*a): print('[%5.0fs]'%(time.time()-t0),*a,flush=True)
TRAIN=[f'{MV4}/final_v4/phase1_le8k_v4.jsonl',f'{MV4}/final_v4/phase2_mix_v4.jsonl',f'{MV4}/final_v4/phase3_le32k_v4.jsonl',
       f'{MV4}/final_v4/pairs_train_v4.jsonl',f'{MV4}/final_v4/prompts_train_v4.jsonl']
WORD=re.compile(r'[a-z0-9]+'); THRESH=0.70; NH=48; BANDS=12; RPB=NH//BANDS
rng=random.Random(1); PERMS=[(rng.randint(1,2**31-1),rng.randint(0,2**31-1)) for _ in range(NH)]; MOD=(1<<31)-1
def astext(t):
    if t is None: return ''
    if isinstance(t,str): return t
    if isinstance(t,list): return ' '.join(astext(x) for x in t)
    if isinstance(t,dict): return astext(t.get('content') or t.get('text') or '')
    return str(t)
def words(t): return WORD.findall(astext(t).lower())
def shingles(ws,k=5): return frozenset(hash(' '.join(ws[i:i+k])) for i in range(0,max(1,len(ws)-k+1)))
def minhash(sh): return tuple(min(((a*(h&0x7fffffff)+b)%MOD) for h in sh) for a,b in PERMS) if sh else tuple([0]*NH)
def user_of(r):
    m=r.get('messages')
    if isinstance(m,list): return ' '.join(x.get('content') or '' for x in m if x.get('role')=='user')
    return astext(r.get('prompt'))
log('loading train shingles...')
train_sh=[]; lsh=collections.defaultdict(list); n=0
for p in TRAIN:
    for l in open(p):
        r=json.loads(l); sh=shingles(words(user_of(r))); idx=len(train_sh); train_sh.append(sh); n+=1
        sig=minhash(sh)
        for b in range(BANDS): lsh[(b,sig[b*RPB:(b+1)*RPB])].append(idx)
        if n%10000==0: log(' ',n)
log('train',n)
def jacc(a,b): return len(a&b)/len(a|b) if (a or b) else 0.0
for f in ['math_v_holdout.jsonl','phys_v_holdout.jsonl','phys_sim_v_holdout.jsonl']:
    p=f'{MV4}/eval_holdout_v3/{f}'; rows=[json.loads(l) for l in open(p)]; keep=[]; dropped=0; worst=0
    for r in rows:
        sh=shingles(words(astext(r.get('prompt')) or user_of(r))); sig=minhash(sh); cand=set()
        for b in range(BANDS): cand.update(lsh.get((b,sig[b*RPB:(b+1)*RPB]),()))
        best=max((jacc(sh,train_sh[i]) for i in cand),default=0.0); worst=max(worst,best)
        if best>=THRESH: dropped+=1
        else: keep.append(r)
    with open(p,'w') as o:
        for r in keep: o.write(json.dumps(r)+'\n')
    log(f,'kept',len(keep),'dropped',dropped,'max_jacc_kept~',round(worst,3))
