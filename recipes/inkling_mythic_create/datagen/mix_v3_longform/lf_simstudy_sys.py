import simspecs
SYS1 = ("You are an expert computational physicist running a small simulation study. Reply with (1) a short plan (model "
        "equations, integrator, step-size choice, how each metric is measured; at most ~12 sentences) and (2) exactly ONE complete "
        "Python 3 script `study.py` in a ```python block. The script must use only numpy and scipy, run headless within {tl} "
        "seconds on one CPU core in total, write the base case log with numpy.savez('sim_log.npz', ...) using EXACTLY: {contract}, "
        "write results.json exactly as specified, and print a compact human-readable summary table. Use float64. No plotting.")
def sys1(r):
    tl = min(600, int(simspecs.SPECS[r['key']]['tlimit'] * 2.5))
    return SYS1.format(tl=int(tl * 0.6), contract=r.get('contract') or '')
import random
TRAIN_KEYS = ['pendulum1', 'heat', 'wave', 'drag', 'charged', 'kepler']
def _contract(task_id):
    i = int(task_id.rsplit('-', 1)[1]); rng = random.Random(3_300_000 + i)
    key = rng.choice(TRAIN_KEYS); return simspecs.SPECS[key]['build'](rng)['contract'], key
_sys1_orig = sys1
def sys1(r):
    if not r.get('contract'):
        c, k = _contract(r['task_id']); assert k == r['key'], (k, r['key']); r = dict(r, contract=c)
    return _sys1_orig(r)
