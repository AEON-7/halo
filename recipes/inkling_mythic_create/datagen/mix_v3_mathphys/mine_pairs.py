#!/usr/bin/env python3
"""SMPO pair mining for PHYS_SIM_V (resumable). For train tasks that PASSED but have no failed script attempt,
sample one more answer from a DIFFERENT license-clean model (temp 0.9) for the same prompt and run it through the
checker; if it FAILS (physics / crash / timeout, with real code) it becomes the 'rejected' for that task.
Output appended to data/sim/attempts_train.jsonl with attempt=9 (never final, never ok -> never SFT)."""
import os, sys, json, random, argparse, time
from concurrent.futures import ThreadPoolExecutor
ROOT = '/workspace/halo/mix_v3_mathphys'; sys.path.insert(0, ROOT + '/gen')
sys.argv_saved = sys.argv; sys.argv = sys.argv[:1] + ['--split', 'train']
import run_sim as R
sys.argv = sys.argv_saved
import orclient, simspecs
ap = argparse.ArgumentParser(); ap.add_argument('--budget', type=float, default=2.5); ap.add_argument('--max', type=int, default=1500)
ap.add_argument('--workers', type=int, default=12); a = ap.parse_args()
by = {}
for l in open(R.OUT):
    r = json.loads(l)
    if 'response' in r: by.setdefault(r['task_id'], []).append(r)
todo = []
for tid, atts in by.items():
    if not any(x['ok'] for x in atts): continue
    if any((not x['ok']) and x['cls'] in ('physics', 'crash', 'timeout') for x in atts): continue
    if any(x['attempt'] == 9 for x in atts): continue
    todo.append(atts)
todo = todo[:a.max]
print(f'[{time.ctime()}] {len(todo)} passing tasks without a rejected', flush=True)
def one(atts):
    if orclient.tag_spend() >= a.budget: return 'budget'
    p = next(x for x in atts if x['ok']); a0 = min(atts, key=lambda x: x['attempt'])
    rng = random.Random(p['task_id'] + 'mine')
    others = [k for k in ('qwen', 'ds', 'mimo') if not p['model'].startswith(orclient.MODELS[k][0].split('/')[0])]
    mk = rng.choice(others)
    msgs = [{'role': 'system', 'content': a0['system']}, {'role': 'user', 'content': a0['prompt']}]
    try:
        txt, info = orclient.chat(msgs, model_key=mk, max_tokens=16000, temperature=0.9,
                                  reasoning=({'max_tokens': 4000} if mk in ('ds', 'mimo') else None))
    except orclient.BudgetExceeded: return 'budget'
    except Exception as e: return 'err'
    code = R.extract_code(txt)
    if not code: ok, det, rt, cls = False, 'no python code block', 0.0, 'nocode'
    else: ok, det, rt, cls = R.execute(code, p['key'], p['params'], simspecs.SPECS[p['key']]['tlimit'])
    R.log(dict(task_id=p['task_id'], split='train', attempt=9, key=p['key'], topic=p['topic'], params=p['params'],
               contract=p['contract'], prompt=a0['prompt'], system=a0['system'], model=info['model'], response=txt,
               ok=False if ok else False, really_passed=ok, cls=('pass_extra' if ok else cls), detail=str(det)[:800],
               runtime=round(rt, 2), usd=info['usd'], final=False, mined=True))
    return 'rejected' if (not ok and cls in ('physics', 'crash', 'timeout')) else ('alsopass' if ok else 'useless')
st = {}
with ThreadPoolExecutor(a.workers) as ex:
    for i, r in enumerate(ex.map(one, todo)):
        st[r] = st.get(r, 0) + 1
        if i % 25 == 0: print(f'[{time.ctime()}] {i+1}/{len(todo)} {st} tag=${orclient.tag_spend():.3f}', flush=True)
print(f'[{time.ctime()}] done {st}', flush=True)
