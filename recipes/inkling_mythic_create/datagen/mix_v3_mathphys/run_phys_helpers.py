import re, physgen
U = physgen.U
NUM = r'[-+]?\d*\.?\d+(?:\s*(?:[eE][-+]?\d+|\\times\s*10\^\{?\s*[-+−]?\d+\s*\}?|×\s*10\^\{?\s*[-+−]?\d+\s*\}?))?'
def parse_q(bx, unit):
    if bx is None: return None
    s = bx.replace('\\,', ' ').replace('\\ ', ' ').replace('~', ' ').replace('−', '-')
    s = re.sub(r'\\(text|mathrm|operatorname)\{([^}]*)\}', r'\2', s).replace('\\mu', 'u').replace('μ', 'u')
    s = s.replace('^\\circ', ' degree').replace('°', ' degree').replace('\\%', ' percent').replace('\\Omega', 'ohm')
    s = s.replace('{', '').replace('}', '').replace('\\cdot', '*').strip()
    s = re.sub(r'\(.*?\)', '', s).split(';')[0].split(',')[0].strip()      # drop "(= 1094 nm)" asides
    s = re.sub(r'(?<![A-Za-z])u\s+(?=[A-Za-z])', 'u', s)                      # "u J" -> "uJ" (from \mu J)
    m = re.match(r'\s*(' + NUM + r')\s*(.*)$', s)
    if not m: return None
    numtxt, ut = m.group(1), m.group(2).strip().rstrip('.')
    e10 = re.search(r'(?:\\times|×)\s*10\^\s*([-+]?\d+)', numtxt)
    base = re.match(r'[-+]?\d*\.?\d+', numtxt.strip()).group(0)
    val = float(base) * (10 ** int(e10.group(1)) if e10 else 1.0)
    if not e10 and re.search(r'[eE][-+]?\d+', numtxt): val = float(numtxt.replace(' ', ''))
    if unit in ('dimensionless', 'degC', 'degree'):
        if ut.startswith('percent'): val /= 100
        return val
    if not ut: return None
    ut = ut.replace('^', '**').replace('hr', 'hour').replace('hours', 'hour')
    try: return U.Quantity(val, ut).to(unit).magnitude
    except Exception: return None


def mc_ok(bx, letter, gval, unit, tol):
    """correct letter, or the numeric value of the correct option"""
    if bx is None: return False
    lt = re.sub(r'\\text|\\mathrm|[(){}\s]', '', bx)
    if re.fullmatch(r'[A-D]', lt): return lt == letter
    v = parse_q(bx, unit)
    return v is not None and abs(v - gval) <= max(tol, 0.006) * abs(gval) + 1e-15

