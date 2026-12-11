#!/usr/bin/env python3
"""MATH_V problem synthesis. Many DISTINCT generator families (not one template) so that the
training set is not template-locked; ground truth is constructed/verified with sympy.
Each generator -> dict(topic, gen_id, question, answer (canonical string), check(ans_str)->bool)
"""
import random, math, sympy as sp
from sympy import Rational, simplify, nsimplify, latex

x, y, z, n, k = sp.symbols('x y z n k')

def _s(e):  # canonical answer string
    return sp.srepr(sp.sympify(e))

def eq_ans(gold, cand):
    """Answer equivalence: numeric or symbolic."""
    try:
        g = sp.sympify(gold)
    except Exception:
        return str(gold).strip() == str(cand).strip()
    c = cand
    if isinstance(c, str):
        c = c.strip().rstrip('.').replace('\\!', '').replace('\\,', '').replace('$', '')
        c = c.replace('^', '**').replace('\\pi', 'pi').replace('\\sqrt', 'sqrt')
        c = c.replace('{', '(').replace('}', ')').replace('\\dfrac', '').replace('\\frac', '')
        try:
            c = sp.sympify(c)
        except Exception:
            try:
                from sympy.parsing.latex import parse_latex
                c = parse_latex(cand)
            except Exception:
                return False
    try:
        if sp.simplify(sp.nsimplify(g) - sp.nsimplify(c)) == 0: return True
    except Exception: pass
    try:
        return abs(complex(sp.N(g)) - complex(sp.N(c))) < 1e-7 * max(1.0, abs(complex(sp.N(g))))
    except Exception:
        return False

GENS = []
def gen(topic, gid):
    def deco(f):
        GENS.append(dict(topic=topic, gen_id=gid, fn=f)); return f
    return deco

# ---------------- number theory ----------------
@gen('number theory', 'nt_crt_order')
def g1(r):
    ms = r.sample([7, 9, 11, 13, 16, 17, 19, 23, 25], 3)
    rs = [r.randrange(1, m) for m in ms]
    M = 1
    for m in ms: M *= m
    sol = sp.ntheory.modular.crt(ms, rs)[0] % M
    q = (f"Find the least positive integer $N$ such that "
         + ", ".join(f"$N \\equiv {a} \\pmod{{{m}}}$" for a, m in zip(rs, ms))
         + ". Give $N$.")
    return q, int(sol)

@gen('number theory', 'nt_totient_chain')
def g2(r):
    a = r.randrange(200, 5000)
    v = sp.totient(a)
    q = (f"Let $\\varphi$ denote Euler's totient function. Compute $\\varphi(\\varphi({a}))$.")
    return q, int(sp.totient(v))

@gen('number theory', 'nt_order_mod_p')
def g3(r):
    p = r.choice([101, 103, 107, 109, 113, 127, 131, 137, 139, 149])
    g_ = r.randrange(2, p - 1)
    o = sp.n_order(g_, p)
    q = f"Determine the multiplicative order of ${g_}$ modulo the prime ${p}$."
    return q, int(o)

@gen('number theory', 'nt_divisor_sum')
def g4(r):
    a = r.randrange(5000, 200000)
    q = (f"Let $\\sigma(m)$ be the sum of the positive divisors of $m$. "
         f"Compute $\\sigma({a})$.")
    return q, int(sp.divisor_sigma(a))

@gen('number theory', 'nt_last_digits')
def g5(r):
    b = r.randrange(3, 97); e = r.randrange(10**6, 10**9); mod = r.choice([1000, 10000])
    q = (f"Find the last {len(str(mod))-1} digits of ${b}^{{{e}}}$, i.e. compute "
         f"${b}^{{{e}}} \\bmod {mod}$.")
    return q, int(pow(b, e, mod))

@gen('number theory', 'nt_diophantine')
def g6(r):
    a = r.randrange(7, 60); b = r.randrange(7, 60)
    g_ = math.gcd(a, b)
    a, b = a // g_, b // g_
    if a == b: b += 1
    # Frobenius number for coprime a,b
    q = (f"Let $a={a}$ and $b={b}$ be coprime positive integers. Find the largest integer that "
         f"CANNOT be written as $ax+by$ with $x,y$ non-negative integers (the Frobenius number).")
    return q, int(a * b - a - b)

# ---------------- algebra ----------------
@gen('algebra', 'alg_poly_root_sym')
def g7(r):
    rs = [r.randrange(-9, 10) for _ in range(3)]
    P = sp.expand(sp.prod([x - t for t in rs]))
    want = r.choice(['sum of cubes', 'sum of squares', 'sum of reciprocals'])
    if want == 'sum of cubes':
        val = sum(t**3 for t in rs); desc = "$r_1^3+r_2^3+r_3^3$"
    elif want == 'sum of squares':
        val = sum(t**2 for t in rs); desc = "$r_1^2+r_2^2+r_3^2$"
    else:
        if any(t == 0 for t in rs): return None
        val = sp.nsimplify(sum(Rational(1, t) for t in rs)); desc = "$1/r_1+1/r_2+1/r_3$"
    q = (f"Let $r_1,r_2,r_3$ be the roots of ${sp.latex(P)}=0$. Compute {desc}.")
    return q, val

@gen('algebra', 'alg_functional_eq')
def g8(r):
    a = r.randrange(2, 9); b = r.randrange(1, 9); t = r.randrange(2, 12)
    # f(x) = a x + b iterated m times
    m = r.randrange(2, 5)
    v = t
    for _ in range(m): v = a * v + b
    q = (f"A function satisfies $f(x)={a}x+{b}$ for all real $x$. Let $f^{{({m})}}$ denote $f$ "
         f"composed with itself ${m}$ times. Compute $f^{{({m})}}({t})$.")
    return q, int(v)

@gen('algebra', 'alg_system_nonlinear')
def g9(r):
    p_ = r.randrange(2, 15); s_ = r.randrange(p_ + 2, p_ + 25)
    disc = s_ * s_ - 4 * p_
    if disc <= 0: return None
    q = (f"Real numbers $u,v$ satisfy $u+v={s_}$ and $uv={p_}$. Compute $u^3+v^3$.")
    return q, int(s_**3 - 3 * p_ * s_)

@gen('algebra', 'alg_log_exp')
def g10(r):
    b = r.choice([2, 3, 5, 7]); m = r.randrange(2, 6); nn = r.randrange(2, 6)
    q = (f"Solve for real $x$: $\\log_{{{b}}}(x^{{{m}}}) - \\log_{{{b}}}(x) = {nn}$. Give $x$.")
    val = sp.Pow(b, Rational(nn, m - 1)) if m != 1 else None
    if m == 1: return None
    return q, sp.nsimplify(val)

@gen('algebra', 'alg_matrix_char')
def g11(r):
    A = sp.Matrix(3, 3, lambda i, j: r.randrange(-5, 6))
    which = r.choice(['det', 'trace of A^2', 'sum of eigenvalues squared'])
    if which == 'det': val = A.det(); desc = "$\\det(A)$"
    elif which == 'trace of A^2': val = (A * A).trace(); desc = "$\\operatorname{tr}(A^2)$"
    else: val = (A * A).trace(); desc = "$\\sum_i \\lambda_i^2$ over the eigenvalues of $A$"
    q = (f"Let $A={sp.latex(A)}$. Compute {desc}.")
    return q, sp.nsimplify(val)

# ---------------- combinatorics / probability ----------------
@gen('combinatorics', 'comb_lattice_paths')
def g12(r):
    a = r.randrange(4, 12); b = r.randrange(4, 12)
    bx, by = r.randrange(1, a), r.randrange(1, b)
    total = sp.binomial(a + b, a)
    bad = sp.binomial(bx + by, bx) * sp.binomial(a - bx + b - by, a - bx)
    q = (f"How many monotone lattice paths go from $(0,0)$ to $({a},{b})$ using unit steps right "
         f"and up, if the point $({bx},{by})$ must be avoided?")
    return q, int(total - bad)

@gen('combinatorics', 'comb_derangement')
def g13(r):
    m = r.randrange(6, 13)
    q = (f"In how many ways can ${m}$ distinct letters be placed into ${m}$ distinct addressed "
         f"envelopes so that NO letter goes into its own envelope?")
    return q, int(sp.subfactorial(m))

@gen('combinatorics', 'comb_stirling_surj')
def g14(r):
    a = r.randrange(5, 10); b = r.randrange(2, min(5, a))
    val = sum((-1)**i * sp.binomial(b, i) * (b - i)**a for i in range(b + 1))
    q = (f"Count the surjective (onto) functions from a set of ${a}$ elements onto a set of "
         f"${b}$ elements.")
    return q, int(val)

@gen('probability', 'prob_conditional_urn')
def g15(r):
    w = r.randrange(3, 10); bl = r.randrange(3, 10); d = r.randrange(2, min(w, bl) + 1)
    tot = w + bl
    p = sp.Rational(sp.binomial(w, d), sp.binomial(tot, d))
    q = (f"An urn holds ${w}$ white and ${bl}$ black balls. ${d}$ balls are drawn without "
         f"replacement. What is the probability that all ${d}$ are white? Give an exact fraction.")
    return q, p

@gen('probability', 'prob_markov_absorb')
def g16(r):
    N = r.randrange(5, 12); i0 = r.randrange(1, N); pnum = r.choice([1, 2, 3]); pden = r.choice([4, 5, 6])
    if pnum >= pden: return None
    pp = sp.Rational(pnum, pden); qq = 1 - pp
    rr = qq / pp
    val = (1 - rr**i0) / (1 - rr**N) if pp != sp.Rational(1, 2) else sp.Rational(i0, N)
    q = (f"A gambler starts with ${i0}$ dollars and bets \\$1 repeatedly, winning each bet with "
         f"probability ${sp.latex(pp)}$ and losing otherwise. They stop at \\$0 or \\${N}$. "
         f"What is the probability they reach \\${N}$ first? Give an exact value.")
    return q, sp.nsimplify(sp.simplify(val))

@gen('probability', 'prob_expectation_coupon')
def g17(r):
    m = r.randrange(4, 11)
    val = m * sum(sp.Rational(1, i) for i in range(1, m + 1))
    q = (f"There are ${m}$ distinct coupon types, each equally likely in every (independent) "
         f"purchase. What is the expected number of purchases needed to collect all ${m}$ types? "
         f"Give an exact fraction.")
    return q, sp.nsimplify(val)

# ---------------- calculus / analysis ----------------
@gen('calculus', 'calc_definite_rational')
def g18(r):
    a = r.randrange(1, 6); b = r.randrange(1, 6)
    e = sp.integrate(x**(a) / (x**2 + b**2), (x, 0, 1))
    if e.has(sp.Integral): return None
    q = (f"Evaluate $\\displaystyle\\int_0^1 \\frac{{x^{{{a}}}}}{{x^2+{b**2}}}\\,dx$ exactly.")
    return q, sp.simplify(e)

@gen('calculus', 'calc_series_sum')
def g19(r):
    a = r.randrange(1, 5); b = r.randrange(a + 1, a + 6)
    s = sp.summation(sp.Rational(1, 1) / ((n + a) * (n + b)), (n, 1, sp.oo))
    if s.has(sp.Sum) or not s.is_finite: return None
    q = (f"Compute $\\displaystyle\\sum_{{n=1}}^{{\\infty}} \\frac{{1}}{{(n+{a})(n+{b})}}$ exactly.")
    return q, sp.simplify(s)

@gen('calculus', 'calc_limit')
def g20(r):
    a = r.randrange(2, 7); b = r.randrange(2, 7)
    e = (sp.cos(a * x) - 1) / (x * sp.sin(b * x))
    L = sp.limit(e, x, 0)
    q = (f"Evaluate $\\displaystyle\\lim_{{x\\to 0}} \\frac{{\\cos({a}x)-1}}{{x\\sin({b}x)}}$.")
    return q, sp.simplify(L)

@gen('calculus', 'calc_extremum')
def g21(r):
    a = r.randrange(1, 6); b = r.randrange(1, 9); c = r.randrange(1, 9)
    f = a * x**3 - b * x**2 + c * x
    crit = sp.solve(sp.diff(f, x), x)
    rc = [t for t in crit if t.is_real]
    if not rc: return None
    vals = [sp.simplify(f.subs(x, t)) for t in rc]
    q = (f"Let $f(x)={sp.latex(f)}$. Compute the sum of the values of $f$ at all of its real "
         f"critical points, exactly.")
    return q, sp.simplify(sum(vals))

@gen('calculus', 'calc_arc_length')
def g22(r):
    a = r.randrange(1, 5)
    f = sp.Rational(2, 3) * (x)**sp.Rational(3, 2) * a
    L = sp.integrate(sp.sqrt(1 + sp.diff(f, x)**2), (x, 0, 1))
    L = sp.simplify(L)
    if L.has(sp.Integral): return None
    q = (f"Find the exact arc length of the curve $y={sp.latex(f)}$ for $0\\le x\\le 1$.")
    return q, L

# ---------------- linear algebra ----------------
@gen('linear algebra', 'la_eigen_int')
def g23(r):
    while True:
        P = sp.Matrix(2, 2, lambda i, j: r.randrange(-3, 4))
        if P.det() != 0: break
    l1, l2 = r.randrange(-6, 7), r.randrange(-6, 7)
    D = sp.diag(l1, l2); A = sp.simplify(P * D * P.inv())
    if not all(e.is_integer for e in A): return None
    which = r.choice(['largest eigenvalue', 'determinant', 'trace'])
    val = {'largest eigenvalue': max(l1, l2), 'determinant': l1 * l2, 'trace': l1 + l2}[which]
    q = (f"Let $A={sp.latex(A)}$. Compute the {which} of $A$.")
    return q, int(val)

@gen('linear algebra', 'la_rank_nullity')
def g24(r):
    m_, n_ = r.randrange(3, 6), r.randrange(3, 6)
    A = sp.Matrix(m_, n_, lambda i, j: r.randrange(-4, 5))
    rk = A.rank()
    q = (f"Let $A$ be the ${m_}\\times{n_}$ matrix ${sp.latex(A)}$. Compute the dimension of its "
         f"null space (its nullity).")
    return q, int(n_ - rk)

# ---------------- ODEs / applied ----------------
@gen('ODEs', 'ode_linear2_ivp')
def g25(r):
    a = r.randrange(1, 7); b = r.randrange(1, 12); t0 = r.choice([1, 2])
    t = sp.symbols('t'); f = sp.Function('f')
    sol = sp.dsolve(sp.Eq(f(t).diff(t, 2) + a * f(t).diff(t) + b * f(t), 0),
                    f(t), ics={f(0): 1, f(t).diff(t).subs(t, 0): 0})
    val = sp.simplify(sol.rhs.subs(t, t0))
    ca = '' if a == 1 else str(a); cb = '' if b == 1 else str(b)
    q = (f"Solve the initial value problem $y''+{ca}y'+{cb}y=0$ with $y(0)=1$, $y'(0)=0$, and "
         f"report $y({t0})$ exactly.")
    return q, val

@gen('ODEs', 'ode_separable')
def g26(r):
    a = r.randrange(1, 6); y0 = r.randrange(1, 6); T = r.choice([1, 2])
    t = sp.symbols('t')
    # y' = a*y*(1-y/K) logistic
    K = r.randrange(y0 + 1, y0 + 12)
    val = sp.simplify(K * y0 * sp.exp(a * T) / (K + y0 * (sp.exp(a * T) - 1)))
    q = (f"A population obeys the logistic equation $y'={a}y\\left(1-\\frac{{y}}{{{K}}}\\right)$ "
         f"with $y(0)={y0}$. Compute $y({T})$ exactly.")
    return q, val

@gen('applied math', 'app_newton_iter')
def g27(r):
    a = r.randrange(2, 30); it = r.randrange(2, 4)
    xx = sp.Rational(a)
    g_ = sp.Rational(max(1, int(math.isqrt(a))))
    for _ in range(it):
        g_ = sp.simplify((g_ + xx / g_) / 2)
    q = (f"Newton's method for $\\sqrt{{{a}}}$ uses $x_{{k+1}}=\\tfrac12\\left(x_k+"
         f"\\tfrac{{{a}}}{{x_k}}\\right)$ starting from $x_0={int(math.isqrt(a))}$. "
         f"Compute $x_{{{it}}}$ as an exact fraction.")
    return q, g_

@gen('applied math', 'app_fourier_coeff')
def g28(r):
    nn = r.randrange(1, 6)
    # square wave on [-pi,pi]: b_n = 2(1-(-1)^n)/(n pi)
    val = sp.simplify(2 * (1 - (-1)**nn) / (nn * sp.pi))
    q = (f"For the odd square wave $f(x)=\\operatorname{{sign}}(x)$ on $[-\\pi,\\pi]$ with Fourier "
         f"sine series $\\sum b_n \\sin(nx)$, compute $b_{{{nn}}}$ exactly.")
    return q, val

def sample(rng, n_items):
    """Yield (gen_id, topic, question, gold_str) tuples."""
    out = []
    tries = 0
    while len(out) < n_items and tries < n_items * 40:
        tries += 1
        g = rng.choice(GENS)
        try:
            res = g['fn'](rng)
        except Exception:
            continue
        if not res: continue
        q, a = res
        try:
            gold = sp.sympify(a)
        except Exception:
            gold = a
        out.append(dict(gen_id=g['gen_id'], topic=g['topic'], question=q, gold=str(gold)))
    return out

# =================== HARDER (olympiad / AIME-style) + GEOMETRY ===================
HARD = set()
def hgen(topic, gid):
    def deco(f):
        GENS.append(dict(topic=topic, gen_id=gid, fn=f)); HARD.add(gid); return f
    return deco

@hgen('number theory', 'h_floor_sum')
def h1(r):
    N = r.randrange(30, 200); m = r.randrange(3, 13)
    val = sum((k * k) // m for k in range(1, N + 1))
    return (f"Compute $\\displaystyle\\sum_{{k=1}}^{{{N}}} \\left\\lfloor \\frac{{k^2}}{{{m}}} \\right\\rfloor$."), val

@hgen('algebra', 'h_linear_recurrence')
def h2(r):
    p_, q_ = r.randrange(1, 5), r.randrange(-3, 4)
    a0, a1 = r.randrange(0, 4), r.randrange(1, 5); N = r.randrange(12, 30); M = r.choice([1000, 997, 1009])
    a = [a0, a1]
    for _ in range(N - 1): a.append(p_ * a[-1] + q_ * a[-2])
    if q_ == 0: q_ = 1
    a = [a0, a1]
    for _ in range(N - 1): a.append(p_ * a[-1] + q_ * a[-2])
    t1 = 'a_{n-1}' if p_ == 1 else f'{p_}a_{{n-1}}'
    t2 = ('+' if q_ > 0 else '-') + ('a_{n-2}' if abs(q_) == 1 else f'{abs(q_)}a_{{n-2}}')
    return (f"A sequence satisfies $a_0={a0}$, $a_1={a1}$ and $a_n={t1}{t2}$ "
            f"for $n\\ge 2$. Find the remainder when $a_{{{N}}}$ is divided by ${M}$."), a[N] % M

@hgen('number theory', 'h_inclusion_exclusion')
def h3(r):
    N = r.randrange(1000, 100000); ds = sorted(r.sample([2, 3, 5, 6, 7, 10, 11, 13, 14, 15], 3))
    from itertools import combinations
    cnt = N
    for k_ in range(1, 4):
        for c in combinations(ds, k_):
            l = 1
            for d in c: l = l * d // math.gcd(l, d)
            cnt += (-1) ** k_ * (N // l)
    return (f"How many integers $n$ with $1\\le n\\le {N}$ are divisible by none of ${ds[0]}$, ${ds[1]}$, ${ds[2]}$?"), cnt

@hgen('combinatorics', 'h_bounded_compositions')
def h4(r):
    k_ = r.randrange(3, 6); b = r.randrange(3, 9); tot = r.randrange(b, k_ * b - 1)
    val = sum((-1) ** j * sp.binomial(k_, j) * sp.binomial(tot - j * (b + 1) + k_ - 1, k_ - 1)
              for j in range(k_ + 1) if tot - j * (b + 1) >= 0)
    return (f"How many ordered ${k_}$-tuples of integers $(x_1,\\dots,x_{{{k_}}})$ with $0\\le x_i\\le {b}$ satisfy "
            f"$x_1+\\cdots+x_{{{k_}}}={tot}$?"), int(val)

@hgen('algebra', 'h_roots_of_unity')
def h5(r):
    n_ = r.randrange(5, 13); a = r.randrange(2, 6)
    return (f"Let $\\omega=e^{{2\\pi i/{n_}}}$. Compute $\\displaystyle\\prod_{{k=0}}^{{{n_-1}}} \\left({a}-\\omega^k\\right)$."), a**n_ - 1

@hgen('geometry', 'h_triangle_radii')
def h6(r):
    while True:
        a, b, c_ = sorted(r.sample(range(4, 30), 3))
        if a + b > c_: break
    s_ = sp.Rational(a + b + c_, 2); K = sp.sqrt(s_ * (s_ - a) * (s_ - b) * (s_ - c_))
    which = r.choice(['inradius', 'circumradius', 'area'])
    val = {'inradius': K / s_, 'circumradius': sp.Rational(a * b * c_, 4) / K, 'area': K}[which]
    return f"A triangle has side lengths ${a}$, ${b}$, ${c_}$. Find its {which} exactly.", sp.nsimplify(sp.simplify(val))

@hgen('geometry', 'h_tetra_volume')
def h7(r):
    P = [sp.Matrix([r.randrange(-5, 6) for _ in range(3)]) for _ in range(4)]
    V = abs(sp.Matrix.hstack(P[1] - P[0], P[2] - P[0], P[3] - P[0]).det()) / 6
    if V == 0: return None
    pts = ', '.join(f"$({p[0]},{p[1]},{p[2]})$" for p in P)
    return f"Find the volume of the tetrahedron with vertices {pts}.", sp.nsimplify(V)

@hgen('geometry', 'h_point_plane')
def h8(r):
    a, b, c_ = [r.randrange(-6, 7) or 1 for _ in range(3)]; d = r.randrange(-20, 21); P = [r.randrange(-9, 10) for _ in range(3)]
    val = sp.Abs(a * P[0] + b * P[1] + c_ * P[2] - d) / sp.sqrt(a * a + b * b + c_ * c_)
    if val == 0: return None
    return (f"Find the distance from the point $({P[0]},{P[1]},{P[2]})$ to the plane ${sp.latex(a*x+b*y+c_*z)}={d}$."), sp.nsimplify(sp.simplify(val))

@hgen('geometry', 'h_angle_bisector')
def h9(r):
    while True:
        a, b, c_ = sorted(r.sample(range(3, 25), 3))
        if a + b > c_: break
    # bisector from the vertex between sides b and c (opposite side a)
    t = sp.sqrt(b * c_ * (1 - sp.Rational(a * a, (b + c_) ** 2)))
    return (f"In triangle $ABC$, $BC={a}$, $CA={b}$, $AB={c_}$. The bisector of angle $A$ meets $BC$ at $D$. "
            f"Find $AD$ exactly."), sp.nsimplify(sp.simplify(t))

@hgen('algebra', 'h_poly_remainder')
def h10(r):
    p_, q_ = r.randrange(-4, 5), r.randrange(-4, 5); N = r.randrange(8, 40)
    rem = sp.rem(x**N, x**2 - p_ * x + q_, x)
    t = r.randrange(2, 6)
    return (f"Let $R(x)$ be the remainder when $x^{{{N}}}$ is divided by ${sp.latex(x**2 - p_*x + q_)}$. Compute $R({t})$."), sp.expand(rem.subs(x, t))

@hgen('probability', 'h_pattern_wait')
def h11(r):
    L = r.randrange(3, 6); pat = ''.join(r.choice('HT') for _ in range(L))
    # expected flips until pattern: sum of 2^k over k where prefix==suffix (Conway)
    val = sum(2 ** k_ for k_ in range(1, L + 1) if pat[:k_] == pat[-k_:])
    return (f"A fair coin is flipped repeatedly. What is the expected number of flips until the sequence {pat} first "
            f"appears as consecutive flips?"), val

@hgen('combinatorics', 'h_necklaces')
def h12(r):
    n_ = r.randrange(5, 13); kk = r.randrange(2, 5)
    val = sp.Rational(sum(sp.totient(d) * kk ** (n_ // d) for d in sp.divisors(n_)), n_)
    return (f"How many distinct necklaces of ${n_}$ beads can be made using beads of ${kk}$ colours, if two necklaces "
            f"are the same when one is a rotation of the other (reflections count as different)?"), int(val)

@hgen('combinatorics', 'h_partitions')
def h13(r):
    n_ = r.randrange(15, 60); kmax = r.randrange(3, 7)
    from sympy.utilities.iterables import partitions
    val = sum(1 for pp in partitions(n_, k=kmax))
    return f"In how many ways can ${n_}$ be written as a sum of positive integers each at most ${kmax}$ (order does not matter)?", val

@hgen('algebra', 'h_lagrange_min')
def h14(r):
    a, b, c_ = [r.randrange(1, 8) for _ in range(3)]; d = r.randrange(3, 30)
    return (f"Real numbers $x,y,z$ satisfy ${a}x+{b}y+{c_}z={d}$. Find the minimum possible value of $x^2+y^2+z^2$."), sp.Rational(d * d, a * a + b * b + c_ * c_)

@hgen('calculus', 'h_arith_geo_series')
def h15(r):
    p_ = r.randrange(2, 7); ex = r.choice([1, 2, 3])
    s = sp.summation(k**ex / sp.Integer(p_)**k, (k, 1, sp.oo))
    return f"Compute $\\displaystyle\\sum_{{k=1}}^{{\\infty}} \\frac{{k^{{{ex}}}}}{{{p_}^k}}$ exactly.", sp.nsimplify(sp.simplify(s))

@hgen('combinatorics', 'h_digit_sum_count')
def h16(r):
    nd = r.randrange(3, 7); s_ = r.randrange(5, 9 * nd - 4)
    dp = {0: 1}
    for pos in range(nd):
        nx = {}
        for v, c in dp.items():
            for dg in range(1 if pos == 0 else 0, 10):
                nx[v + dg] = nx.get(v + dg, 0) + c
        dp = nx
    return f"How many ${nd}$-digit positive integers (no leading zero) have digit sum ${s_}$?", dp.get(s_, 0)

@hgen('calculus', 'h_improper_integral')
def h17(r):
    a = r.randrange(1, 6); kind = r.choice(['gauss', 'exp_poly', 'rational'])
    if kind == 'gauss':
        nn = r.choice([0, 2, 4]); e = sp.integrate(x**nn * sp.exp(-a * x**2), (x, -sp.oo, sp.oo))
        q = f"Evaluate $\\displaystyle\\int_{{-\\infty}}^{{\\infty}} x^{{{nn}}} e^{{-{a}x^2}}\\,dx$."
    elif kind == 'exp_poly':
        nn = r.randrange(1, 6); e = sp.integrate(x**nn * sp.exp(-a * x), (x, 0, sp.oo))
        q = f"Evaluate $\\displaystyle\\int_0^{{\\infty}} x^{{{nn}}} e^{{-{a}x}}\\,dx$."
    else:
        b = r.randrange(1, 6); e = sp.integrate(1 / ((x**2 + a**2) * (x**2 + b**2)), (x, -sp.oo, sp.oo)) if a != b else None
        if e is None: return None
        q = f"Evaluate $\\displaystyle\\int_{{-\\infty}}^{{\\infty}} \\frac{{dx}}{{(x^2+{a*a})(x^2+{b*b})}}$."
    return q, sp.simplify(e)

def weight(gid): return 2.0 if gid in HARD else 1.0
