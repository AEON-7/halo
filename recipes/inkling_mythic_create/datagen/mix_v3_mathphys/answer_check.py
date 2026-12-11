import re, sympy as sp
from sympy.parsing.latex import parse_latex
E_SYM = sp.Symbol('e'); I_SYM = sp.Symbol('i'); PI_SYM = sp.Symbol('pi')

def last_boxed(txt):
    i = (txt or '').rfind('\\boxed')
    if i < 0: return None
    j = txt.find('{', i)
    if j < 0: return None
    dep = 0
    for k in range(j, len(txt)):
        if txt[k] == '{': dep += 1
        elif txt[k] == '}':
            dep -= 1
            if dep == 0: return txt[j + 1:k]
    return None

def to_sympy(s):
    s = s.strip().strip('$').rstrip('.')
    s = re.sub(r'\\(text|mathrm|operatorname)\{[^}]*\}(\^\{?\d+\}?)?', '', s)      # units like \text{m}^3
    s = re.sub(r'\\sqrt\s*(\d+|[a-zA-Z])', r'\\sqrt{\1}', s)                       # \sqrt7 -> \sqrt{7}
    s = re.sub(r'\\frac\s*(\d)\s*(\d)', r'\\frac{\1}{\2}', s)                       # \frac52
    s = re.sub(r'\\(cosh|sinh|tanh)\s*\\sqrt\{([^}]*)\}', r'\\\1(\\sqrt{\2})', s)     # \cosh\sqrt{3}
    s = re.sub(r'\s*(units?|cubic units|square units)\s*$', '', s)
    s = s.replace('\\dfrac', '\\frac').replace('\\tfrac', '\\frac').replace('\\left', '').replace('\\right', '')
    s = s.replace('\\,', '').replace('\\!', '').replace('\\ ', '').strip()
    s = re.sub(r'^[a-zA-Z_]\w*(\([^)]*\))?\s*=\s*', '', s)   # drop "x =" / "y(2) ="
    try:
        e = parse_latex(s)
        return e.subs({E_SYM: sp.E, I_SYM: sp.I, PI_SYM: sp.pi})
    except Exception:
        pass
    try:
        return sp.sympify(s.replace('^', '**'), locals={'e': sp.E, 'pi': sp.pi})
    except Exception:
        return None

def strict_equal(gold_str, cand_tex):
    """Exact equality (symbolic, or numeric to 1e-12 relative, which a rounded decimal cannot satisfy)."""
    g = sp.sympify(gold_str); c = to_sympy(cand_tex) if cand_tex is not None else None
    if c is None: return False
    try:
        if c.free_symbols: return False
        d = sp.simplify(g - c)
        if d == 0: return True
    except Exception: pass
    try:
        gv, cv = complex(sp.N(g, 30)), complex(sp.N(c, 30))
        return abs(gv - cv) <= 1e-12 * max(1.0, abs(gv))
    except Exception:
        return False
