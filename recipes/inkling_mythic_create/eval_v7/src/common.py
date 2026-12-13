"""common.py -- shared helpers for eval v7 FINAL (B1-B5). Frozen before inference."""
import re, json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "vendor"))
F3 = chr(96) * 3
THINK = "<|content_thinking|>"; TEXT = "<|content_text|>"; SPECIAL = re.compile(r"<\|[a-z_]+\|>")
def final_text(raw):
    k = raw.rfind(TEXT)
    return (SPECIAL.sub("", raw[k + len(TEXT):]) if k >= 0 else ""), k >= 0
def obedient(raw):
    fin, has = final_text(raw); return bool(has and THINK not in raw)
def blocks(t, langs=None):
    bl = re.findall(F3 + r"([A-Za-z0-9_+-]*)[ \t]*\r?\n(.*?)" + F3, t, re.S)
    return [b for l, b in bl if langs is None or l.lower() in langs]
def code_of(t, langs):
    b = blocks(t, langs) or blocks(t)
    return max(b, key=len) if b else None
def num(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
def close(g, e, rel=1e-6, ab=1e-9):
    if isinstance(e, (list, tuple)):
        return isinstance(g, (list, tuple)) and len(g) == len(e) and all(close(a, b, rel, ab) for a, b in zip(g, e))
    if isinstance(e, bool): return g is e
    if isinstance(e, str): return isinstance(g, str) and g.strip().lower() == e.lower()
    if isinstance(e, dict): return isinstance(g, dict) and all(k in g and close(g[k], v, rel, ab) for k, v in e.items())
    return num(g) and abs(g - e) <= max(ab, rel * abs(e))
def chk(c, name, ok, value=""):
    c.append(dict(name=name, ok=bool(ok), value=str(value)[:160])); return bool(ok)
def bare_json(s):
    try: return json.loads(s.strip()), True
    except Exception: return None, False
def lenient_json(s):
    o, ok = bare_json(s)
    if ok: return o
    for b in blocks(s):
        try: return json.loads(b)
        except Exception: pass
    for pat in (r"\[.*\]", r"\{.*\}"):
        m = re.search(pat, s, re.S)
        if m:
            try: return json.loads(m.group(0))
            except Exception: pass
    return None
E = lambda js, exp, rel=1e-9, ab=1e-9: dict(js=js, exp=exp, rel=rel, ab=ab)
HSUF = ("Package the whole thing as one self-sufficient HTML file in a single " + F3 + "html fence. All CSS and JavaScript must sit inline and nothing may "
        "be requested over the network: no CDN scripts, web fonts, remote images or fetch/XHR. The main <canvas> must fill at least half of a 1000x700 "
        "viewport. Grading is automatic: headless Chromium opens the file, calls the global hooks named above, sends genuine keyboard and mouse events and "
        "compares screenshots, and one console error is enough to fail.")
