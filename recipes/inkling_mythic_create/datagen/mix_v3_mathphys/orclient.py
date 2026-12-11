import os
#!/usr/bin/env python3
"""OpenRouter client for mix_v3 — license-clean generators ONLY, hard spend cap, ledger.
Allowed: DeepSeek V4.1 Flash, Xiaomi MiMo, Qwen3-Coder, (stock Inkling handled separately).
NEVER OpenAI / Anthropic / Google / xAI / Meta.
"""
import json, os, time, threading, requests, hashlib
from pathlib import Path

ROOT = Path('/workspace/halo/mix_v3_mathphys')
LEDGER = ROOT/'logs'/'spend.json'
HARD_CAP_USD = 25.0

# license-clean model ids (OpenRouter) + their $/token
MODELS = {
    'ds':    ('deepseek/deepseek-v4.1-flash-1017', 0.000000045, 0.00000025),
    'ds2':   ('deepseek/deepseek-v4.1-flash',      0.00000012,  0.00000048),
    'mimo':  ('xiaomi/mimo-v2.6-flash',            0.00000014,  0.00000028),
    'qwen':  ('qwen/qwen3-coder-next',             0.00000012,  0.0000008),
}
BANNED = ('openai','gpt','anthropic','claude','google','gemini','gemma','x-ai','grok','meta','llama')

_lock = threading.Lock()
import fcntl, contextlib
LOCKF = LEDGER.with_suffix('.lock')
TAG = os.environ.get('ORTAG', 'untagged')

@contextlib.contextmanager
def _xlock():
    """Cross-PROCESS lock (several workers share one ledger) + in-process thread lock."""
    with _lock:
        LEDGER.parent.mkdir(parents=True, exist_ok=True)
        with open(LOCKF, 'a') as fh:
            fcntl.flock(fh, fcntl.LOCK_EX)
            try: yield
            finally: fcntl.flock(fh, fcntl.LOCK_UN)

def _load():
    if LEDGER.exists():
        try: return json.loads(LEDGER.read_text())
        except Exception: pass
    return {'total_usd': 0.0, 'by_model': {}, 'by_tag': {}, 'calls': 0, 'prompt_tokens': 0, 'completion_tokens': 0}

def spend():
    with _xlock():
        return _load()

def tag_spend(tag=None):
    return spend().get('by_tag', {}).get(tag or TAG, 0.0)

def _add(model, ptok, ctok, usd):
    with _xlock():
        d = _load()
        d['total_usd'] = round(d['total_usd'] + usd, 6)
        m = d['by_model'].setdefault(model, {'usd': 0.0, 'calls': 0, 'ptok': 0, 'ctok': 0})
        m['usd'] = round(m['usd'] + usd, 6); m['calls'] += 1; m['ptok'] += ptok; m['ctok'] += ctok
        bt = d.setdefault('by_tag', {}); bt[TAG] = round(bt.get(TAG, 0.0) + usd, 6)
        d['calls'] += 1; d['prompt_tokens'] += ptok; d['completion_tokens'] += ctok
        tmp = LEDGER.with_suffix(f'.tmp{os.getpid()}'); tmp.write_text(json.dumps(d, indent=2)); tmp.replace(LEDGER)
        return d['total_usd']

class BudgetExceeded(RuntimeError): pass

def chat(messages, model_key='ds', max_tokens=4000, temperature=0.7, top_p=0.95, timeout=600, retries=4, reasoning=None):
    mid, pin, pout = MODELS[model_key]
    low = mid.lower()
    assert not any(b in low for b in BANNED), f'banned generator {mid}'
    cur = _load()['total_usd']
    if cur >= HARD_CAP_USD:
        raise BudgetExceeded(f'spend ${cur:.4f} >= cap ${HARD_CAP_USD}')
    key = os.environ.get('OPENROUTER_API_KEY')
    if not key: raise RuntimeError('OPENROUTER_API_KEY not set')
    body = {'model': mid, 'messages': messages, 'max_tokens': max_tokens,
            'temperature': temperature, 'top_p': top_p}
    if reasoning is not None: body['reasoning'] = reasoning
    last = None
    for a in range(retries):
        try:
            r = requests.post('https://openrouter.ai/api/v1/chat/completions',
                              headers={'Authorization': f'Bearer {key}',
                                       'Content-Type': 'application/json'},
                              json=body, timeout=timeout)
            if r.status_code == 429 or r.status_code >= 500:
                last = f'{r.status_code}'; time.sleep(5 * (a + 1)); continue
            r.raise_for_status()
            d = r.json()
            if 'choices' not in d:
                last = str(d)[:200]; time.sleep(3 * (a + 1)); continue
            msg = d['choices'][0]['message']
            txt = msg.get('content') or ''
            rsn = msg.get('reasoning') or ''
            u = d.get('usage') or {}
            ptok = int(u.get('prompt_tokens') or 0); ctok = int(u.get('completion_tokens') or 0)
            usd = float(u['cost']) if u.get('cost') is not None else (ptok * pin + ctok * pout)
            tot = _add(mid, ptok, ctok, usd)
            if tot >= HARD_CAP_USD:
                print(f'[budget] reached ${tot:.4f} / ${HARD_CAP_USD}', flush=True)
            return txt, {'model': mid, 'ptok': ptok, 'ctok': ctok, 'usd': usd, 'total': tot, 'reasoning': rsn}
        except BudgetExceeded: raise
        except Exception as e:
            last = str(e)[:200]; time.sleep(4 * (a + 1))
    raise RuntimeError(f'openrouter failed after {retries}: {last}')
