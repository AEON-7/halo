"""Family A: complete multi-file simulation packages (modules + pytest suite + run script + analysis + README).
Verified in the sandbox: the model's own pytest suite must pass (>=6 tests), run_sim.py's sim_log.npz must pass the hidden
PHYS_SIM_V checker, and analysis.py must run cleanly on that log."""
import os, sys, json, re, random, argparse, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(__file__))
from lfcommon import *  # noqa
import simspecs  # noqa: E402
ap = argparse.ArgumentParser(); ap.add_argument('--split', default='train'); ap.add_argument('--n', type=int, default=300)
ap.add_argument('--workers', type=int, default=3); ap.add_argument('--budget', type=float, default=1.5)
args = ap.parse_args()
OUT = f'{LF}/data/simpkg_{args.split}.jsonl'
HOLD_KEYS = ['gyro', 'coupled', 'logistic']
TRAIN_KEYS = [k for k in simspecs.SPECS if k not in HOLD_KEYS + ['sph', 'granular']]
PKGN = {'pendulum1': 'pendulum', 'pendulum2': 'doublependulum', 'driven': 'drivenpend', 'kepler': 'orbits', 'nbody': 'nbody2d',
        'drag': 'ballistics', 'wave': 'wave1d', 'heat': 'heat1d', 'charged': 'boris', 'ising': 'ising2d', 'schrod': 'splitstep',
        'lbm': 'lbm2d', 'cloth': 'springchain', 'toomre': 'encounter', 'hohmann': 'transfer', 'gyro': 'rigidbody',
        'coupled': 'coupledosc', 'logistic': 'logmap'}
SYS = ("You are a senior scientific-software engineer. Deliver a complete, small, well-structured Python project. Output "
       "format, strictly: a brief overview (a few sentences), then every file as a line containing only its relative path in "
       "backticks (e.g. `pkg/model.py`) immediately followed by one fenced code block with the full file content. Only numpy (2.x: np.trapz is removed, use np.trapezoid), "
       "scipy and pytest may be imported (plus the standard library). No plotting, no network, no input().")
LAYOUT_TRAIN = ("Project layout (all required):\n- `{pkg}/__init__.py`\n- `{pkg}/model.py` — the physical model (equations of motion / update rule, parameters as a dataclass)\n"
                "- `{pkg}/integrators.py` — the time-stepping scheme(s)\n- `{pkg}/diagnostics.py` — conserved quantities / observables\n"
                "- `run_sim.py` — runs the base case and saves sim_log.npz with numpy.savez using EXACTLY these arrays: {contract}\n"
                "- `analysis.py` — loads sim_log.npz and prints a short diagnostics report (conservation, key observables)\n"
                "- `tests/test_{pkg}.py` — a pytest suite with at least 8 fast tests (physics invariants, a convergence or order-of-accuracy check, "
                "a limiting case with a known answer, input validation); the whole suite must finish in under 120 s\n- `README.md` — usage, design notes (equations, integrator choice, step-size/stability reasoning), and a Verification section listing what each test checks")
LAYOUT_HOLD = ("Required files: `src_{pkg}/__init__.py`, `src_{pkg}/physics.py`, `src_{pkg}/stepper.py`, `src_{pkg}/observables.py`, "
               "`run_sim.py` (writes sim_log.npz with exactly: {contract}), `analysis.py` (reads it, prints a report), `tests/test_core.py` "
               "(>=8 pytest tests, <120 s total), `README.md`.")
ASK_TRAIN = ["Build a small, tested Python package for {topic}. System: {facts}.", "I need a proper mini-project (not a single script) simulating {topic}: {facts}.",
             "Please write a reusable, unit-tested simulation package. The physics: {facts}.", "Create a clean multi-module codebase for this simulation — {facts}."]
ASK_HOLD = ["Engineering task — package the following simulation as a tested project: {facts}."]

def build(i, split):
    rng = random.Random((7_970_000 if split == 'holdout' else 4_400_000) + i)
    key = rng.choice(HOLD_KEYS if split == 'holdout' else TRAIN_KEYS)
    task = simspecs.SPECS[key]['build'](rng); pkg = PKGN[key]; tl = simspecs.SPECS[key]['tlimit']
    ask = rng.choice(ASK_HOLD if split == 'holdout' else ASK_TRAIN).format(topic=simspecs.SPECS[key]['topic'], facts=task['facts'])
    lay = (LAYOUT_HOLD if split == 'holdout' else LAYOUT_TRAIN).format(pkg=pkg, contract=task['contract'])
    user = f"{ask}\n\n{lay}\n\n`python run_sim.py` must finish within {int(tl * 0.6)} s on one CPU core."
    return dict(task_id=f'simpkg-{split}-{i:05d}', split=split, key=key, pkg=pkg, params=task['params'], contract=task['contract'], user=user, tl=tl)

PATHLINE = re.compile(r'^\s*(?:#+\s*)?(?:\*\*)?(?:File:\s*)?`?([\w][\w./-]*\.(?:py|md|txt|toml|cfg|ini|json))`?(?:\*\*)?:?\s*$')
FENCED_PATH = re.compile(r'```[a-z]*\n\s*([\w][\w./-]*\.(?:py|md|txt|toml|cfg|ini|json))\s*\n```\n')
def normalize(txt):
    """qwen sometimes wraps the path header in its own fence; rewrite it to the canonical `path` line (format only)."""
    return FENCED_PATH.sub(lambda m: f"`{m.group(1)}`\n", txt or '')
def parse_files(txt):
    txt = normalize(txt); files = {}; lines = (txt or '').split('\n'); k = 0; last_path = None
    while k < len(lines):
        m = PATHLINE.match(lines[k])
        if m: last_path = m.group(1); k += 1; continue
        if lines[k].strip().startswith('```'):
            fence = lines[k].strip()[:3] + ('`' * (len(lines[k].strip()) - len(lines[k].strip().lstrip('`')) - 3))
            j = k + 1; body = []
            while j < len(lines) and not lines[j].strip().startswith(fence): body.append(lines[j]); j += 1
            if last_path and '..' not in last_path and not last_path.startswith('/'): files[last_path] = '\n'.join(body) + '\n'
            last_path = None; k = j + 1; continue
        if lines[k].strip(): last_path = None if not m else last_path
        k += 1
    return files

def verify(files, t):
    need = ['run_sim.py', 'analysis.py']   # README is documentation only (often has nested fences)
    miss = [f for f in need if f not in files]
    tests = [f for f in files if f.startswith('tests/') and f.endswith('.py')]
    if miss or not tests: return False, f'missing files: {miss or "tests/"}', {}
    with tempfile.TemporaryDirectory(dir=f'{LF}/data') as td:
        for p, body in files.items():
            os.makedirs(os.path.dirname(f'{td}/{p}') or td, exist_ok=True); open(f'{td}/{p}', 'w').write(body)
        rc, so, se, rt, to = run_in(td, [PY, '-m', 'pytest', '-q', '-x', '-p', 'no:cacheprovider', 'tests'], 240, gb=3.0)
        tail = (so + se)[-600:]
        m = re.search(r'(\d+) passed', so); npass = int(m.group(1)) if m else 0
        if to: return False, 'pytest timeout', {}
        if rc != 0 or npass < 8: return False, f'pytest rc={rc} passed={npass}: {tail}', {}
        rc2, so2, se2, rt2, to2 = run_in(td, [PY, 'run_sim.py'], t['tl'])
        if to2: return False, 'run_sim timeout', {}
        if rc2 != 0: return False, 'run_sim crash: ' + se2[-400:], {}
        if not os.path.exists(f'{td}/sim_log.npz'): return False, 'no sim_log.npz', {}
        ok, det = simspecs.run_check(t['key'], f'{td}/sim_log.npz', t['params'])
        if not ok: return False, 'physics: ' + str(det)[:300], {}
        rc3, so3, se3, _, to3 = run_in(td, [PY, 'analysis.py'], 120)
        if rc3 != 0 or to3: return False, 'analysis.py failed: ' + se3[-300:], {}
        return True, str(det)[:300], dict(pytest_passed=npass, pytest_s=round(rt, 1), run_s=round(rt2, 1))

def run(i):
    t = build(i, args.split)
    if args.split == 'holdout':
        append(OUT, dict(t, final=True)); return 'hold'
    mk = ['qwen', 'ds', 'qwen', 'mimo', 'ds'][i % 5]; usd = 0.0; log = []
    msgs = [{'role': 'system', 'content': SYS}, {'role': 'user', 'content': t['user']}]
    for attempt in range(2):
        if orclient.tag_spend() >= args.budget: return 'budget'
        try:
            txt, info = orclient.chat(msgs, model_key=mk, max_tokens=28000, temperature=0.4,
                                      reasoning=({'max_tokens': 5000} if mk in ('ds', 'mimo') else None), timeout=900)
            usd += info['usd']
        except orclient.BudgetExceeded: return 'budget'
        except Exception as e: log.append(str(e)[:200]); mk = 'qwen'; continue
        txt = normalize(txt); files = parse_files(txt)
        ok, det, stats = verify(files, t) if files else (False, 'no files parsed: ' + repr((txt or '')[:300]), {})
        log.append(det[:300])
        if ok:
            conv = [{'role': 'user', 'content': t['user']}, {'role': 'assistant', 'content': txt}]
            ntk = row_tokens(conv)
            append(OUT, dict(task_id=t['task_id'], split='train', key=t['key'], params=t['params'], messages=conv, model=info['model'],
                             files=sorted(files), stats=stats, checker=det, n_tokens=ntk, ok=ntk >= 8000, short_but_verified=ntk < 8000, attempt=attempt, log=log, usd=usd, final=True))
            return 'pass' if ntk >= 8000 else 'short'
        msgs = msgs + [{'role': 'assistant', 'content': txt}, {'role': 'user', 'content':
               f"I installed the project and an automatic check failed: {det[:500]}\nReply with the complete project again in the same "
               "format (overview + every file), written as a fresh answer to the original request; do not mention this feedback."}]
    append(OUT, dict(task_id=t['task_id'], key=t['key'], ok=False, log=log, usd=usd, final=True)); return 'fail'

if __name__ == '__main__':
    skip = done_ids(OUT); todo = [i for i in range(args.n) if f'simpkg-{args.split}-{i:05d}' not in skip]
    print(f'{args.split}: {len(skip)} done, {len(todo)} todo', flush=True); st = {}
    with ThreadPoolExecutor(args.workers) as ex:
        for n_, r in enumerate(ex.map(run, todo)):
            st[r] = st.get(r, 0) + 1
            if n_ % 5 == 0: print(n_, st, f"tag=${orclient.tag_spend():.3f} total=${orclient.spend()['total_usd']:.3f}", flush=True)
            if r == 'budget': ex.shutdown(wait=False, cancel_futures=True); break
    print('DONE', st, flush=True)
