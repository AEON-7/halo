"""Family C: long multi-part problem sets (12-20 parts), every sub-answer verified (sympy strict_equal / pint tolerance)."""
import os, sys, json, re, random, argparse
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
from lfcommon import *  # noqa
import mathgen, physgen  # noqa: E402
from answer_check import last_boxed, strict_equal  # noqa: E402
from run_phys_helpers import parse_q  # noqa: E402
ap = argparse.ArgumentParser(); ap.add_argument('--split', default='train'); ap.add_argument('--n', type=int, default=250)
ap.add_argument('--workers', type=int, default=4); ap.add_argument('--budget', type=float, default=1.5)
args = ap.parse_args()
OUT = f'{LF}/data/psets_{args.split}.jsonl'
HOLD_GENS = {'nt_diophantine', 'comb_stirling_surj', 'ode_separable', 'h_angle_bisector', 'h_necklaces'}
HOLD_FAMS = {'physical_pendulum', 'lc_resonance', 'stokes_terminal', 'photoelectric_stopping'}
U = physgen.U

def make_part(rng, kind, split, topic=None, area=None):
    for _ in range(60):
        if kind == 'math':
            pool = [g for g in mathgen.GENS if (g['gen_id'] in HOLD_GENS) == (split == 'holdout') and (topic is None or g['topic'] == topic)]
            g = rng.choices(pool, weights=[mathgen.weight(x['gen_id']) for x in pool])[0]
            try: res = g['fn'](rng)
            except Exception: res = None
            if res: return dict(kind='math', src=g['gen_id'], q=res[0], gold=str(mathgen.sp.sympify(res[1])))
        else:
            pool = [f for f in physgen.FAM if (f['fid'] in HOLD_FAMS) == (split == 'holdout') and (area is None or f['area'] == area)]
            f = rng.choice(pool)
            try: res = f['fn'](rng)
            except Exception: res = None
            if res:
                q0, gold, unit, _ = res
                gval = float(gold.to(unit).magnitude) if unit not in ('degC', 'degree') else float(gold.magnitude)
                tol = 0.03 if f['fid'] in ('tunneling_estimate', 'two_level_occupation') else 0.01
                us = '' if unit == 'dimensionless' else (' (answer in degrees C)' if unit == 'degC' else (' (answer in degrees)' if unit == 'degree' else f' (answer in {unit})'))
                return dict(kind='phys', src=f['fid'], q=q0 + us, gold=gval, unit=unit, tol=tol)
    return None

def check_part(p, bx):
    if bx is None: return False
    if p['kind'] == 'math': return bool(strict_equal(p['gold'], bx))
    v = parse_q(bx, p['unit']); return v is not None and abs(v - p['gold']) <= p['tol'] * abs(p['gold']) + 1e-15

TITLES_TRAIN = ["Problem set: {t}", "Practice exam — {t}", "Homework sheet ({t})", "Qualifying-exam drill: {t}", "Review set on {t}"]
TITLES_HOLD = ["Assessment sheet [{t}]"]
SYS = ("Solve every part of the problem set. For each part write a heading `### Part k`, then a concise, rigorous solution "
       "written as a worked answer key for students: name the principle or theorem used, derive the working formula from it "
       "in a few clear steps, substitute (with units where relevant), and close with a one-line sanity check (units, a limiting "
       "case, or a quick re-substitution). Keep it tight: no rambling, no restating the question. End each part with its final "
       "answer in \\boxed{{}}. {fmt} Solve all {n} parts in order; do not skip any.")
FMT = {'math': "Math answers must be exact (integers, fractions, radicals, pi, e), never rounded decimals.",
       'phys': "Physics answers: a number followed by its unit, e.g. \\boxed{{3.42 m/s}}, in the unit the part asks for.",
       'mix': "Math answers must be exact (never rounded decimals); physics answers are a number followed by the requested unit, e.g. \\boxed{{3.42 m/s}}."}

def build(i, split):
    rng = random.Random((7_900_000 if split == 'holdout' else 2_200_000) + i)
    mode = rng.choices(['math', 'phys', 'mix'], [0.45, 0.35, 0.2])[0]; n = rng.randint(40, 48)
    topic = area = None
    if False:
        topic = rng.choice(sorted({g['topic'] for g in mathgen.GENS if g['gen_id'] not in HOLD_GENS}))
    if False:
        area = rng.choice(sorted({f['area'] for f in physgen.FAM if f['fid'] not in HOLD_FAMS}))
    parts = []
    for j in range(n * 6):
        if len(parts) >= n: break
        kind = mode if mode != 'mix' else rng.choice(['math', 'phys'])
        p = make_part(rng, kind, split, topic if kind == 'math' else None, area if kind == 'phys' else None)
        if p and all(p['q'] != x['q'] for x in parts) and sum(x['src'] == p['src'] for x in parts) < (8 if split == 'holdout' else 3): parts.append(p)
    t = topic or area or {'math': 'mixed mathematics', 'phys': 'mixed physics', 'mix': 'mathematical physics'}[mode]
    title = rng.choice(TITLES_HOLD if split == 'holdout' else TITLES_TRAIN).format(t=t)
    return dict(task_id=f'pset-{split}-{i:05d}', split=split, mode=mode, title=title, parts=parts,
                has_phys=any(p['kind'] == 'phys' for p in parts))

def render_user(t, parts):
    s = f"# {t['title']}\n\n"
    if any(p['kind'] == 'phys' for p in parts): s += physgen.CONST + "\n\n"
    return s + '\n\n'.join(f"**Part {j+1}.** {p['q']}" for j, p in enumerate(parts))

SPLIT = re.compile(r'(?m)^#{2,4}\s*\**Part\s+(\d+)\**[.:]?\**\s*$')
def sections(txt):
    ms = list(SPLIT.finditer(txt or '')); out = {}
    for a, b in zip(ms, ms[1:] + [None]):
        out.setdefault(int(a.group(1)), txt[a.end(): b.start() if b else len(txt)].strip())
    return out

def run(i):
    t = build(i, args.split)
    if len(t['parts']) < (28 if t['split'] == 'holdout' else 36): return 'nogen'
    if args.split == 'holdout':
        append(OUT, dict(t, user=render_user(t, t['parts']), final=True)); return 'hold'
    parts = t['parts']; rng = random.Random(i)
    nb = 3; cuts = [0, len(parts) // 3, 2 * len(parts) // 3, len(parts)]
    batches = [parts[cuts[k]:cuts[k + 1]] for k in range(nb)]
    NEXT = ["Thanks. Here is the next batch:", "Good. Continue with these:", "Next set of parts, same format:",
            "Here are more from the same sheet:", "Great — now these ones:"]
    conv = []; usd = 0.0; model = None; first_ok = 0; total = 0; kept_srcs = []; num = 0; summary = []
    for bi, batch in enumerate(batches):
        start = num
        head = (f"# {t['title']}\n\n" + (physgen.CONST + "\n\n" if t['has_phys'] else '')) if bi == 0 else rng.choice(NEXT) + "\n\n"
        def u_of(bs, st):
            return head + '\n\n'.join(f"**Part {st + j + 1}.** {p['q']}" for j, p in enumerate(bs))
        sysm = SYS.format(fmt=FMT[t['mode']], n=len(batch)).replace('Solve all', 'Solve all the')
        msgs = [{'role': 'system', 'content': sysm}] + conv + [{'role': 'user', 'content': u_of(batch, start)}]
        if orclient.tag_spend() >= args.budget: return 'budget'
        try:
            txt, info = orclient.chat(msgs, model_key='ds', max_tokens=16000, temperature=0.3, reasoning={'max_tokens': 3000})
        except orclient.BudgetExceeded: return 'budget'
        except Exception as e:
            append(OUT, dict(task_id=t['task_id'], error=str(e)[:300], final=True)); return 'err'
        usd += info['usd']; model = info['model']; secs = sections(txt)
        good = []
        for j, p in enumerate(batch):
            sec = secs.get(start + j + 1); ok = sec is not None and check_part(p, last_boxed(sec)); total += 1
            first_ok += ok
            if not ok and orclient.tag_spend() < args.budget:
                one = SYS.format(fmt=FMT['math' if p['kind'] == 'math' else 'phys'], n=1).replace('every part of the problem set', 'the problem')
                u1 = (physgen.CONST + "\n\n" if p['kind'] == 'phys' else '') + f"**Part {start + j + 1}.** {p['q']}"
                try:
                    t2, i2 = orclient.chat([{'role': 'system', 'content': one}, {'role': 'user', 'content': u1}], model_key='mimo',
                                           max_tokens=6000, temperature=0.3, reasoning={'max_tokens': 2500}, timeout=240)
                    usd += i2['usd']; s2 = SPLIT.sub('', sections(t2).get(start + j + 1) or (t2 or '')).strip()
                    if check_part(p, last_boxed(s2)): sec, ok = s2, True
                except Exception: pass
            if ok: good.append((p, sec))
        # renumber the kept parts contiguously; prompt and answer stay in lock-step
        ub = [p for p, _ in good]
        ans = '\n\n'.join(f"### Part {start + k + 1}\n\n{sec}" for k, (_, sec) in enumerate(good))
        for k, (p, sec) in enumerate(good): summary.append((start + k + 1, last_boxed(sec))); kept_srcs.append(p['src'])
        num = start + len(good)
        if bi == nb - 1:
            ans += "\n\n### Summary of answers (all parts)\n\n| Part | Answer |\n|---|---|\n" + '\n'.join(f"| {a} | {b} |" for a, b in summary)
        conv += [{'role': 'user', 'content': u_of(ub, start)}, {'role': 'assistant', 'content': ans}]
    ntk = row_tokens(conv); kept = len(kept_srcs)
    ok = ntk >= 8000 and kept >= 0.85 * total and kept >= 30
    append(OUT, dict(task_id=t['task_id'], split='train', mode=t['mode'], title=t['title'], model=model, n_parts=total,
                     n_first_ok=first_ok, n_kept=kept, srcs=kept_srcs, messages=conv, n_tokens=ntk, ok=ok, usd=usd, final=True))
    return 'pass' if ok else ('short' if ntk < 8000 else 'fail')

if __name__ == '__main__':
    skip = done_ids(OUT); todo = [i for i in range(args.n) if f'pset-{args.split}-{i:05d}' not in skip]
    print(f'{args.split}: {len(skip)} done, {len(todo)} todo', flush=True); st = {}
    with ThreadPoolExecutor(args.workers) as ex:
        for n_, r in enumerate(ex.map(run, todo)):
            st[r] = st.get(r, 0) + 1
            if n_ % 10 == 0: print(n_, st, f"tag=${orclient.tag_spend():.3f} total=${orclient.spend()['total_usd']:.3f}", flush=True)
            if r == 'budget': ex.shutdown(wait=False, cancel_futures=True); break
    print('DONE', st, flush=True)
