#!/usr/bin/env python3
"""Build final_v3 (deterministic, seed 42) from: mix_v2_build/final_v2 (phase1_le8k, phase2_8k_16k), mix_v3 short SFT
(final/sft_all.jsonl; PHYS_V capped at 1000), the long-form set (longform/final/sft_longform.jsonl), SMPO pairs and GRPO prompts.
Writes bucket files referenced by recipe_v3/sft/*.yaml and post/*.yaml, plus meta_v3.jsonl, BUILD_V3.json, SHA256SUMS.
Token counts are the real-tokenizer n_tokens from each meta file. Nothing is uploaded or published."""
import json, os, random, hashlib, collections, sys
V2 = '/workspace/halo/mix_v2_build/final_v2'; V3 = '/workspace/halo/mix_v3_mathphys'; OUT = os.environ.get('OUT', f'{V3}/final_v3')
POST = '/workspace/halo/post_sft'
P1_MAX, P2_MAX, P3_MAX, P3F_MAX = 8000, 15900, 32000, 24000       # margins below 8192/16384/32768/24576 for template tokens
PHYS_V_CAP = 1000; SEED = 42
def J(p): return [json.loads(l) for l in open(p)]
def W(name, rows):
    with open(f'{OUT}/{name}', 'w') as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    return len(rows)
def main():
    os.makedirs(OUT, exist_ok=True); rng = random.Random(SEED)
    v2meta = {}
    for l in open(f'{V2}/meta.jsonl'):
        d = json.loads(l); v2meta[d['id']] = d['n_tokens']
    v2p1 = J(f'{V2}/phase1_le8k.jsonl'); v2p2 = J(f'{V2}/phase2_8k_16k.jsonl')
    # ---- mix_v3 short rows ----
    m3 = {m['id']: m for m in J(f'{V3}/final/meta_all.jsonl')}; s3 = J(f'{V3}/final/sft_all.jsonl')
    phys = [r for r in s3 if m3[r['id']]['family'] == 'PHYS_V']; rng.shuffle(phys); phys_keep = {r['id'] for r in phys[:PHYS_V_CAP]}
    s3 = [r for r in s3 if m3[r['id']]['family'] != 'PHYS_V' or r['id'] in phys_keep]
    # ---- long-form ----
    lm = {m['id']: m for m in J(f'{V3}/longform/final/meta_longform.jsonl')}; lf = J(f'{V3}/longform/final/sft_longform.jsonl')
    n = lambda r: lm[r['id']]['n_tokens']
    lf_p1 = [r for r in lf if n(r) <= P1_MAX]; lf_p2 = [r for r in lf if P1_MAX < n(r) <= P2_MAX]
    lf_p3 = [r for r in lf if P2_MAX < n(r) <= P3_MAX]; lf_p3f = [r for r in lf_p3 if n(r) <= P3F_MAX]; lf_over = [r for r in lf if n(r) > P3_MAX]
    # ---- buckets (full reproduce path) ----
    p1 = v2p1 + s3 + lf_p1; rng.shuffle(p1)
    reg = rng.sample(v2p1, 1500); v3rep = rng.sample(s3, min(200, len(s3)))
    p2 = v2p2 + lf_p2 + reg + v3rep; rng.shuffle(p2)
    long_rep = rng.sample(v2p2 + lf_p2, min(300, len(v2p2) + len(lf_p2))); short_rep = rng.sample(v2p1, 300)
    p3 = lf_p3 + long_rep + short_rep; rng.shuffle(p3)
    p3f = lf_p3f + long_rep + short_rep; rng.shuffle(p3f)
    # ---- top-up path (from the already-trained merged/if31_final_v2) ----
    tu16 = s3 + lf_p1 + lf_p2 + rng.sample(v2p1, 2000) + rng.sample(v2p2, min(200, len(v2p2))); rng.shuffle(tu16)
    smoke = sorted(lf_p3, key=n, reverse=True)[:16]
    counts = {'phase1_le8k_v3.jsonl': W('phase1_le8k_v3.jsonl', p1), 'phase2_mix_v3.jsonl': W('phase2_mix_v3.jsonl', p2),
              'phase3_le32k_v3.jsonl': W('phase3_le32k_v3.jsonl', p3), 'phase3_le24k_v3.jsonl': W('phase3_le24k_v3.jsonl', p3f),
              'topup16_v3.jsonl': W('topup16_v3.jsonl', tu16), 'smoke_p3_longest.jsonl': W('smoke_p3_longest.jsonl', smoke)}
    # ---- post-SFT data ----
    pairs = J(f'{POST}/stageA/data/pairs_train.clean.jsonl') + J(f'{V3}/final/smpo_pairs.jsonl')
    g3 = [g for g in J(f'{V3}/final/grpo_prompts.jsonl') if not g.get('in_sft')]
    prompts = J(f'{POST}/stageB/data/prompts_train.clean.jsonl') + g3
    counts['pairs_train_v3.jsonl'] = W('pairs_train_v3.jsonl', pairs); counts['prompts_train_v3.jsonl'] = W('prompts_train_v3.jsonl', prompts)
    # ---- meta for the new rows + token totals per bucket ----
    def tok(r): return int(float(lm[r['id']]['n_tokens'] if r['id'] in lm else (m3[r['id']]['n_tokens'] if r['id'] in m3 else v2meta.get(r['id'], 0))))
    W('meta_v3.jsonl', [dict(m3[r['id']], bucket='p1') for r in s3] + [dict(lm[r['id']], bucket=('p1' if n(r) <= P1_MAX else 'p2' if n(r) <= P2_MAX else 'p3' if n(r) <= P3_MAX else 'excluded_over32k')) for r in lf])
    tokens = {k: sum(tok(r) for r in v) for k, v in [('phase1', p1), ('phase2', p2), ('phase3_32k', p3), ('phase3_24k', p3f), ('topup16', tu16)]}
    fam = collections.Counter(g['family'] for g in g3)
    rep = dict(counts=counts, tokens=tokens, v3_short_rows=len(s3), phys_v_cap=PHYS_V_CAP,
               longform=dict(total=len(lf), p1=len(lf_p1), p2=len(lf_p2), p3=len(lf_p3), p3_le24k=len(lf_p3f), excluded_over32k=len(lf_over)),
               grpo_v3_prompts=dict(fam), seed=SEED, bucket_limits=dict(p1=P1_MAX, p2=P2_MAX, p3=P3_MAX, p3_fallback=P3F_MAX))
    json.dump(rep, open(f'{OUT}/BUILD_V3.json', 'w'), indent=1)
    with open(f'{OUT}/SHA256SUMS', 'w') as f:
        for name in sorted(list(counts) + ['meta_v3.jsonl']):
            f.write(hashlib.sha256(open(f'{OUT}/{name}', 'rb').read()).hexdigest() + '  ' + name + '\n')
    print(json.dumps(rep, indent=1))
if __name__ == '__main__': main()
