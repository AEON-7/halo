#!/usr/bin/env python3
"""MATH_V worker (detached, resumable). Programmatic problem + sympy gold answer ->
optional natural-language paraphrase -> two INDEPENDENT license-clean solvers -> keep only if BOTH final
answers equal the sympy gold exactly. Holdout uses whole held-out generator families + different phrasing."""
import os, sys, json, time, random, threading, argparse, re
from concurrent.futures import ThreadPoolExecutor
ROOT = '/workspace/halo/mix_v3_mathphys'; sys.path.insert(0, ROOT + '/gen')
import mathgen, orclient
from answer_check import last_boxed, strict_equal

ap = argparse.ArgumentParser()
ap.add_argument('--split', default='train'); ap.add_argument('--ntasks', type=int, default=3600)
ap.add_argument('--workers', type=int, default=10); ap.add_argument('--budget', type=float, default=20.0)
args = ap.parse_args()
OUT = f'{ROOT}/data/math/attempts_{args.split}.jsonl'; LOCK = threading.Lock()
HOLD_GENS = {'nt_diophantine', 'comb_stirling_surj', 'ode_separable', 'h_angle_bisector', 'h_necklaces'}

SOLVE_SYS = ("Solve the problem. Write a concise, rigorous solution: the key idea, the essential computation "
             "steps, no rambling and no restating the problem. End with the exact final answer in \\boxed{} "
             "(exact form: integers, fractions, radicals, pi, e; never a rounded decimal).")
PARA_TRAIN = [
 "Rewrite this math problem in fresh, natural wording, as a competition problem would phrase it. Keep every number, "
 "condition and the exact quantity asked IDENTICAL; do not solve it; do not add hints. Output only the problem.",
 "Turn this into a short word problem with a light real-world framing (a few sentences). The mathematics, every number "
 "and the exact quantity asked must stay IDENTICAL; do not solve it. Output only the problem.",
]
PARA_HOLD = ["Restate this problem tersely in the style of an exam question sheet, changing the sentence structure but "
             "keeping every number, condition and the quantity asked IDENTICAL. Do not solve it. Output only the problem."]

def nums(s): return sorted(set(re.findall(r'\d+(?:\.\d+)?', s)))

def done_ids():
    s = set()
    if os.path.exists(OUT):
        for ln in open(OUT):
            try: s.add(json.loads(ln)['task_id'])
            except Exception: pass
    return s

def run(i):
    if orclient.tag_spend() >= args.budget: return 'budget'
    seed = {'train': 0, 'holdout': 5_000_000}.get(args.split, 8_000_000) + i
    rng = random.Random(seed)
    gens = [g for g in mathgen.GENS if (g['gen_id'] in HOLD_GENS) == (args.split == 'holdout')]
    prob = None
    for _ in range(50):
        g = rng.choices(gens, weights=[mathgen.weight(x['gen_id']) for x in gens])[0]
        try: res = g['fn'](rng)
        except Exception: res = None
        if res: prob = res; break
    if not prob: return 'nogen'
    q0, gold = prob; gold = str(mathgen.sp.sympify(gold))
    tid = f'{args.split}-{i:05d}'
    rec = dict(task_id=tid, split=args.split, gen_id=g['gen_id'], topic=g['topic'], seed_question=q0, gold=gold)
    try:
        q = q0
        pmode = rng.random()
        paras = PARA_HOLD if args.split == 'holdout' else PARA_TRAIN
        if args.split == 'holdout' or pmode < 0.6:
            pp = rng.choice(paras)
            txt, info = orclient.chat([{'role': 'user', 'content': pp + "\n\nProblem:\n" + q0}],
                                      model_key=rng.choice(['ds', 'mimo']), max_tokens=3000, temperature=0.8)
            txt = (txt or '').strip()
            # the paraphrase must keep every number of the original (cheap structural guard)
            if txt and nums(q0) == nums(txt) and len(txt) < 4 * len(q0) + 400 and '\\boxed' not in txt:
                q = txt; rec['paraphrased'] = True
        rec['question'] = q
        sols = []
        for mk in rng.sample(['ds', 'mimo', 'qwen'], 2):
            txt, info = orclient.chat([{'role': 'system', 'content': SOLVE_SYS}, {'role': 'user', 'content': q}],
                                      model_key=mk, max_tokens=8000, temperature=0.3)
            bx = last_boxed(txt)
            ok = bx is not None and strict_equal(gold, bx)
            sols.append(dict(model=info['model'], response=txt, boxed=bx, ok=ok, ctok=info['ctok']))
        rec['solutions'] = sols
        rec['agree_gold'] = all(s['ok'] for s in sols)
    except orclient.BudgetExceeded:
        return 'budget'
    except Exception as e:
        rec['error'] = f'{type(e).__name__}: {e}'[:300]
    with LOCK:
        with open(OUT, 'a') as f: f.write(json.dumps(rec) + '\n')
    return 'pass' if rec.get('agree_gold') else ('err' if 'error' in rec else 'fail')

if __name__ == '__main__':
    skip = done_ids(); todo = [i for i in range(args.ntasks) if f'{args.split}-{i:05d}' not in skip]
    print(f'[{time.ctime()}] math {args.split}: {len(skip)} done, {len(todo)} to go', flush=True)
    st = {}
    with ThreadPoolExecutor(args.workers) as ex:
        for n_, r in enumerate(ex.map(run, todo)):
            st[r] = st.get(r, 0) + 1
            if n_ % 50 == 0: print(f'[{time.ctime()}] {n_+1}/{len(todo)} {st} spend=${orclient.spend()["total_usd"]:.3f}', flush=True)
            if r == 'budget': print('budget reached'); ex.shutdown(wait=False, cancel_futures=True); break
    print(f'[{time.ctime()}] done {st}', flush=True)
