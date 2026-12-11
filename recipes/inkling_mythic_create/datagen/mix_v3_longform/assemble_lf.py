"""Assemble the long-form set: verified rows -> SFT rows + meta (same format as mix_v3/final), decon vs public evals + showcase
+ the long-form holdout, holdout eval files, LF_REPORT.json. Re-runnable (overwrites final/ and eval_holdout/ only)."""
import os, sys, json, re, hashlib, statistics, collections
sys.path.insert(0, os.path.dirname(__file__))
from lfcommon import LF, ROOT, ntok, orclient  # noqa
sys.path.insert(0, ROOT + '/gen')
import decon as D  # noqa
import physgen  # noqa
CONSTRAINT_LINES = ["Constraints: headless, numpy/scipy only, must finish within {tl} s on one CPU core.",
                    "It has to run without a display using only numpy and scipy, in under {tl} seconds on a single core.",
                    "Only numpy and scipy are available; no plotting. Runtime budget: {tl} s, one core.",
                    "Keep it headless (numpy + scipy, no plots) and under {tl} s of single-core runtime."]
BOILER = [re.escape(physgen.CONST), re.escape('Use standard values of physical constants.'),
          r'Save the log as sim_log\.npz with arrays:[^\n]*', r'Answer with the letter of the correct option in \\boxed\{\}\.'] + \
         [re.escape(c).replace(re.escape('{tl}'), r'\d+') for c in CONSTRAINT_LINES]
def core(t):
    for b in BOILER: t = re.sub(b, ' ', t)
    return re.sub(r'\s+', ' ', t).strip()
D.core = core
FAM = {'docqa': ('LF_DOCQA', 'long-document QA'), 'psets': ('LF_PSET', 'multi-part problem sets'),
       'simstudy': ('LF_SIMSTUDY', 'simulation study'), 'simpkg': ('LF_SIMPKG', 'multi-file sim package')}
LEAK = re.compile(r'(previous attempt|earlier attempt|the (automatic )?check failed|your feedback|as you (noted|pointed out)|I fixed|the fix (is|was)|this feedback)', re.I)
def J(p): return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
def toks(msgs): return sum(ntok(m['content']) + 8 for m in msgs)
def trained(msgs): return sum(ntok(m['content']) for m in msgs if m['role'] == 'assistant')

def sys_docqa():
    import importlib.util; return None
DOCQA_SYS = ("You answer questions about a long document supplied by the user. Read carefully, ground every answer in the text, "
             "and keep reasoning proportionate. Format: for each question write a short paragraph `**Q<k>.**` with the answer and the "
             "evidence (quote the relevant line or show the small computation). Then finish with a section `## Answers` containing "
             "exactly one line per question in the form `Q<k>: <answer>` with nothing else on the line.")
PSET_SYS = ("Solve every part of the problem set. For each part write a heading `### Part k`, then a worked answer-key solution: name "
            "the principle used, derive the working formula in a few clear steps, substitute (with units where relevant) and close with "
            "a one-line sanity check. Keep it tight. End each part with its final answer in \\boxed{}. Math answers exact; physics answers "
            "a number with the requested unit.")
def build_rows():
    rows, metas, stats = [], [], collections.defaultdict(lambda: collections.Counter())
    for fam, (code, skill) in FAM.items():
        recs = [r for r in J(f'{LF}/data/{fam}_train.jsonl') if r.get('final', True) and 'task_id' in r]
        seen = set()
        for r in recs:
            if r['task_id'] in seen: continue
            seen.add(r['task_id']); st = stats[code]; st['attempted'] += 1
            if not (r.get('ok') or r.get('short_but_verified') or r.get('verified') or (fam == 'simstudy' and 'messages' in r)): st['failed_verification'] += 1; continue
            if fam == 'docqa':
                msgs = [{'role': 'system', 'content': DOCQA_SYS}, {'role': 'user', 'content': r['user']}, {'role': 'assistant', 'content': r['response']}]
                gen, lic, ver, sub = r['model'], r['license'] + '; answers by ' + r['model'], 'all sub-answers == AST/generator gold', r['fam']
            elif fam == 'psets':
                msgs = [{'role': 'system', 'content': PSET_SYS}] + r['messages']
                gen, lic, ver, sub = r['model'], 'synthetic problems (this build); solutions MIT-licensed generator', f"{r['n_kept']} parts, each sympy/pint-verified", r['mode']
            elif fam == 'simstudy':
                import lf_simstudy_sys as S
                msgs = [{'role': 'system', 'content': S.sys1(r)}] + r['messages']
                gen, lic, ver, sub = r.get('model1', ''), 'synthetic (this build); MIT/Apache generators', 'base log passes PHYS_SIM_V; sweep == reference; report numbers checked vs run output', r['key']
            else:
                import lf_simpkg_sys as P
                msgs = [{'role': 'system', 'content': P.SYS}] + r['messages']
                gen, lic, ver, sub = r['model'], 'synthetic (this build); MIT/Apache generators', f"pytest {r['stats'].get('pytest_passed')} passed + PHYS_SIM_V checker + analysis.py", r['key']
            for m in msgs: m['reasoning_content'] = ''
            if any(LEAK.search(m['content']) for m in msgs if m['role'] == 'assistant'): st['leak'] += 1; continue
            n = toks(msgs)
            rid = f"lf-{fam}-" + hashlib.sha1(r['task_id'].encode()).hexdigest()[:10]
            rows.append({'id': rid, 'messages': msgs, 'tools': None, 'reasoning_effort': 'none'})
            metas.append({'id': rid, 'src': 'mix_v3_longform', 'family': code, 'skill': skill, 'generator': gen, 'license': lic,
                          'judge_score': None, 'n_tokens': n, 'n_trained': trained(msgs), 'tier': 'LF', 'split': 'train',
                          'reasoning_effort': 'none', 'verifier': ver, 'sub': sub, 'task_id': r['task_id']})
            st['verified'] += 1
    return rows, metas, stats

def holdouts():
    H = {}
    for fam, (code, _) in FAM.items():
        out = []
        for r in J(f'{LF}/data/{fam}_holdout.jsonl'):
            if fam == 'docqa':
                out.append(dict(id=r['task_id'], family=code, messages=[{'role': 'system', 'content': DOCQA_SYS}, {'role': 'user', 'content': r['user']}],
                                gold=[dict(kind=q['kind'], family=q['family'], gold=q['gold'], tol=q.get('tol')) for q in r['questions']], doc=r['fam'], license=r['license']))
            elif fam == 'psets':
                out.append(dict(id=r['task_id'], family=code, messages=[{'role': 'system', 'content': PSET_SYS}, {'role': 'user', 'content': r['user']}],
                                gold=[{k: p[k] for k in p if k != 'q'} for p in r['parts']]))
            elif fam == 'simstudy':
                out.append(dict(id=r['task_id'], family=code, messages=[{'role': 'user', 'content': r['user']}], key=r['key'], params=r['params'],
                                contract=r['contract'], tlimit=r['tl'], sweep=r['sweep']))
            else:
                out.append(dict(id=r['task_id'], family=code, messages=[{'role': 'user', 'content': r['user']}], key=r['key'], params=r['params'],
                                contract=r['contract'], tlimit=r['tl']))
        H[code] = out
    return H

def utext(msgs): return '\n'.join(m['content'] for m in msgs if m['role'] == 'user')
def pct(xs, q): xs = sorted(xs); return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else None

if __name__ == '__main__':
    rows, metas, stats = build_rows(); H = holdouts()
    htexts = [D.core(utext(h['messages'])) for v in H.values() for h in v]
    dc = D.Decon(extra_holdout_texts=htexts)
    res = dc.check([D.core(utext(r['messages'])) for r in rows]) if rows else []
    keep_r, keep_m, drops = [], [], collections.Counter()
    for r, m, (drop, why, _) in zip(rows, metas, res):
        if drop: drops[f"{m['family']}: {why.split(' (')[0]}"] += 1; stats[m['family']]['decon_drop'] += 1; continue
        keep_r.append(r); keep_m.append(m)
    # holdout itself vs public evals + showcase
    dch = D.Decon(); hres = dch.check(htexts) if htexts else []; hdrop = sum(1 for d, _, _ in hres if d)
    os.makedirs(f'{LF}/final', exist_ok=True); os.makedirs(f'{LF}/eval_holdout', exist_ok=True)
    with open(f'{LF}/final/sft_longform.jsonl', 'w') as f:
        for r in keep_r: f.write(json.dumps(r, ensure_ascii=False) + '\n')
    with open(f'{LF}/final/meta_longform.jsonl', 'w') as f:
        for m in keep_m: f.write(json.dumps(m, ensure_ascii=False) + '\n')
    i = 0; hkept = {}
    for code, v in H.items():
        ok = []
        for h in v:
            if not hres[i][0]: ok.append(h)
            i += 1
        hkept[code] = len(ok)
        with open(f'{LF}/eval_holdout/{code.lower()}_holdout.jsonl', 'w') as f:
            for h in ok: f.write(json.dumps(h, ensure_ascii=False) + '\n')
    fams = sorted({m['family'] for m in keep_m} | set(stats))
    rep = {'families': {}, 'decon_drops': dict(drops), 'holdout_counts': hkept, 'holdout_decon_drops': hdrop,
           'spend_usd_by_tag': {k: round(v, 4) for k, v in orclient.spend().get('by_tag', {}).items() if k.startswith('lf_')},
           'spend_total_build_usd': round(orclient.spend()['total_usd'], 3)}
    for c in fams:
        ns = [m['n_tokens'] for m in keep_m if m['family'] == c]
        rep['families'][c] = dict(stats[c], kept=len(ns), ge8k=sum(n >= 8000 for n in ns), tok_p50=pct(ns, 0.5), tok_p90=pct(ns, 0.9),
                                  tok_max=max(ns) if ns else None, tok_total=sum(ns),
                                  verify_rate=round(stats[c]['verified'] / max(1, stats[c]['attempted']), 3))
    ns = [m['n_tokens'] for m in keep_m]
    rep['all'] = dict(rows=len(ns), ge8k=sum(n >= 8000 for n in ns), le8k=sum(n < 8000 for n in ns), b8_16=sum(8000 <= n < 15900 for n in ns),
                      b16_24=sum(15900 <= n < 24000 for n in ns), b24_32=sum(24000 <= n <= 32000 for n in ns), over32=sum(n > 32000 for n in ns),
                      tok_p50=pct(ns, .5), tok_p90=pct(ns, .9), tok_max=max(ns) if ns else None, tok_total=sum(ns))
    json.dump(rep, open(f'{LF}/final/LF_REPORT.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
