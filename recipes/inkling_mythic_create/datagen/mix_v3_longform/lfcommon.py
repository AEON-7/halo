"""Shared helpers for the long-form build. Same global OpenRouter ledger/cap as the rest of mix_v3 (gen/orclient.py)."""
import os, sys, json, re, time, threading, subprocess, resource, ctypes, signal, tempfile
ROOT = '/workspace/halo/mix_v3_mathphys'; LF = f'{ROOT}/longform'
sys.path.insert(0, ROOT + '/gen')
import orclient  # noqa: E402  (ORTAG env selects the per-family sub-budget)
PY = f'{ROOT}/venv/bin/python'
_tok = None
def ntok(s):
    global _tok
    if _tok is None:
        from tokenizers import Tokenizer
        _tok = Tokenizer.from_file('/workspace/halo/audit/tok/tokenizer.json')
    return len(_tok.encode(s).ids)
def row_tokens(msgs):
    return sum(ntok(m['content']) + 8 for m in msgs)

_libc = ctypes.CDLL('libc.so.6', use_errno=True)
def limits(gb=2.5):
    def f():
        resource.setrlimit(resource.RLIMIT_AS, (int(gb * 2**30),) * 2)
        os.setsid(); _libc.prctl(1, signal.SIGTERM)
    return f
EXEC = threading.Semaphore(int(os.environ.get('LF_EXEC_SLOTS', '2')))
def run_in(td, argv, tl, gb=2.5):
    """Run argv in dir td under the same sandbox as run_sim.py. Returns (rc, stdout, stderr, runtime, timed_out)."""
    env = {'PATH': f'{ROOT}/venv/bin:/usr/bin:/bin', 'OMP_NUM_THREADS': '1', 'OPENBLAS_NUM_THREADS': '1',
           'MKL_NUM_THREADS': '1', 'HOME': td, 'MPLBACKEND': 'Agg', 'PYTHONDONTWRITEBYTECODE': '1'}
    with EXEC:
        t0 = time.time()
        try:
            pr = subprocess.run(['timeout', '-s', 'KILL', str(int(tl) + 5)] + argv, cwd=td, env=env, capture_output=True,
                                text=True, timeout=tl + 10, preexec_fn=limits(gb))
            return pr.returncode, pr.stdout, pr.stderr, time.time() - t0, pr.returncode in (-9, 137)
        except subprocess.TimeoutExpired:
            return -9, '', 'timeout', time.time() - t0, True

def files_from_markdown(txt):
    """Parse fenced files whose header line (just above the fence, or first line inside) names a path."""
    out = {}
    for m in re.finditer(r"(?:^|\n)(?:#+\s*|\*\*|File:\s*|`)?([\w./-]+\.(?:py|md|txt|toml|cfg|json|ini))`?(?:\*\*)?:?\s*\n```[\w+-]*\n(.*?)```", txt, re.S):
        p, body = m.group(1).strip('`* '), m.group(2)
        if '..' in p or p.startswith('/'):
            continue
        out[p] = body
    return out

LOCK = threading.Lock()
def append(path, rec):
    with LOCK:
        with open(path, 'a') as f: f.write(json.dumps(rec) + '\n')
def done_ids(path, key='task_id', final_field='final'):
    s = set()
    if os.path.exists(path):
        for ln in open(path):
            try:
                d = json.loads(ln)
                if d.get(final_field, True): s.add(d[key])
            except Exception: pass
    return s
