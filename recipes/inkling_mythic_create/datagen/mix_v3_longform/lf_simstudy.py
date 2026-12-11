"""Family B: full simulation studies (multi-turn). Turn 1: study script (base case + sweep). We RUN it: base log must pass the
hidden PHYS_SIM_V checker and every sweep value must match an independent reference. Turn 2 carries the ACTUAL output; the
report's numbers must trace to that output / references. Turn 3: convergence follow-up, same verification."""
import os, sys, json, re, random, argparse, math, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from lfcommon import *  # noqa
import simspecs  # noqa: E402
from scipy.special import ellipk
from scipy.integrate import solve_ivp
ap = argparse.ArgumentParser(); ap.add_argument('--split', default='train'); ap.add_argument('--n', type=int, default=300)
ap.add_argument('--workers', type=int, default=4); ap.add_argument('--budget', type=float, default=1.5)
args = ap.parse_args()
OUT = f'{LF}/data/simstudy_{args.split}.jsonl'

def drag_ref(p, k):
    m, g, v0, a = p['mass'], p['g'], p['v0'], math.radians(p['ang'])
    f = lambda t, s: [s[2], s[3], -k / m * math.hypot(s[2], s[3]) * s[2], -g - k / m * math.hypot(s[2], s[3]) * s[3]]
    ev = lambda t, s: s[1]; ev.terminal = True; ev.direction = -1
    r = solve_ivp(f, [0, 100], [0, 0, v0 * math.cos(a), v0 * math.sin(a)], events=ev, rtol=1e-11, atol=1e-12, dense_output=True)
    return dict(range=float(r.y_events[0][0][0]), flight_time=float(r.t_events[0][0]))

def hoh(mu, r1, r2):
    a = (r1 + r2) / 2; dv1 = math.sqrt(mu / r1) * (math.sqrt(2 * r2 / (r1 + r2)) - 1); dv2 = math.sqrt(mu / r2) * (1 - math.sqrt(2 * r1 / (r1 + r2)))
    return dict(dv_total=dv1 + dv2, transfer_time=math.pi * math.sqrt(a ** 3 / mu))

def r3(x, n=3): return float(f'{x:.{n}g}')
# key -> builder(params, rng) -> dict(param, values, metrics{name: description}, ref(v)->{metric: value}, tol{metric: rel}, mono)
def sw_pendulum1(p, r):
    vals = sorted({round(r.uniform(0.15, 0.4), 3), round(r.uniform(0.6, 1.0), 3), round(r.uniform(1.2, 1.7), 3), round(r.uniform(1.9, 2.3), 3), round(r.uniform(2.4, 2.8), 3)})
    w0 = math.sqrt(p['g'] / p['L'])
    return dict(param='theta0', unit='rad', values=vals, metrics={'period': 'oscillation period in s measured from the simulated motion (e.g. from successive zero crossings of theta), not from a formula'},
                ref=lambda v: {'period': 4 * ellipk(math.sin(v / 2) ** 2) / w0}, tol={'period': 0.005})
def sw_heat(p, r):
    vals = sorted({r3(p['alpha'] * f) for f in (0.5, 0.75, 1.0, 1.5, 2.0)})
    return dict(param='alpha', unit='m^2/s', values=vals, metrics={'decay_rate': 'exponential decay rate (1/s) of the solution amplitude, fitted from the simulated snapshots'},
                ref=lambda v: {'decay_rate': v * (math.pi / p['L']) ** 2}, tol={'decay_rate': 0.02})
def sw_wave(p, r):
    vals = sorted({r3(p['c'] * f) for f in (0.6, 0.8, 1.0, 1.25, 1.5)})
    return dict(param='c', unit='m/s', values=vals, metrics={'period': 'oscillation period in s of the midpoint displacement u(L/2,t), measured from the simulation (run each sweep case for at least two periods)'},
                ref=lambda v: {'period': 2 * p['L'] / v}, tol={'period': 0.01})
def sw_drag(p, r):
    k0 = p['k']; vals = sorted({0.0, r3(k0 * 0.5), r3(k0), r3(k0 * 2), r3(k0 * 4)})
    return dict(param='k', unit='kg/m', values=vals, metrics={'range': 'horizontal distance in m at the return to y=0 (interpolate the crossing)', 'flight_time': 'time of flight in s to the return to y=0 (interpolated)'},
                ref=lambda v: drag_ref(p, v), tol={'range': 0.005, 'flight_time': 0.005})
def sw_charged(p, r):
    vals = sorted({r3(p['E'] * f) for f in (0.25, 0.5, 1.0, 1.5, 2.0)})
    return dict(param='E', unit='V/m', values=vals, metrics={'drift_vy': 'guiding-centre drift velocity along y in m/s, i.e. the y-velocity averaged over an integer number of gyro-periods'},
                ref=lambda v: {'drift_vy': -v / p['B']}, tol={'drift_vy': 0.02})
def sw_kepler(p, r):
    vals = [50, 100, 200, 400, 800]
    return dict(param='steps_per_orbit', unit='', values=vals, metrics={'max_rel_energy_error': 'maximum |E(t)-E0|/|E0| over 5 orbits with the symplectic integrator at that step count'},
                ref=None, tol=None, mono='max_rel_energy_error')
def sw_hohmann(p, r):
    vals = sorted({r3(p['r1'] * f) for f in (1.5, 2.5, 4.0, 6.0, 9.0)})
    return dict(param='r2', unit='', values=vals, metrics={'dv_total': 'total delta-v |dv1|+|dv2| of the transfer measured from the simulated velocity jumps', 'transfer_time': 'coast time of the transfer half-ellipse'},
                ref=lambda v: hoh(p['mu'], p['r1'], v), tol={'dv_total': 0.005, 'transfer_time': 0.005})
def sw_schrod(p, r):
    vals = sorted({r3(p['sigma'] * f) for f in (0.5, 0.75, 1.0, 1.5, 2.0)})
    T = p['T']
    return dict(param='sigma', unit='', values=vals, metrics={'final_width': 'standard deviation of |psi|^2 in x at the final time, computed from the simulated wavefunction'},
                ref=lambda v: {'final_width': math.sqrt(v ** 2 / 2 + T ** 2 / (2 * v ** 2))}, tol={'final_width': 0.01})
SWEEPS = dict(pendulum1=sw_pendulum1, heat=sw_heat, wave=sw_wave, drag=sw_drag, charged=sw_charged, kepler=sw_kepler,
              hohmann=sw_hohmann, schrod=sw_schrod)
TRAIN_KEYS = ['pendulum1', 'heat', 'wave', 'drag', 'charged', 'kepler']; HOLD_KEYS = ['hohmann', 'schrod']

SYS1 = ("You are an expert computational physicist running a small simulation study. Reply with (1) a short plan (model "
        "equations, integrator, step-size choice, how each metric is measured; at most ~12 sentences) and (2) exactly ONE complete "
        "Python 3 script `study.py` in a ```python block. The script must use only numpy (2.x: np.trapz is removed, use np.trapezoid) and scipy, run headless within {tl} "
        "seconds on one CPU core in total, write the base case log with numpy.savez('sim_log.npz', ...) using EXACTLY: {contract}, "
        "write results.json exactly as specified, and print a compact human-readable summary table. Use float64. No plotting.")
STUDY_TRAIN = ["Run a small simulation study. Base case: {facts}.\n\nThen sweep {param} over {values} (keep everything else at the base values), measuring for each run: {mlist}.",
               "I want a parameter study of {topic}. Base configuration — {facts}.\n\nSweep: {param} ∈ {values}. For every sweep point measure {mlist}.",
               "Please set up a computational experiment on {topic}: {facts}. After the base run, vary {param} through {values} and record {mlist}."]
STUDY_HOLD = ["Study spec. System: {facts}. Sweep variable {param}: {values}. Observables per point: {mlist}."]
JSON_SPEC = ("\n\nWrite results.json as {{\"base\": {{...a few scalar diagnostics of the base run...}}, \"sweep\": [{{\"{param}\": value, {mkeys}}}, ...]}} "
             "with one entry per sweep value in the order given, numbers as plain floats.")
REPORT_TRAIN = ["I ran study.py. Here is exactly what it produced.\n\nstdout:\n```\n{stdout}\n```\n\nresults.json:\n```json\n{res}\n```\n\n"
                "Write the study report: setup, method and numerical checks, a results table, comparison with the analytic or "
                "expected behaviour (derive the expected scaling), a short error discussion, and conclusions. Quote measured numbers "
                "exactly as they appear above; if you compute a derived number, show the computation.",
                "Output of the run is below.\n\n```\n{stdout}\n```\n\nresults.json:\n```json\n{res}\n```\n\nNow write it up as a concise technical report "
                "(sections: Setup, Method, Results with a table, Theory comparison, Numerical error, Conclusion). Use only the numbers shown, "
                "or derived ones whose calculation you show."]
REPORT_HOLD = ["Run log:\n```\n{stdout}\n```\nresults.json:\n```json\n{res}\n```\nProduce the analysis write-up (theory comparison included). Numbers must come from the log."]

def fmt_list(vals): return '[' + ', '.join(str(v) for v in vals) + ']'

def build(i, split):
    rng = random.Random((7_950_000 if split == 'holdout' else 3_300_000) + i)
    key = rng.choice(HOLD_KEYS if split == 'holdout' else TRAIN_KEYS)
    task = simspecs.SPECS[key]['build'](rng); p = task['params']; sw = SWEEPS[key](p, rng)
    mlist = '; '.join(f"`{k}` = {v}" for k, v in sw['metrics'].items())
    fr = rng.choice(STUDY_HOLD if split == 'holdout' else STUDY_TRAIN)
    user = fr.format(facts=task['facts'], topic=simspecs.SPECS[key]['topic'], param=f"`{sw['param']}`", values=fmt_list(sw['values']), mlist=mlist)
    user += JSON_SPEC.format(param=sw['param'], mkeys=', '.join(f'"{k}": value' for k in sw['metrics']))
    user += f"\n\nThe base-case log must be sim_log.npz with arrays: {task['contract']}."
    tl = min(600, int(simspecs.SPECS[key]['tlimit'] * 2.5))
    refs = [sw['ref'](v) for v in sw['values']] if sw['ref'] else None
    return dict(task_id=f'simstudy-{split}-{i:05d}', split=split, key=key, params=p, contract=task['contract'], user=user, tl=tl,
                sweep=dict(param=sw['param'], values=sw['values'], metrics=list(sw['metrics']), refs=refs, tol=sw['tol'], mono=sw.get('mono')))

def extract_code(txt):
    m = re.findall(r"```(?:python|py)?\s*\n(.*?)```", txt or '', re.S)
    good = [b for b in m if 'savez' in b and 'import' in b]
    return max(good or m, key=len) if m else None

def execute(code, t, extra_check=None):
    with tempfile.TemporaryDirectory(dir=f'{LF}/data') as td:
        open(f'{td}/study.py', 'w').write(code)
        rc, so, se, rt, to = run_in(td, [PY, 'study.py'], t['tl'])
        if to: return dict(ok=False, why=f'timeout {t["tl"]}s')
        if rc != 0: return dict(ok=False, why='crash: ' + se[-400:])
        if not os.path.exists(f'{td}/sim_log.npz'): return dict(ok=False, why='no sim_log.npz')
        ok, det = simspecs.run_check(t['key'], f'{td}/sim_log.npz', t['params'])
        if not ok: return dict(ok=False, why='physics: ' + str(det)[:300])
        try: res = json.load(open(f'{td}/results.json'))
        except Exception as e: return dict(ok=False, why=f'results.json: {e}')
        bad = check_sweep(res, t['sweep'])
        if bad: return dict(ok=False, why='sweep: ' + bad)
        if extra_check:
            bad = extra_check(res)
            if bad: return dict(ok=False, why=bad)
        return dict(ok=True, stdout=so, res=res, runtime=rt, checker=str(det)[:300])

def check_sweep(res, sw):
    rows = res.get('sweep') if isinstance(res, dict) else None
    if not isinstance(rows, list) or len(rows) != len(sw['values']): return 'sweep list missing or wrong length'
    for j, (row, v) in enumerate(zip(rows, sw['values'])):
        try:
            if abs(float(row[sw['param']]) - v) > 1e-9 * max(1, abs(v)): return f'row {j} param mismatch'
            for m in sw['metrics']: float(row[m])
        except Exception as e: return f'row {j}: {e}'
        if sw['refs']:
            for m in sw['metrics']:
                g = sw['refs'][j][m]; x = float(row[m])
                if not math.isfinite(x) or abs(x - g) > sw['tol'][m] * abs(g) + 1e-12: return f'row {j} {m}={x:.6g} vs ref {g:.6g}'
    if sw.get('mono'):
        xs = [float(r[sw['mono']]) for r in rows]
        if not (all(b <= a * 1.05 for a, b in zip(xs, xs[1:])) and xs[-1] < xs[0] / 20): return f'{sw["mono"]} not converging: {xs}'
    return None

NUMRE = re.compile(r'(?<![\w.])[-−]?\d+(?:\.\d+)?(?:\s*(?:[eE]|×\s*10\^|\\times\s*10\^)\{?[-−+]?\d+\}?)?')
def to_float(s):
    s = s.replace('−', '-').replace(' ', '')
    m = re.match(r'([-+]?\d+(?:\.\d+)?)(?:(?:[eE]|×10\^|\\times10\^)\{?([-+]?\d+)\}?)?$', s)
    if not m: return None, 0
    base = m.group(1); dec = len(base.split('.')[1]) if '.' in base else 0; ex = int(m.group(2)) if m.group(2) else 0
    sig = len(base.lstrip('-+').replace('.', '').lstrip('0'))
    return float(base) * 10 ** ex, (dec - ex, sig)

def allowed_values(texts, extra):
    vals = list(extra)
    for t in texts:
        for m in NUMRE.finditer(t):
            v, _ = to_float(m.group()); 
            if v is not None: vals.append(v)
    return np.array(vals, dtype=float)

def report_numbers(report):
    body = re.sub(r'```.*?```', '', report, flags=re.S); out = []
    for m in NUMRE.finditer(body):
        v, info = to_float(m.group())
        if v is None: continue
        dec = info[0]; out.append((m.group(), v, 0.5 * 10 ** (-dec) * 1.0001 if dec > -20 else 0, info[1]))
    return out

def theory_values(key, p):
    """quantities a physicist would legitimately quote from the base parameters (so they are not flagged as misquotes)"""
    t = []; g = p.get('g', 9.81)
    if key == 'pendulum1':
        w0 = math.sqrt(p['g'] / p['L']); t += [w0, 2 * math.pi / w0, w0 / (2 * math.pi)]
    if key == 'heat': t += [(math.pi / p['L']) ** 2, p['alpha'] * (math.pi / p['L']) ** 2, 1 / (p['alpha'] * (math.pi / p['L']) ** 2)]
    if key == 'wave': t += [2 * p['L'] / p['c'], math.pi * p['c'] / p['L'], p['c'] / (2 * p['L'])]
    if key == 'drag':
        a = math.radians(p['ang']); t += [p['v0'] ** 2 * math.sin(2 * a) / g, 2 * p['v0'] * math.sin(a) / g, math.sqrt(p['mass'] * g / p['k'])]
    if key == 'charged':
        wc = p['q'] * p['B'] / p['m']; t += [wc, 2 * math.pi / wc, p['E'] / p['B'], p['m'] * p['vperp'] / (p['q'] * p['B'])]
    if key == 'kepler': t += [2 * math.pi * math.sqrt(p['a'] ** 3 / p['GM']), -p['GM'] / (2 * p['a'])]
    return t

def check_report(report, measured, others):
    """measured: the sweep metric values actually produced. others: refs, derived values, theory values, all source numbers.
    Returns a list of problems (empty = verified)."""
    nums = report_numbers(report); probs = []
    meas = np.array(measured, float); oth = np.array(others, float)
    def match(arr, v, tol): return arr.size and bool((np.abs(arr - v) <= tol).any() | (np.abs(np.abs(arr) - abs(v)) <= tol).any())
    for x in measured:          # coverage: each measured value is reported (>=3 sig digits, at printed precision / 0.05%)
        if not any(sig >= 3 and abs(abs(v) - abs(x)) <= max(tol, 5e-4 * abs(x)) for _, v, tol, sig in nums):
            probs.append(f'measured {x:.6g} not reported')
    for s_, v, tol, sig in nums:  # misquote: close to a measured value but matching nothing at its printed precision
        if sig < 3 or v == 0: continue
        near = meas.size and (np.abs(np.abs(meas) - abs(v)) <= 0.03 * np.abs(meas)).any()
        if near and not match(meas, v, max(tol, 5e-4 * abs(v))) and not match(oth, v, max(tol, 5e-4 * abs(v))):
            probs.append(f'misquote {s_}')
    return probs

def derived(res, sw, params):
    """values a careful report may legitimately derive: refs, ratios, relative errors (%), differences"""
    out = list(params.values() if isinstance(params, dict) else [])
    out = [x for x in out if isinstance(x, (int, float))]
    rows = res.get('sweep', [])
    for j, row in enumerate(rows):
        for m in sw['metrics']:
            try: x = float(row[m])
            except Exception: continue
            if sw['refs']:
                g = sw['refs'][j][m]; out += [g, x / g, g / x, (x - g) / g * 100, (x - g) / g, x - g, abs(x - g) / g * 100, abs(x - g) / g, abs(x - g)]
    for m in sw['metrics']:
        xs = [float(r[m]) for r in rows if isinstance(r.get(m), (int, float))]
        if len(xs) > 1: out += [xs[-1] / xs[0], xs[0] / xs[-1], max(xs), min(xs), sum(xs) / len(xs)] + [a / b for a, b in zip(xs, xs[1:]) if b] + [b / a for a, b in zip(xs, xs[1:]) if a]
        vs = sw['values']
        if len(xs) == len(vs) and all(v > 0 for v in vs) and all(x != 0 for x in xs):
            out += [math.log(abs(xs[k + 1] / xs[k])) / math.log(vs[k + 1] / vs[k]) for k in range(len(xs) - 1)]
            sl = np.polyfit(np.log(vs), np.log(np.abs(xs)), 1); out += [float(sl[0]), float(np.exp(sl[1]))]
            out += [x / v for x, v in zip(xs, vs)] + [x * v for x, v in zip(xs, vs)] + [x / v ** 2 for x, v in zip(xs, vs)] + [x * v ** 2 for x, v in zip(xs, vs)]
    out += [math.pi, 2 * math.pi, math.e, math.pi ** 2]
    return [float(x) for x in out if isinstance(x, (int, float)) and math.isfinite(x)]

def trim_stdout(s, n=3500): return s if len(s) <= n else s[:n // 2] + '\n...\n' + s[-n // 2:]

def chat(msgs, mk, mt=16000, rc=5000):
    return orclient.chat(msgs, model_key=mk, max_tokens=mt, temperature=0.5, reasoning=({'max_tokens': rc} if mk in ('ds', 'mimo') else None))

def run(i):
    t = build(i, args.split)
    if args.split == 'holdout':
        append(OUT, dict(t, final=True)); return 'hold'
    rng = random.Random(i); mk = ['qwen', 'ds', 'mimo', 'ds'][i % 4]; usd = 0.0
    sys1 = SYS1.format(tl=int(t['tl'] * 0.6), contract=t['contract'])
    msgs = [{'role': 'system', 'content': sys1}, {'role': 'user', 'content': t['user']}]
    ex = None; a1 = None; log = []
    for attempt in range(2):
        if orclient.tag_spend() >= args.budget: return 'budget'
        try: txt, info = chat(msgs, mk); usd += info['usd']
        except orclient.BudgetExceeded: return 'budget'
        except Exception as e: log.append(str(e)[:200]); continue
        code = extract_code(txt)
        if not code: log.append('nocode'); mk = 'qwen'; continue
        ex = execute(code, t); log.append(ex.get('why', 'ok'))
        if ex['ok']: a1 = txt; break
        msgs = msgs + [{'role': 'assistant', 'content': txt}, {'role': 'user', 'content':
               f"I ran it and an automatic check failed: {ex['why'][:400]}\nReply with the complete answer again in the same format "
               "(short plan + one full study.py), written as a fresh answer to the original request; do not mention this feedback."}]
    if not a1:
        append(OUT, dict(task_id=t['task_id'], key=t['key'], ok=False, stage='code', log=log, usd=usd, final=True)); return 'fail_code'
    res_txt = json.dumps(ex['res'], indent=1)[:6000]; so = trim_stdout(ex['stdout'])
    u2 = rng.choice(REPORT_TRAIN).format(stdout=so, res=res_txt)
    conv = [{'role': 'user', 'content': t['user']}, {'role': 'assistant', 'content': a1}, {'role': 'user', 'content': u2}]
    others = list(allowed_values([t['user'], so, res_txt, a1], derived(ex['res'], t['sweep'], t['params']) + theory_values(t['key'], t['params'])))
    measured = [float(r[m]) for r in ex['res']['sweep'] for m in t['sweep']['metrics']]
    rep = None; dbg = []
    for attempt, rmk in enumerate(['ds', 'qwen']):
        try: txt, info = chat([{'role': 'system', 'content': 'You are an expert computational physicist writing precise, well-structured technical reports. Keep reasoning brief.'}] + conv, rmk, mt=9000, rc=3000); usd += info['usd']
        except Exception as e: log.append(str(e)[:200]); continue
        probs = check_report(txt or '', measured, others) if txt and len(txt) > 1500 else ['empty/short report']
        log.append(f'report problems={probs[:8]}'); dbg.append(dict(report=(txt or '')[:20000], probs=probs))
        if not probs: rep = txt; break
    if not rep:
        append(OUT, dict(task_id=t['task_id'], key=t['key'], ok=False, stage='report', log=log, usd=usd, final=True, dbg=dbg, res=ex['res'])); return 'fail_report'
    conv.append({'role': 'assistant', 'content': rep})
    # ---- turn 3/4: resolution-convergence follow-up (real run, verified) ----
    FU = ["Good report. One more thing: add a resolution-convergence check of the base case. Re-run the base case at the current "
          "resolution and at 2x and 4x finer (timestep and/or grid, whichever controls the error), and add to results.json a list "
          "\"convergence\": [{\"refinement\": 1, \"value\": ...}, {\"refinement\": 2, ...}, {\"refinement\": 4, ...}] where value is "
          "the base-case {m}. Keep everything else (sim_log.npz, the sweep) as before. Reply with the full updated study.py.",
          "Before we close this out, quantify the numerical error: extend study.py so the base case is also run at 2x and 4x finer "
          "resolution, recording the base-case {m} as \"convergence\": [{{\"refinement\": r, \"value\": v}} for r in 1, 2, 4] in "
          "results.json. Everything else unchanged; send the complete updated script."]
    m0 = t['sweep']['metrics'][0]
    u3 = rng.choice(FU).replace('{m}', f'`{m0}`').replace('{{', '{').replace('}}', '}')
    def conv_check(res):
        c = res.get('convergence') if isinstance(res, dict) else None
        try:
            v = [float(x['value']) for x in c]; r_ = [float(x['refinement']) for x in c]
        except Exception: return 'convergence list missing/invalid'
        if r_ != [1.0, 2.0, 4.0] or not all(math.isfinite(x) for x in v): return f'bad convergence refinements {r_}'
        d1, d2 = abs(v[0] - v[1]), abs(v[1] - v[2]); sc = max(abs(v[2]), 1e-30)
        if not (d2 <= d1 * 1.05 + 1e-12 * sc or max(d1, d2) <= 1e-9 * sc): return f'not converging: {v}'
        return None
    fu_ok = False
    try:
        msgs3 = [{'role': 'system', 'content': sys1}] + conv + [{'role': 'user', 'content': u3}]
        txt3, i3 = chat(msgs3, 'ds' if mk == 'qwen' else mk); usd += i3['usd']
        code3 = extract_code(txt3)
        ex3 = execute(code3, t, extra_check=conv_check) if code3 else dict(ok=False, why='nocode')
        log.append('followup: ' + ex3.get('why', 'ok')[:200])
        if ex3['ok']:
            res3 = json.dumps(ex3['res'].get('convergence'), indent=1); so3 = trim_stdout(ex3['stdout'], 2500)
            u4 = f"Ran it. stdout:\n```\n{so3}\n```\n\nconvergence (from results.json):\n```json\n{res3}\n```\n\nAdd a short addendum to the report: the observed convergence (differences between successive refinements and the implied order), and what it means for the error bars on the sweep results."
            conv4 = conv + [{'role': 'user', 'content': u3}, {'role': 'assistant', 'content': txt3}, {'role': 'user', 'content': u4}]
            cv = [float(x['value']) for x in ex3['res']['convergence']]
            oth4 = others + list(allowed_values([so3, res3, txt3], [abs(cv[0] - cv[1]), abs(cv[1] - cv[2]), cv[0] - cv[1], cv[1] - cv[2],
                   (abs(cv[0] - cv[1]) / abs(cv[1] - cv[2])) if cv[1] != cv[2] else 0.0,
                   math.log2(abs(cv[0] - cv[1]) / abs(cv[1] - cv[2])) if cv[1] != cv[2] and cv[0] != cv[1] else 0.0,
                   abs(cv[0] - cv[2]) / abs(cv[2]) * 100 if cv[2] else 0.0, abs(cv[1] - cv[2]) / abs(cv[2]) * 100 if cv[2] else 0.0]))
            txt4, i4 = chat([{'role': 'system', 'content': 'You are an expert computational physicist writing precise technical reports. Keep reasoning brief.'}] + conv4, 'ds', mt=5000, rc=2000); usd += i4['usd']
            probs4 = check_report(txt4 or '', cv, oth4) if txt4 and len(txt4) > 400 else ['empty addendum']
            log.append(f'addendum problems={probs4[:6]}')
            if not probs4:
                conv = conv4 + [{'role': 'assistant', 'content': txt4}]; fu_ok = True
    except Exception as e:
        log.append(f'followup error {e}'[:200])
    ntk = row_tokens(conv)
    append(OUT, dict(task_id=t['task_id'], split='train', key=t['key'], params=t['params'], contract=t['contract'], sweep=t['sweep'], messages=conv,
                     checker=ex['checker'], runtime=ex['runtime'], n_tokens=ntk, ok=ntk >= 8000, short_but_verified=ntk < 8000, verified=True,
                     followup=fu_ok, log=log, usd=usd, final=True, model1=mk))
    return 'pass' if ntk >= 8000 else 'short'

if __name__ == '__main__':
    skip = done_ids(OUT); todo = [i for i in range(args.n) if f'simstudy-{args.split}-{i:05d}' not in skip]
    print(f'{args.split}: {len(skip)} done, {len(todo)} todo', flush=True); st = {}
    with ThreadPoolExecutor(args.workers) as ex:
        for n_, r in enumerate(ex.map(run, todo)):
            st[r] = st.get(r, 0) + 1
            if n_ % 5 == 0: print(n_, st, f"tag=${orclient.tag_spend():.3f} total=${orclient.spend()['total_usd']:.3f}", flush=True)
            if r == 'budget': ex.shutdown(wait=False, cancel_futures=True); break
    print('DONE', st, flush=True)
