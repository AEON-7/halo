#!/usr/bin/env python3
"""PHYS_SIM_V worker: detached + resumable.
For each task (spec key, seed): compose a natural prompt -> license-clean model writes explanation+script
-> run headless in a sandbox (timeout, RLIMIT_AS, 1 thread) -> simspecs checker.
On failure: one repair round with the checker message (the generator's own failed attempt becomes the
SMPO 'rejected'). Every attempt is appended to data/sim/attempts.jsonl; done task ids are skipped on restart.
"""
import os, sys, json, time, random, re, hashlib, tempfile, subprocess, resource, threading, traceback, argparse
from concurrent.futures import ThreadPoolExecutor
ROOT = '/workspace/halo/mix_v3_mathphys'; sys.path.insert(0, ROOT + '/gen')
import simspecs, orclient

ap = argparse.ArgumentParser()
ap.add_argument('--split', default='train')            # train | holdout
ap.add_argument('--ntasks', type=int, default=2600)
ap.add_argument('--llm_workers', type=int, default=8)
ap.add_argument('--exec_slots', type=int, default=4)
ap.add_argument('--budget', type=float, default=14.0)  # ledger total at which this worker stops
ap.add_argument('--models', default='qwen,ds,qwen,mimo,ds')
ap.add_argument('--keys', default='')
args = ap.parse_args()
OUT = f'{ROOT}/data/sim/attempts_{args.split}.jsonl'
LOCK = threading.Lock(); EXEC = threading.Semaphore(args.exec_slots)
PY = f'{ROOT}/venv/bin/python'

# weights: emphasise the systems our model failed on in the showcase (double pendulum, LBM, galaxy)
W = {k: 1.0 for k in simspecs.SPECS}
W.update(pendulum2=2.5, lbm=2.0, toomre=2.5, nbody=1.5, kepler=1.3, sph=1.3, wave=1.2, heat=1.2, driven=1.2)

# ---- prompt composition: TRAIN and HOLDOUT use disjoint framings ----
TRAIN_FRAMES = [
 "Write a Python simulation of {topic_l}. {facts}.",
 "I need a headless Python script that simulates {topic_l}: {facts}.",
 "Can you code up a numerical experiment for {topic_l}? Setup: {facts}.",
 "Simulate the following with numpy/scipy. {facts_cap}.",
 "For a computational physics lab, implement {topic_l}. Specifically: {facts}.",
 "Build a small, well-tested simulation. System: {facts}.",
 "Please produce a reproducible Python program for this problem — {facts}.",
 "I'm checking an integrator against physics. Model {topic_l} where {facts}.",
 "Write code to numerically solve this: {facts}. Choose the integrator and timestep sensibly.",
 "Here's a physics simulation task. {facts_cap}. Keep it fast and numerically stable.",
]
HOLD_FRAMES = [
 "Task spec (simulation): {facts}. Deliver one Python file.",
 "Numerical physics exercise on {topic_l}. Requirements — {facts}.",
 "Implement and run: {facts}. The script is graded automatically from its log.",
 "Research-code request: {facts_cap}. Correctness of the physics matters more than speed.",
]
TAILS_TRAIN = ["", " Explain your numerical choices briefly.", " Briefly justify the integrator and step size.",
               " Mention how you checked stability.", ""]
TAILS_HOLD = [" Note any stability constraint you respect.", ""]

SYS = ("You are an expert computational physicist. Answer with (1) a SHORT explanation (3-8 sentences) of the "
       "model equations and numerical method (integrator, timestep/CFL choice, units, what is conserved), then "
       "(2) exactly ONE complete Python 3 script in a ```python block. The script must: run headless with only "
       "numpy and scipy (no plotting, no files other than the log, no input()), finish within {tl} seconds on one "
       "CPU core, and save its results with numpy.savez('sim_log.npz', ...) using EXACTLY these array names and "
       "shapes: {contract}. Use float64. Do not print large arrays.")

def compose(key, task, rng, split):
    topic = simspecs.SPECS[key]['topic']
    frames = HOLD_FRAMES if split == 'holdout' else TRAIN_FRAMES
    tails = TAILS_HOLD if split == 'holdout' else TAILS_TRAIN
    facts = task['facts']
    fr = rng.choice(frames)
    q = fr.format(topic_l=topic, facts=facts, facts_cap=facts[0].upper() + facts[1:]) + rng.choice(tails)
    q += f"\n\nSave the log as sim_log.npz with arrays: {task['contract']}."
    return q

def extract_code(txt):
    m = re.findall(r"```(?:python|py)?\s*\n(.*?)```", txt or '', re.S)
    return max(m, key=len) if m else None

import ctypes, signal
_libc = ctypes.CDLL('libc.so.6', use_errno=True)
def limits():
    resource.setrlimit(resource.RLIMIT_AS, (int(2.5 * 2**30),) * 2)
    os.setsid()
    _libc.prctl(1, signal.SIGTERM)          # PR_SET_PDEATHSIG: die if the worker dies

def execute(code, key, params, tl):
    with EXEC:
        with tempfile.TemporaryDirectory(dir=f'{ROOT}/data/sim') as td:
            open(f'{td}/sim.py', 'w').write(code)
            env = {'PATH': '/usr/bin:/bin', 'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1',
                   'MKL_NUM_THREADS': '1', 'HOME': td, 'MPLBACKEND': 'Agg'}
            t0 = time.time()
            try:
                pr = subprocess.run(['timeout', '-s', 'KILL', str(int(tl) + 5), PY, 'sim.py'], cwd=td, env=env, capture_output=True, text=True,
                                    timeout=tl, preexec_fn=limits)
                rt = time.time() - t0
                if pr.returncode != 0:
                    return False, f'script exited {pr.returncode}: ' + (pr.stderr or '')[-600:], rt, 'crash'
            except subprocess.TimeoutExpired:
                subprocess.run(['pkill', '-9', '-f', f'{td}/sim.py'], capture_output=True)
                return False, f'timed out after {tl}s', time.time() - t0, 'timeout'
            fp = f'{td}/sim_log.npz'
            if not os.path.exists(fp):
                return False, 'no sim_log.npz written', rt, 'nolog'
            ok, det = simspecs.run_check(key, fp, params)
            return ok, det, rt, ('pass' if ok else 'physics')

def done_ids():
    s = set()
    if os.path.exists(OUT):
        for ln in open(OUT):
            try:
                d = json.loads(ln)
                if d.get('final'): s.add(d['task_id'])
            except Exception: pass
    return s

def log(rec):
    with LOCK:
        with open(OUT, 'a') as f: f.write(json.dumps(rec) + '\n')

def run_task(i):
    seed = {'train': 0, 'holdout': 7_000_000}.get(args.split, 9_000_000) + i
    rng = random.Random(seed)
    keys = [k for k in (args.keys.split(',') if args.keys else simspecs.SPECS)]
    key = rng.choices(keys, weights=[W[k] for k in keys])[0]
    task = simspecs.SPECS[key]['build'](rng); params = task['params']; tl = simspecs.SPECS[key]['tlimit']
    prompt = compose(key, task, rng, args.split)
    models = args.models.split(','); mk = models[i % len(models)]
    tid = f'{args.split}-{i:05d}'
    sysmsg = SYS.format(tl=int(tl * 0.6), contract=task['contract'])
    msgs = [{'role': 'system', 'content': sysmsg}, {'role': 'user', 'content': prompt}]
    for attempt in range(2):
        if orclient.tag_spend() >= args.budget:
            return 'budget'
        try:
            txt, info = orclient.chat(msgs, model_key=mk, max_tokens=16000, temperature=0.6,
                                      reasoning=({'max_tokens': 6000} if mk in ('ds', 'mimo') else None))
        except orclient.BudgetExceeded:
            return 'budget'
        except Exception as e:
            log(dict(task_id=tid, attempt=attempt, key=key, error=f'{type(e).__name__}: {e}'[:300], final=False)); return 'err'
        code = extract_code(txt)
        if not code and mk != 'qwen':
            # reasoning model returned no script: fall back to the coder model, same attempt
            try:
                txt, info = orclient.chat(msgs, model_key='qwen', max_tokens=16000, temperature=0.6)
                code = extract_code(txt)
            except orclient.BudgetExceeded:
                return 'budget'
            except Exception:
                pass
        if not code:
            ok, det, rt, cls = False, 'no python code block', 0.0, 'nocode'
        else:
            ok, det, rt, cls = execute(code, key, params, tl)
        final = ok or attempt == 1
        log(dict(task_id=tid, split=args.split, attempt=attempt, key=key, topic=simspecs.SPECS[key]['topic'],
                 params=params, contract=task['contract'], prompt=prompt, system=sysmsg, model=info['model'],
                 response=txt, ok=ok, cls=cls, detail=str(det)[:800], runtime=round(rt, 2),
                 usd=info['usd'], final=final))
        if ok: return 'pass'
        msgs = msgs + [{'role': 'assistant', 'content': txt},
                       {'role': 'user', 'content': f"I ran your script and the automatic physics check failed: "
                        f"{str(det)[:500]}\nFix the physics/numerics. Reply with the complete answer in the same format (short "
                        f"explanation + one full script), written as a fresh answer to the original request: do not "
                        f"mention this feedback, an earlier attempt, or what was fixed."}]
    return 'fail'

if __name__ == '__main__':
    skip = done_ids(); todo = [i for i in range(args.ntasks) if f'{args.split}-{i:05d}' not in skip]
    print(f'[{time.ctime()}] {args.split}: {len(skip)} done, {len(todo)} to go', flush=True)
    stats = {}
    with ThreadPoolExecutor(args.llm_workers) as ex:
        for n_, r in enumerate(ex.map(run_task, todo)):
            stats[r] = stats.get(r, 0) + 1
            if n_ % 20 == 0:
                print(f'[{time.ctime()}] {n_+1}/{len(todo)} {stats} spend=${orclient.spend()["total_usd"]:.3f}', flush=True)
            if r == 'budget':
                print('budget reached; stopping', flush=True); ex.shutdown(wait=False, cancel_futures=True); break
    print(f'[{time.ctime()}] finished {stats}', flush=True)
