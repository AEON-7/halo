#!/usr/bin/env python3
"""PHYS_V worker (detached, resumable). pint-computed gold -> optional paraphrase -> 2 independent solvers;
keep only if both match gold (unit-converted, 1% rel; 3% for exponentially sensitive families)."""
import os, sys, json, time, random, threading, argparse, re
from concurrent.futures import ThreadPoolExecutor
ROOT = '/workspace/halo/mix_v3_mathphys'; sys.path.insert(0, ROOT + '/gen')
import physgen, orclient
from answer_check import last_boxed
U = physgen.U
ap = argparse.ArgumentParser()
ap.add_argument('--split', default='train'); ap.add_argument('--ntasks', type=int, default=2900)
ap.add_argument('--workers', type=int, default=10); ap.add_argument('--budget', type=float, default=22.0)
args = ap.parse_args()
OUT = f'{ROOT}/data/phys/attempts_{args.split}.jsonl'; LOCK = threading.Lock()
HOLD_FAMS = {'physical_pendulum', 'lc_resonance', 'stokes_terminal', 'photoelectric_stopping'}
SENSITIVE = {'tunneling_estimate', 'two_level_occupation'}
SOLVE_SYS = ("Solve this physics problem. Give a concise solution: the governing principle/equation, the key "
             "substitution with units, and the result (no rambling). End with the final answer in \\boxed{} as "
             "a number followed by its unit, e.g. \\boxed{3.42 m/s} (for a dimensionless answer just the number; "
             "for multiple choice just the letter).")
PARA_TRAIN = ["Rephrase this physics problem naturally, as a textbook or exam might, keeping every number, unit, "
              "condition and the asked quantity IDENTICAL. Do not solve it. Output only the problem.",
              "Rewrite this as a short realistic scenario (lab, engineering, astronomy, everyday) in 2-4 sentences, "
              "keeping every number, unit and the asked quantity IDENTICAL. Do not solve it. Output only the problem."]
PARA_HOLD = ["Restate this physics question tersely in qualifying-exam style with a different sentence structure, "
             "keeping every number, unit and the asked quantity IDENTICAL. Do not solve it. Output only the problem."]

NUM = r'[-+]?\d*\.?\d+(?:\s*(?:[eE][-+]?\d+|\\times\s*10\^\{?\s*[-+−]?\d+\s*\}?|×\s*10\^\{?\s*[-+−]?\d+\s*\}?))?'
def parse_q(bx, unit):
    if bx is None: return None
    s = bx.replace('\\,', ' ').replace('\\ ', ' ').replace('~', ' ').replace('−', '-')
    s = re.sub(r'\\(text|mathrm|operatorname)\{([^}]*)\}', r'\2', s).replace('\\mu', 'u').replace('μ', 'u')
    s = s.replace('^\\circ', ' degree').replace('°', ' degree').replace('\\%', ' percent').replace('\\Omega', 'ohm')
    s = s.replace('{', '').replace('}', '').replace('\\cdot', '*').strip()
    s = re.sub(r'\(.*?\)', '', s).split(';')[0].split(',')[0].strip()      # drop "(= 1094 nm)" asides
    s = re.sub(r'(?<![A-Za-z])u\s+(?=[A-Za-z])', 'u', s)                      # "u J" -> "uJ" (from \mu J)
    m = re.match(r'\s*(' + NUM + r')\s*(.*)$', s)
    if not m: return None
    numtxt, ut = m.group(1), m.group(2).strip().rstrip('.')
    e10 = re.search(r'(?:\\times|×)\s*10\^\s*([-+]?\d+)', numtxt)
    base = re.match(r'[-+]?\d*\.?\d+', numtxt.strip()).group(0)
    val = float(base) * (10 ** int(e10.group(1)) if e10 else 1.0)
    if not e10 and re.search(r'[eE][-+]?\d+', numtxt): val = float(numtxt.replace(' ', ''))
    if unit in ('dimensionless', 'degC', 'degree'):
        if ut.startswith('percent'): val /= 100
        return val
    if not ut: return None
    ut = ut.replace('^', '**').replace('hr', 'hour').replace('hours', 'hour')
    try: return U.Quantity(val, ut).to(unit).magnitude
    except Exception: return None

def mc_ok(bx, letter, gval, unit, tol):
    """correct letter, or the numeric value of the correct option"""
    if bx is None: return False
    lt = re.sub(r'\\text|\\mathrm|[(){}\s]', '', bx)
    if re.fullmatch(r'[A-D]', lt): return lt == letter
    v = parse_q(bx, unit)
    return v is not None and abs(v - gval) <= max(tol, 0.006) * abs(gval) + 1e-15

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
    fams = [f for f in physgen.FAM if (f['fid'] in HOLD_FAMS) == (args.split == 'holdout')]
    out = None
    for _ in range(50):
        f = rng.choice(fams)
        try: out = f['fn'](rng)
        except Exception: out = None
        if out: break
    if not out: return 'nogen'
    q0, gold, unit, dis = out
    gval = float(gold.to(unit).magnitude) if unit not in ('degC', 'degree') else float(gold.magnitude)
    tol = 0.03 if f['fid'] in SENSITIVE else 0.01
    tid = f'{args.split}-{i:05d}'
    rec = dict(task_id=tid, split=args.split, fid=f['fid'], area=f['area'], seed_question=q0, gold=gval, unit=unit, tol=tol)
    mc = rng.random() < 0.25
    try:
        q = q0
        if args.split == 'holdout' or rng.random() < 0.6:
            txt, _ = orclient.chat([{'role': 'user', 'content': rng.choice(PARA_HOLD if args.split == 'holdout' else PARA_TRAIN) + "\n\nProblem:\n" + q0}],
                                   model_key=rng.choice(['ds', 'mimo']), max_tokens=3000, temperature=0.8)
            txt = (txt or '').strip()
            if txt and nums(q0) == nums(txt) and len(txt) < 4 * len(q0) + 400 and '\\boxed' not in txt:
                q = txt; rec['paraphrased'] = True
        q = q + ' ' + physgen.CONST if rng.random() < 0.5 else q + ' Use standard values of physical constants.'
        if mc:
            opts = [gval]
            for d in dis:
                dv = float(d.to(unit).magnitude) if unit not in ('degC', 'degree') else float(d.magnitude)
                if all(abs(dv - o) > 0.05 * abs(o) + 1e-12 for o in opts): opts.append(dv)
            while len(opts) < 4:
                dv = gval * rng.choice([0.5, 0.7, 1.4, 2.0, 3.0, 0.33])
                if all(abs(dv - o) > 0.05 * abs(o) + 1e-12 for o in opts): opts.append(dv)
            rng.shuffle(opts); letter = 'ABCD'[opts.index(gval)]
            ushow = '' if unit in ('dimensionless',) else (' degrees C' if unit == 'degC' else (' degrees' if unit == 'degree' else ' ' + unit))
            q = q + '\n\n' + '\n'.join(f'({L}) {o:.3g}{ushow}' for L, o in zip('ABCD', opts)) + '\n\nAnswer with the letter of the correct option in \\boxed{}.'
            rec.update(mc=True, letter=letter)
        rec['question'] = q
        sols = []
        for mk in rng.sample(['ds', 'mimo', 'qwen'], 2):
            txt, info = orclient.chat([{'role': 'system', 'content': SOLVE_SYS}, {'role': 'user', 'content': q}],
                                      model_key=mk, max_tokens=8000, temperature=0.3)
            bx = last_boxed(txt)
            if mc:
                ok = mc_ok(bx, letter, gval, unit, tol); val = bx
            else:
                val = parse_q(bx, unit); ok = val is not None and abs(val - gval) <= tol * abs(gval) + 1e-15
            sols.append(dict(model=info['model'], response=txt, boxed=bx, parsed=val, ok=ok, ctok=info['ctok']))
        rec['solutions'] = sols; rec['agree_gold'] = all(s['ok'] for s in sols)
    except orclient.BudgetExceeded:
        return 'budget'
    except Exception as e:
        rec['error'] = f'{type(e).__name__}: {e}'[:300]
    with LOCK:
        with open(OUT, 'a') as fo: fo.write(json.dumps(rec) + '\n')
    return 'pass' if rec.get('agree_gold') else ('err' if 'error' in rec else 'fail')

if __name__ == '__main__':
    skip = done_ids(); todo = [i for i in range(args.ntasks) if f'{args.split}-{i:05d}' not in skip]
    print(f'[{time.ctime()}] phys {args.split}: {len(skip)} done, {len(todo)} to go', flush=True)
    st = {}
    with ThreadPoolExecutor(args.workers) as ex:
        for n_, r in enumerate(ex.map(run, todo)):
            st[r] = st.get(r, 0) + 1
            if n_ % 50 == 0: print(f'[{time.ctime()}] {n_+1}/{len(todo)} {st} spend=${orclient.spend()["total_usd"]:.3f}', flush=True)
            if r == 'budget': print('budget reached'); ex.shutdown(wait=False, cancel_futures=True); break
    print(f'[{time.ctime()}] done {st}', flush=True)
