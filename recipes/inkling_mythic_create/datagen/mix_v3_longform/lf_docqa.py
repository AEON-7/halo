"""Family D: long-document QA (10K-30K token inputs). Docs: CPython stdlib source (PSF-2.0) or synthetic logbooks /
datasheets generated here. Every gold answer comes from the AST or from the generator, never from a model."""
import os, sys, json, re, ast, random, glob, argparse, math
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
from lfcommon import *  # noqa
ap = argparse.ArgumentParser(); ap.add_argument('--split', default='train'); ap.add_argument('--n', type=int, default=300)
ap.add_argument('--workers', type=int, default=6); ap.add_argument('--budget', type=float, default=1.2)
args = ap.parse_args()
OUT = f'{LF}/data/docqa_{args.split}.jsonl'
STDLIB = '/usr/lib/python3.13'
_mods = sorted(p for p in glob.glob(f'{STDLIB}/*.py') + glob.glob(f'{STDLIB}/*/*.py')
               if '/test' not in p and '/idlelib/' not in p and '/site-packages' not in p and os.path.getsize(p) > 30000)
HOLD_MODS = set(_mods[3::10])           # ~10% of modules held out, disjoint from train
def modpool(split): return [m for m in _mods if (m in HOLD_MODS) == (split == 'holdout')]

def norm(s):
    s = s.strip().strip('`').strip().rstrip('.').strip()
    s = re.sub(r"^['\"](.*)['\"]$", r"\1", s)
    return re.sub(r'\s+', '', s)

# ------------------------------------------------------------------ pysrc
def pysrc_doc(rng, split, target):
    for _ in range(40):
        path = rng.choice(modpool(split)); src = open(path, encoding='utf-8', errors='replace').read()
        try: tree = ast.parse(src)
        except SyntaxError: continue
        lines = src.splitlines(keepends=True); body = tree.body
        if ntok(src) < target * 0.6: continue
        # contiguous run of top-level nodes whose text is ~target tokens
        st = rng.randrange(0, max(1, len(body) // 3)); en = st; txt = ''
        while en < len(body):
            seg_end = body[en + 1].lineno - 1 if en + 1 < len(body) else len(lines)
            cand = ''.join(lines[body[st].lineno - 1 - (len(body[st].decorator_list) if hasattr(body[st], 'decorator_list') else 0): seg_end])
            if ntok(cand) > target: break
            txt = cand; en += 1
        if ntok(txt) < max(9000, target * 0.7): continue
        try: sub = ast.parse(txt)
        except SyntaxError: continue
        rel = os.path.relpath(path, STDLIB)
        return rel, txt, sub
    return None

def func_items(tree):
    items = []
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)): items.append((n.name, n, None))
        if isinstance(n, ast.ClassDef):
            for m in n.body:
                if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)): items.append((f'{n.name}.{m.name}', m, n))
    return items

def nparams(f):
    a = f.args
    return len(a.posonlyargs) + len(a.args) + len(a.kwonlyargs) + (a.vararg is not None) + (a.kwarg is not None)

def defaults(f):
    a = f.args; pos = a.posonlyargs + a.args; out = []
    for p, d in zip(pos[len(pos) - len(a.defaults):], a.defaults): out.append((p.arg, ast.unparse(d)))
    for p, d in zip(a.kwonlyargs, a.kw_defaults):
        if d is not None: out.append((p.arg, ast.unparse(d)))
    return out

QT_TRAIN = {
 'default': "In `{q}`, what is the default value of the parameter `{p}`?",
 'nparams': "How many parameters does `{q}` declare? Count every name in its signature, including `self`/`cls`, `*args` and `**kwargs`.",
 'bases': "Which base class(es) does class `{c}` inherit from, exactly as written in its class statement? (Answer `none` if it has none.)",
 'nmeth': "How many methods (def/async def statements directly in the class body) does class `{c}` define in this excerpt?",
 'const': "What value is assigned to the module-level name `{n}`? Give it exactly as written.",
 'raises': "Which exception class(es) does `{q}` raise directly with a `raise` statement in its own body? List the class names, comma-separated.",
 'who': "Exactly one function or method in this excerpt has a parameter named `{p}` whose default is `{v}`. Which one? Give its qualified name (`Class.method` or `function`).",
}
QT_HOLD = {
 'default': "Default for argument `{p}` of `{q}`?",
 'nparams': "Parameter count (all kinds, self/cls included) of `{q}`?",
 'bases': "Parent class list of `{c}` (or `none`)?",
 'nmeth': "Number of methods defined in the body of `{c}`?",
 'const': "Literal bound to top-level `{n}`?",
 'raises': "Exception classes raised directly inside `{q}`?",
 'who': "Locate the unique callable with parameter `{p}` defaulting to `{v}` (qualified name).",
}
def pysrc_questions(sub, rng, split, k):
    QT = QT_HOLD if split == 'holdout' else QT_TRAIN
    fi = func_items(sub); qs = []
    classes = [n for n in sub.body if isinstance(n, ast.ClassDef)]
    consts = [n for n in sub.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
              and isinstance(n.value, ast.Constant) and len(ast.unparse(n.value)) < 60]
    allp = {}
    for q, f, _ in fi:
        for p, v in defaults(f): allp.setdefault((p, v), []).append(q)
    short = {}
    for q, _, _ in fi: short.setdefault(q.split('.')[-1], []).append(q)
    cands = []
    for q, f, _ in fi:
        for p, v in defaults(f):
            if len(v) < 50: cands.append(('default', dict(q=q, p=p), v, f.lineno))
        cands.append(('nparams', dict(q=q), str(nparams(f)), f.lineno))
        r = sorted({ast.unparse(x.exc.func if isinstance(x.exc, ast.Call) else x.exc).split('.')[-1]
                    for x in ast.walk(f) if isinstance(x, ast.Raise) and x.exc is not None
                    and isinstance(x.exc.func if isinstance(x.exc, ast.Call) else x.exc, (ast.Name, ast.Attribute))})
        inner = any(isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)) for x in ast.walk(f) if x is not f)
        r = [x for x in r if x[:1].isupper()]
        if r and not inner: cands.append(('raises', dict(q=q), ','.join(r), f.lineno))
    for c in classes:
        cands.append(('bases', dict(c=c.name), ','.join(ast.unparse(b) for b in c.bases) or 'none', c.lineno))
        cands.append(('nmeth', dict(c=c.name), str(sum(isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) for m in c.body)), c.lineno))
    for n in consts:
        nm = n.targets[0].id
        if sum(1 for m in consts if m.targets[0].id == nm) == 1:
            cands.append(('const', dict(n=nm), ast.unparse(n.value), n.lineno))
    for (p, v), qq in allp.items():
        if len(qq) == 1 and len(v) < 40 and len(short[qq[0].split('.')[-1]]) == 1:
            cands.append(('who', dict(p=p, v=v), qq[0], 0))
    # unique (class names / quals can repeat across overloads) and spread over depth
    seen = set(); uc = []
    for c in cands:
        key = (c[0], json.dumps(c[1], sort_keys=True))
        if key in seen: continue
        seen.add(key); uc.append(c)
    dup_names = {q for q, _ in [(q, 0) for q, _, _ in fi] if sum(1 for x, _, _ in fi if x == q) > 1}
    uc = [c for c in uc if c[1].get('q') not in dup_names]
    if len(uc) < k: return None
    uc.sort(key=lambda c: c[3]); kinds_used = {}
    picks = []
    for j in range(k):
        lo, hi = j * len(uc) // k, (j + 1) * len(uc) // k
        pool = [c for c in uc[lo:hi] if kinds_used.get(c[0], 0) < 2] or uc[lo:hi]
        c = rng.choice(pool); kinds_used[c[0]] = kinds_used.get(c[0], 0) + 1; picks.append(c)
    return [dict(kind=c[0], q=QT[c[0]].format(**c[1]), gold=c[2]) for c in picks]

def check_pysrc(kind, ans, gold):
    a, g = norm(ans), norm(gold)
    if kind in ('bases', 'raises'):
        A = {norm(x).split('.')[-1] if kind == 'raises' else norm(x) for x in re.split(r',|\band\b', ans) if norm(x)}
        G = {norm(x) for x in gold.split(',')}
        return A == G
    if kind == 'who':
        return a == g or (a.split('.')[-1] == g.split('.')[-1])
    if kind in ('nparams', 'nmeth'):
        m = re.search(r'-?\d+', a); return bool(m) and m.group() == g
    return a == g or a.replace('"', "'") == g.replace('"', "'")

# ------------------------------------------------------------------ synthetic logbook (train) / datasheet (holdout)
SURN = ['Okafor', 'Lindqvist', 'Haddad', 'Moreau', 'Tanaka', 'Novak', 'Ibarra', 'Chen', 'Sørensen', 'Mensah', 'Petrov', 'Gallo']
NOTES = ['stable baseline', 'slight drift after warm-up', 'contact re-seated before run', 'fan noise noted', 'humidity elevated',
         'reference cell swapped', 'cable strain relief added', 'calibration offset applied', 'probe cleaned with IPA',
         'short settling time', 'repeat of previous condition', 'nitrogen purge on', 'enclosure lid open briefly', 'nominal']
def logbook(rng, target):
    ops = rng.sample(SURN, 5); samples = [f'S-{rng.randint(10, 99)}' for _ in range(6)]; samples = sorted(set(samples))
    runs = []; rid = rng.randint(100, 400); day = rng.randint(0, 200); text = []
    title = f"Laboratory logbook — four-probe I-V characterisation, bench {rng.choice('ABCDEFG')}{rng.randint(1,9)}"
    text.append(f"# {title}\n\nThis logbook records routine current-voltage measurements. Each run lists sample, applied bias, stage "
                f"temperature and measured current. Corrections entered later supersede the original value for that run.\n")
    corrections = {}
    while True:
        day += rng.randint(1, 3); d = f"2025-{1 + (day // 28) % 12:02d}-{1 + day % 28:02d}"
        op = rng.choice(ops); amb = round(rng.uniform(19.5, 24.5), 1)
        text.append(f"\n## {d}\nOperator: {op}. Ambient {amb} °C.\n")
        for _ in range(rng.randint(3, 7)):
            rid += 1; s = rng.choice(samples); v = round(rng.choice([0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0]), 2)
            T = round(rng.uniform(280, 340), 1); I = round(v / rng.uniform(80, 400) * 1000, 2)
            r = dict(run=f'R-{rid:04d}', date=d, op=op, sample=s, V=v, T=T, I=I)
            runs.append(r)
            text.append(f"- Run {r['run']}: sample {s}, bias {v:.2f} V, stage {T:.1f} K, current {I:.2f} mA; {rng.choice(NOTES)}.\n")
        if len(runs) > 8 and rng.random() < 0.25:
            r = rng.choice(runs[:-3]); newI = round(r['I'] * rng.uniform(0.9, 1.1), 2)
            corrections[r['run']] = newI; r['I'] = newI
            text.append(f"- Correction: run {r['run']} current re-measured; the correct value is {newI:.2f} mA (supersedes earlier entry).\n")
        doc = ''.join(text)
        if len(doc) > target * 3.2 and ntok(doc) > target: break
    return doc, runs, corrections, ops, samples

def logbook_questions(runs, corrections, ops, samples, rng, k):
    qs = []; n = len(runs)
    def at(fr): return runs[min(n - 1, int(fr * n))]
    deep = [rng.uniform(0.02, 0.2), rng.uniform(0.4, 0.6), rng.uniform(0.8, 0.98)]
    r = at(deep[0]); qs.append(dict(kind='num', q=f"What stage temperature (K) was recorded for run {r['run']}?", gold=r['T'], tol=0.051))
    r = at(deep[1]); qs.append(dict(kind='str', q=f"On which date (YYYY-MM-DD) was run {r['run']} performed, and by which operator? Answer as `date, operator`.", gold=f"{r['date']},{r['op']}"))
    r = at(deep[2]); qs.append(dict(kind='num', q=f"Using the measured current (after any correction), what is the resistance V/I of run {r['run']} in ohms, to one decimal place?", gold=round(r['V'] / (r['I'] / 1000), 1), tol=0.15))
    if corrections:
        c = rng.choice(list(corrections)); qs.append(dict(kind='num', q=f"What is the valid current (mA) for run {c}?", gold=corrections[c], tol=0.006))
    d = rng.choice(sorted({x['date'] for x in runs})); sel = [x['I'] for x in runs if x['date'] == d]
    qs.append(dict(kind='num', q=f"What is the mean current (mA, corrections applied) over all runs dated {d}? Give 3 decimals.", gold=round(sum(sel) / len(sel), 3), tol=0.0025))
    o = rng.choice(ops); s = rng.choice(samples); thr = rng.choice([2.0, 2.5, 3.0])
    qs.append(dict(kind='int', q=f"How many runs did {o} perform on sample {s} with bias strictly above {thr} V?", gold=sum(1 for x in runs if x['op'] == o and x['sample'] == s and x['V'] > thr)))
    top = max(runs, key=lambda x: x['T'])
    if sum(1 for x in runs if x['T'] == top['T']) == 1:
        qs.append(dict(kind='str', q="Which run recorded the highest stage temperature? Give the run ID.", gold=top['run']))
    rng.shuffle(qs); return qs[:k]

CAT = ['thin-film resistor', 'MLCC capacitor', 'thermistor', 'photodiode', 'Hall sensor', 'shunt resistor', 'ferrite bead', 'TVS diode']
MFR = ['Arvenna', 'Brightmoor', 'Calderic', 'Dunholt', 'Eskerfield', 'Fenwray']
def datasheet(rng, target):
    parts = []; text = [f"# Component catalogue, revision {rng.randint(2, 9)}.{rng.randint(0, 9)}\n\nAll parts below are stocked items. "
                        "Ratings are at 25 °C. Price tier A is cheapest. Discontinued parts are marked EOL.\n"]
    pid = rng.randint(1000, 5000)
    while True:
        c = rng.choice(CAT); pid += rng.randint(1, 9); m = rng.choice(MFR)
        p = dict(pn=f"{c.split()[0][:3].upper()}-{pid}", cat=c, mfr=m, rating=round(rng.uniform(0.1, 50), 2),
                 tol=rng.choice([0.1, 0.5, 1, 2, 5, 10]), tier=rng.choice('ABCD'), stock=rng.randint(0, 9000), eol=rng.random() < 0.1,
                 temp=rng.choice([85, 105, 125, 150]))
        parts.append(p)
        text.append(f"\n### {p['pn']} — {c}{' (EOL)' if p['eol'] else ''}\nManufacturer: {m}. Nominal rating {p['rating']} (unit per family). "
                    f"Tolerance ±{p['tol']}%. Max operating temperature {p['temp']} °C. Price tier {p['tier']}. Units in stock: {p['stock']}.\n")
        doc = ''.join(text)
        if len(doc) > target * 3.2 and ntok(doc) > target: break
    return doc, parts

def datasheet_questions(parts, rng, k):
    n = len(parts); qs = []
    p = parts[int(rng.uniform(0.02, 0.2) * n)]; qs.append(dict(kind='int', q=f"Stock count for {p['pn']}?", gold=p['stock']))
    p = parts[int(rng.uniform(0.4, 0.6) * n)]; qs.append(dict(kind='str', q=f"Maker of {p['pn']}?", gold=p['mfr']))
    p = parts[int(rng.uniform(0.8, 0.98) * n)]; qs.append(dict(kind='num', q=f"Max operating temperature (°C) of {p['pn']}?", gold=p['temp'], tol=0.01))
    c = rng.choice(CAT); m0 = rng.choice(MFR); qs.append(dict(kind='int', q=f"Total units in stock across non-EOL {c} parts made by {m0}?", gold=sum(x['stock'] for x in parts if x['cat'] == c and x['mfr'] == m0 and not x['eol'])))
    m = rng.choice(MFR); qs.append(dict(kind='int', q=f"Count of {m} parts in price tier A?", gold=sum(1 for x in parts if x['mfr'] == m and x['tier'] == 'A')))
    qs.append(dict(kind='int', q="How many parts are marked EOL?", gold=sum(x['eol'] for x in parts)))
    rng.shuffle(qs); return qs[:k]

def check_generic(kind, ans, gold, tol=None):
    if kind == 'int':
        m = re.findall(r'-?\d[\d,]*', ans); return bool(m) and int(m[0].replace(',', '')) == int(gold)
    if kind == 'num':
        m = re.findall(r'-?\d+(?:\.\d+)?', ans.replace(',', '')); return bool(m) and abs(float(m[0]) - float(gold)) <= tol
    a = re.sub(r'[\s`*.]', '', ans).lower(); g = re.sub(r'[\s`*.]', '', str(gold)).lower()
    return a == g or a.replace(',', '') == g.replace(',', '')

def check(qd, ans):
    if qd['family'] == 'pysrc': return check_pysrc(qd['kind'], ans, qd['gold'])
    return check_generic(qd['kind'], ans, qd['gold'], qd.get('tol'))

SYS = ("You answer questions about a long document supplied by the user. Read carefully, ground every answer in the text, "
       "and keep reasoning proportionate. Format: for each question write a short paragraph `**Q<k>.**` with the answer and the "
       "evidence (quote the relevant line or show the small computation). Then finish with a section `## Answers` containing "
       "exactly one line per question in the form `Q<k>: <answer>` with nothing else on the line.")
INTROS_TRAIN = {
 'pysrc': ["Below is an excerpt of the Python source file `{rel}` from the CPython standard library. Answer the questions after it.",
           "Here is part of the CPython stdlib module `{rel}`. Use only this excerpt to answer.",
           "I'm reviewing the code below (`{rel}`, CPython). Please answer my questions about it."],
 'logbook': ["Below is a lab logbook. Answer the questions that follow, applying any corrections recorded in the log.",
             "Here is our measurement log. I need some facts and numbers pulled from it."],
}
INTROS_HOLD = {'pysrc': ["Source listing ({rel}). Questions follow the listing."], 'datasheet': ["Catalogue extract follows; answer from it only."]}

def build(i, split):
    rng = random.Random((7_700_000 if split == 'holdout' else 1_100_000) + i)
    target = rng.choice([9500, 12000, 15000, 18000, 22000, 26000]) if rng.random() < 0.85 else rng.randint(9000, 27000)
    fam = (rng.choice(['pysrc', 'datasheet']) if split == 'holdout' else rng.choices(['pysrc', 'logbook'], [0.6, 0.4])[0])
    k = rng.randint(6, 8)
    if fam == 'pysrc':
        got = pysrc_doc(rng, split, target)
        if not got: return None
        rel, doc, sub = got; qs = pysrc_questions(sub, rng, split, k)
        if not qs: return None
        lic = 'PSF-2.0 (CPython stdlib source)'; fence = f"```python\n{doc}```"; meta = dict(file=rel)
    elif fam == 'logbook':
        doc, runs, corr, ops, samples = logbook(rng, target); qs = logbook_questions(runs, corr, ops, samples, rng, k)
        lic = 'synthetic (generated by this build, CC0)'; fence = doc; meta = dict(n_runs=len(runs)); rel = ''
    else:
        doc, parts = datasheet(rng, target); qs = datasheet_questions(parts, rng, k)
        lic = 'synthetic (generated by this build, CC0)'; fence = doc; meta = dict(n_parts=len(parts)); rel = ''
    for q in qs: q['family'] = fam
    intro = rng.choice((INTROS_HOLD if split == 'holdout' else INTROS_TRAIN)[fam]).format(rel=rel)
    qtxt = '\n'.join(f"Q{j+1}. {q['q']}" for j, q in enumerate(qs))
    user = f"{intro}\n\n{fence}\n\nQuestions:\n{qtxt}" if rng.random() < 0.8 or split == 'holdout' else f"Questions:\n{qtxt}\n\n{intro}\n\n{fence}"
    return dict(task_id=f'docqa-{split}-{i:05d}', split=split, fam=fam, license=lic, meta=meta, user=user, questions=qs,
                doc_tokens=ntok(fence))

def parse_answers(txt):
    sec = txt.split('## Answers')[-1] if '## Answers' in txt else ''
    return {int(m.group(1)): m.group(2).strip() for m in re.finditer(r'(?m)^\s*\**Q(\d+)\**\s*[:.]\s*(.+?)\s*$', sec)}

def run(i):
    t = build(i, args.split)
    if t is None: return 'skip'
    if args.split == 'holdout':
        append(OUT, dict(t, final=True)); return 'hold'
    msgs = [{'role': 'system', 'content': SYS}, {'role': 'user', 'content': t['user']}]
    for attempt, mk in enumerate(['ds', 'mimo']):
        if orclient.tag_spend() >= args.budget: return 'budget'
        try:
            txt, info = orclient.chat(msgs, model_key=mk, max_tokens=7000, temperature=0.3, reasoning={'max_tokens': 2500})
        except orclient.BudgetExceeded: return 'budget'
        except Exception as e:
            append(OUT, dict(task_id=t['task_id'], attempt=attempt, error=str(e)[:300], final=False)); continue
        ans = parse_answers(txt or ''); res = [bool(ans.get(j + 1)) and check(q, ans[j + 1]) for j, q in enumerate(t['questions'])]
        ok = all(res) and len(ans) == len(t['questions'])
        final = ok or attempt == 1
        append(OUT, dict(t, attempt=attempt, model=info['model'], response=txt, parsed=ans, per_q=res, ok=ok, usd=info['usd'], final=final))
        if ok: return 'pass'
    return 'fail'

if __name__ == '__main__':
    os.environ.setdefault('ORTAG', 'lf_docqa')
    skip = done_ids(OUT); todo = [i for i in range(args.n) if f'docqa-{args.split}-{i:05d}' not in skip]
    print(f'{args.split}: {len(skip)} done, {len(todo)} todo', flush=True); st = {}
    with ThreadPoolExecutor(args.workers) as ex:
        for n_, r in enumerate(ex.map(run, todo)):
            st[r] = st.get(r, 0) + 1
            if n_ % 10 == 0: print(n_, st, f"tag=${orclient.tag_spend():.3f} total=${orclient.spend()['total_usd']:.3f}", flush=True)
            if r == 'budget': ex.shutdown(wait=False, cancel_futures=True); break
    print('DONE', st, flush=True)
