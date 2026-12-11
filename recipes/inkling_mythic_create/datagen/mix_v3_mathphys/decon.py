#!/usr/bin/env python3
"""Decontamination: 13-gram (hashed) + MiniLM embedding near-dup vs
GSM8K test, MATH-500, GPQA, MMLU-Pro, PHYBench, IFEval, mix_v2 eval holdouts, showcase series prompts,
and (for train rows) the NEW mix_v3 holdouts."""
import os, re, json, csv, glob, hashlib, numpy as np
H = '/workspace/halo'; ROOT = f'{H}/mix_v3_mathphys'
CACHE = f'{ROOT}/decon_corpora/emb_cache.npz'
MODEL_DIR = f'{ROOT}/models/all-MiniLM-L6-v2'

def toks(s): return re.findall(r'[a-z0-9]+', (s or '').lower())
def grams(s, n=13):
    t = toks(s)
    if len(t) < n: return {hashlib.md5(' '.join(t).encode()).hexdigest()[:16]} if t else set()
    return {hashlib.md5(' '.join(t[i:i + n]).encode()).hexdigest()[:16] for i in range(len(t) - n + 1)}

def load_corpora():
    C = []
    import pandas as pd
    for q in pd.read_parquet(f'{H}/eval_holdout/reasoning_eval_v1/gsm8k_test.parquet')['question']: C.append(('gsm8k_test', q))
    for l in open(f'{H}/eval_holdout/reasoning_eval_v1/math500.jsonl'): C.append(('math500', json.loads(l)['problem']))
    for f in glob.glob(f'{H}/eval_holdout/gpqa/gpqa_*.csv'):
        for r in csv.DictReader(open(f, encoding='utf-8', errors='ignore')):
            for col in ('Question', 'Pre-Revision Question'):
                if r.get(col): C.append(('gpqa', r[col]))
    mp = pd.read_parquet(f'{ROOT}/decon_corpora/mmlu_pro/test.parquet')
    for q in mp['question']: C.append(('mmlu_pro', q))
    for f in glob.glob(f'{H}/eval_holdout/phybench/*.json'):
        for r in json.load(open(f)): C.append(('phybench', r.get('content') or ''))
    for l in open(f'{ROOT}/decon_corpora/ifeval/ifeval_input_data.jsonl'): C.append(('ifeval', json.loads(l)['prompt']))
    for f in glob.glob(f'{H}/mix_v2_build/eval/*_holdout.jsonl'):
        for l in open(f): C.append(('v2_holdout', json.loads(l)['prompt']))
    for f in glob.glob(f'{H}/showcase/series/builds/*/prompt.md'): C.append(('showcase', open(f).read()))
    seen = set(); out = []
    for s, t in C:
        k = (s, t)
        if t and k not in seen: seen.add(k); out.append((s, t))
    return out

_model = None
def embed(texts):
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        if not os.path.exists(MODEL_DIR):
            m = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2', device='cpu'); m.save(MODEL_DIR)
        _model = SentenceTransformer(MODEL_DIR, device='cpu'); _model.max_seq_length = 256
    import torch; torch.set_num_threads(2)
    return _model.encode(texts, batch_size=64, normalize_embeddings=True, show_progress_bar=False).astype(np.float32)

class Decon:
    def __init__(self, extra_holdout_texts=()):
        self.C = load_corpora()
        self.src = np.array([s for s, _ in self.C])
        self.gram = {}
        for i, (s, t) in enumerate(self.C):
            for g in grams(t): self.gram.setdefault(g, set()).add(s)
        key = hashlib.md5(''.join(t for _, t in self.C).encode()).hexdigest()
        if os.path.exists(CACHE) and str(np.load(CACHE)['key']) == key:
            self.E = np.load(CACHE)['E']
        else:
            self.E = embed([t[:2000] for _, t in self.C]); np.savez(CACHE, E=self.E, key=key)
        self.hold = list(extra_holdout_texts)
        self.hold_gram = {}
        for t in self.hold:
            for g in grams(t): self.hold_gram[g] = self.hold_gram.get(g, 0) + 1
        self.HE = embed([t[:2000] for t in self.hold]) if self.hold else None
    def counts(self):
        from collections import Counter; return dict(Counter(self.src.tolist()))
    def check(self, texts):
        """returns list of (drop:bool, reason:str, max_cos_by_source:dict)"""
        Q = embed([t[:2000] for t in texts]); S = Q @ self.E.T
        HS = (Q @ self.HE.T) if self.HE is not None else None
        res = []
        for i, t in enumerate(texts):
            g = grams(t); n = max(1, len(g)); hit = {}
            for x in g:
                for s in self.gram.get(x, ()): hit[s] = hit.get(s, 0) + 1
            mc = {}
            for s in set(self.src.tolist()):
                mc[s] = float(S[i, self.src == s].max())
            reason = None
            if hit.get('showcase', 0) >= 1 or mc.get('showcase', 0) >= 0.80:
                reason = f"showcase near-dup (13g={hit.get('showcase',0)}, cos={mc.get('showcase',0):.2f})"
            for s in ('gsm8k_test', 'math500', 'gpqa', 'mmlu_pro', 'phybench', 'ifeval', 'v2_holdout'):
                if reason: break
                if hit.get(s, 0) >= 2 or hit.get(s, 0) / n >= 0.05:
                    reason = f'{s} 13-gram overlap ({hit[s]}/{n})'
                elif mc[s] >= 0.92:
                    reason = f'{s} embedding near-dup (cos={mc[s]:.3f})'
            if not reason and HS is not None:
                hg = sum(1 for x in g if x in self.hold_gram)
                if float(HS[i].max()) >= 0.95 or hg / n >= 0.5:
                    reason = f'near-dup of a NEW v3 holdout item (cos={float(HS[i].max()):.3f}, 13g={hg}/{n})'
            res.append((reason is not None, reason or '', mc))
        return res

if __name__ == '__main__':
    d = Decon()
    print('corpus sizes:', d.counts())
    tests = ["Find the least positive integer N such that N = 3 mod 7, N = 2 mod 11.",
             open(glob.glob(f'{H}/showcase/series/builds/s2_pendulum/prompt.md')[0]).read()[:1500],
             json.loads(open(f'{H}/eval_holdout/reasoning_eval_v1/math500.jsonl').readline())['problem']]
    for t, r in zip(tests, d.check(tests)): print(r[0], r[1], {k: round(v, 2) for k, v in r[2].items()})
