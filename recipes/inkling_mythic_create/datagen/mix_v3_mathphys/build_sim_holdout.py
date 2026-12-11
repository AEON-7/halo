#!/usr/bin/env python3
"""PHYS_SIM_V holdout eval set (resumable). Different phrasing from training: each request is fully rewritten
by a license-clean LLM (numbers verified preserved; only the output contract is kept verbatim since it is the
grading interface). Every instance is proven solvable by running the reference solver through the checker."""
import os, sys, json, random, re, tempfile, argparse, time, numpy as np
from concurrent.futures import ThreadPoolExecutor
ROOT = '/workspace/halo/mix_v3_mathphys'; sys.path.insert(0, ROOT + '/gen')
import simspecs, refsol, orclient
ap = argparse.ArgumentParser(); ap.add_argument('--n', type=int, default=200); ap.add_argument('--budget', type=float, default=0.8)
args = ap.parse_args()
OUT = f'{ROOT}/eval_holdout/phys_sim_v_holdout.jsonl'
STYLES = ["a terse engineering ticket", "a graduate homework assignment", "an email from a colleague asking for help",
          "a numbered requirements list", "a lab notebook entry describing what needs to be computed",
          "a short request from a research supervisor"]
def nums(s): return sorted(set(re.findall(r'\d+(?:\.\d+)?(?:e[-+]?\d+)?', s)))
def one(i):
    if orclient.tag_spend() >= args.budget: return None
    rng = random.Random(31_000_000 + i)
    key = rng.choice(list(simspecs.SPECS)); task = simspecs.SPECS[key]['build'](rng); p = task['params']
    base = f"Simulate {simspecs.SPECS[key]['topic']}: {task['facts']}."
    for _ in range(2):
        txt, _ = orclient.chat([{'role': 'user', 'content':
            f"Rewrite this simulation request as {rng.choice(STYLES)}. Use completely different sentence structure and "
            f"wording, but keep EVERY number, parameter and requirement exactly. It must still ask the reader to WRITE "
            f"and run a simulation script that computes and logs the same things (do not turn it into a review, do not "
            f"change what is computed, logged or integrated). Do not add requirements, do not solve it, no code. "
            f"Output only the rewritten request.\n\nRequest:\n{base}"}],
            model_key=rng.choice(['ds', 'mimo']), max_tokens=3000, temperature=0.9)
        txt = (txt or '').strip()
        if txt and nums(base) == nums(txt) and '```' not in txt: break
        txt = None
    if not txt: return dict(i=i, ok=False, why='paraphrase lost numbers')
    # faithfulness check by a different model
    v, _ = orclient.chat([{'role': 'user', 'content':
        "Compare the ORIGINAL simulation spec with the REWRITE. Answer YES only if the rewrite asks the reader to write a "
        "simulation that computes, integrates and logs exactly the same things with the same parameters, initial "
        "conditions and durations (style may differ). Otherwise answer NO. Reply with one word.\n\nORIGINAL:\n" + base +
        "\n\nREWRITE:\n" + txt}], model_key='qwen', max_tokens=5, temperature=0.0)
    if not (v or '').strip().upper().startswith('YES'): return dict(i=i, ok=False, why='faithfulness check: ' + (v or '').strip()[:20])
    prompt = txt + f"\n\nSave the log as sim_log.npz with arrays: {task['contract']}."
    try:
        out = refsol.ref(key, p)
        with tempfile.TemporaryDirectory() as td:
            fp = os.path.join(td, 'l.npz'); np.savez(fp, **out); ok, det = simspecs.run_check(key, fp, p)
    except Exception as e:
        ok, det = False, f'ref error {e}'
    return dict(i=i, ok=ok, why=det, row=dict(id=f'psv-hold-{i:04d}', family='PHYS_SIM_V', key=key,
                topic=simspecs.SPECS[key]['topic'], prompt=prompt, params=p, contract=task['contract'],
                tlimit=simspecs.SPECS[key]['tlimit'], reference_check=det))
if __name__ == '__main__':
    have = set()
    if os.path.exists(OUT):
        for l in open(OUT): have.add(json.loads(l)['id'])
    todo = [i for i in range(args.n) if f'psv-hold-{i:04d}' not in have]
    print(f'[{time.ctime()}] holdout: have {len(have)}, todo {len(todo)}', flush=True); st = {}
    with ThreadPoolExecutor(3) as ex:
        for r in ex.map(one, todo):
            if r is None: st['budget'] = st.get('budget', 0) + 1; continue
            st[r['ok']] = st.get(r['ok'], 0) + 1
            if r['ok']:
                with open(OUT, 'a') as f: f.write(json.dumps(r['row']) + '\n')
            else: print('drop', r['i'], r['why'][:120], flush=True)
    print(f'[{time.ctime()}] done {st}', flush=True)
