#!/usr/bin/env python3
"""PORTABLE copy of gen/rewards_v3.py for the v3 GRPO scorer (Modal paths via V3_GEN/MATHGRADE_DIR/PY_SIM).
Checker-based rewards for mix_v3 offline GRPO, same interface as post_sft/stageB/rewards.py:
    reward(row, text, finish="stop", n_tokens=0) -> (reward, info)
Families: math_v (exact sympy equality), phys_v (unit-aware numeric / MC letter), physsim (run script + physics checker).
Use alongside stageB:   import rewards, rewards_v3; rewards.FAM.update(rewards_v3.FAM); rewards.CAP.update(rewards_v3.CAP)
(or call rewards_v3.reward directly). PHYS_SIM execution: fresh temp dir, separate interpreter, timeout, RLIMIT_AS, 1 thread."""
import os, sys, re, json, tempfile, subprocess, resource
V3_GEN = os.environ.get('V3_GEN', '/workspace/halo/mix_v3_mathphys/gen'); sys.path.insert(0, V3_GEN)
sys.path.insert(0, os.environ.get('MATHGRADE_DIR', '/workspace/halo/reasoning_eval'))
from answer_check import last_boxed, strict_equal
import simspecs
PY_SIM = os.environ.get('PY_SIM', '/workspace/halo/mix_v3_mathphys/venv/bin/python')
FENCE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.S)
try:
    import mathgrade as mg; looped = mg.looped
except Exception:
    def looped(text, finish): return finish == 'length'

def _phys_parse():
    import run_phys_helpers as m   # parse_q + mc_ok extracted from run_phys.py (no worker side effects)
    return m
_RP = None

def r_math_v(row, text):
    bx = last_boxed(text)
    return (1.0 if bx is not None and strict_equal(row['answer'], bx) else 0.0), {'pred': bx}

def r_phys_v(row, text):
    global _RP
    if _RP is None: _RP = _phys_parse()
    bx = last_boxed(text)
    if row.get('mc'): ok = _RP.mc_ok(bx, row['letter'], row['gold'], row['unit'], row['tol'])
    else:
        v = _RP.parse_q(bx, row['unit']); ok = v is not None and abs(v - row['gold']) <= row['tol'] * abs(row['gold']) + 1e-15
    return (1.0 if ok else 0.0), {'pred': bx}

import ctypes, signal
_libc = ctypes.CDLL('libc.so.6', use_errno=True)
def _lim():
    resource.setrlimit(resource.RLIMIT_AS, (int(2.5 * 2**30),) * 2); os.setsid(); _libc.prctl(1, signal.SIGTERM)

def r_physsim(row, text):
    ms = FENCE.findall(text or '')
    if not ms: return 0.0, {'err': 'no_code'}
    code = max(ms, key=len)
    with tempfile.TemporaryDirectory() as td:
        open(f'{td}/sim.py', 'w').write(code)
        try:
            r = subprocess.run(['timeout', '-s', 'KILL', str(int(row['tlimit']) + 5), PY_SIM, 'sim.py'], cwd=td, capture_output=True, text=True, timeout=row['tlimit'] + 15,   # > the KILL wrapper's tlimit+5, so the wrapper reaps the child (no orphans)
                               preexec_fn=_lim, env={'PATH': '/usr/bin:/bin', 'OMP_NUM_THREADS': '1',
                                                    'OPENBLAS_NUM_THREADS': '1', 'HOME': td, 'MPLBACKEND': 'Agg'})
        except subprocess.TimeoutExpired:
            return 0.05, {'err': 'timeout'}
        if r.returncode != 0: return 0.05, {'err': 'crash', 'stderr': r.stderr[-200:]}
        fp = f'{td}/sim_log.npz'
        if not os.path.exists(fp): return 0.1, {'err': 'no_log'}
        ok, det = simspecs.run_check(row['key'], fp, row['params'])
        # 1.0 = physics verified; 0.3 = runs + logs but fails a physics check (shapes/NaN/conservation/accuracy)
        return (1.0 if ok else 0.3), {'check': str(det)[:200]}

FAM = {'math_v': r_math_v, 'phys_v': r_phys_v, 'physsim': r_physsim}
CAP = {'math_v': 3072, 'phys_v': 2048, 'physsim': 6144}   # physsim gen budget 8192; penalty ramps from 6144 (0.1 at 8192)

def reward(row, text, finish='stop', n_tokens=0):
    fam = row['family']
    if looped(text or '', finish): return -1.0, {'penalty': 'loop_or_truncated', 'finish': finish}
    base, info = FAM[fam](row, text)
    cap = CAP[fam]; pen = 0.3 * min(1.0, (n_tokens - cap) / cap) if n_tokens > cap else 0.0
    return round(base - pen, 4), dict(info, length_pen=round(pen, 4))
