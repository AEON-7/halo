"""Pillar 4 (Mythic-Create eval v5.2): 40 NEW low-latency direct-mode tasks (reasoning_effort 0.0, 2048 cap):
20 Python functions (unit tests), 10 SVG drawings (XML + geometry assertions), 10 data tasks (SQLite queries, regex helpers, CSV -> JSON).
Two metrics per run: direct_mode_obedience (final answer via <|content_text|> with no <|content_thinking|> block) and direct_mode_task_pass
(the deterministic verifier passes on the final answer channel, whatever the mode)."""
import json, math, os, re, sqlite3, subprocess, sys, tempfile, colorsys
import xml.etree.ElementTree as ET
FN = []; SVG = []; DATA = []
def fn(i, prompt, tests): FN.append(dict(id=i, kind="py", prompt=prompt, tests=tests))
def svg(i, prompt, check): SVG.append(dict(id=i, kind="svg", prompt=prompt, check=check))
def data(i, kind, prompt, ref): DATA.append(dict(id=i, kind=kind, prompt=prompt, ref=ref))

fn("d01_merge_intervals", "Write a Python function merge_intervals(intervals) that takes a list of [start, end] pairs (unsorted) and returns a new list of merged [start, end] pairs sorted by start. Intervals that overlap or touch (one ends exactly where the next starts) are merged.",
   "assert merge_intervals([[1,3],[2,6],[8,10],[15,18]]) == [[1,6],[8,10],[15,18]]\nassert merge_intervals([[5,7],[1,5]]) == [[1,7]]\nassert merge_intervals([]) == []\nassert merge_intervals([[1,4],[0,0],[2,3]]) == [[0,0],[1,4]]\nassert [list(x) for x in merge_intervals([[3,3],[3,3]])] == [[3,3]]")
fn("d02_int_to_roman", "Write a Python function int_to_roman(n) that converts an integer 1..3999 to its standard Roman numeral string (subtractive notation, e.g. 4 -> 'IV').",
   "assert int_to_roman(1) == 'I'\nassert int_to_roman(4) == 'IV'\nassert int_to_roman(1994) == 'MCMXCIV'\nassert int_to_roman(3999) == 'MMMCMXCIX'\nassert int_to_roman(2026) == 'MMXXVI'\nassert int_to_roman(444) == 'CDXLIV'")
fn("d03_lru_cache", "Implement a Python class LRUCache with __init__(self, capacity), get(self, key) returning the value or -1 if missing, and put(self, key, value). Both operations must mark the key as most recently used; when a put exceeds capacity, evict the least recently used key.",
   "c = LRUCache(2); c.put(1, 1); c.put(2, 2)\nassert c.get(1) == 1\nc.put(3, 3)\nassert c.get(2) == -1\nc.put(4, 4)\nassert c.get(1) == -1 and c.get(3) == 3 and c.get(4) == 4\nc.put(3, 30); c.put(5, 5)\nassert c.get(4) == -1 and c.get(3) == 30")
fn("d04_top_k_words", "Write a Python function top_k_frequent(words, k) that returns the k most frequent strings in the list words, ordered by frequency (highest first) and alphabetically among equal frequencies.",
   "assert top_k_frequent(['i','love','leetcode','i','love','coding'], 2) == ['i','love']\nassert top_k_frequent(['the','day','is','sunny','the','the','the','sunny','is','is'], 4) == ['the','is','sunny','day']\nassert top_k_frequent(['b','a','c'], 2) == ['a','b']")
fn("d05_dijkstra", "Write a Python function dijkstra(graph, source) where graph maps each node to a list of (neighbor, weight) pairs with non-negative weights. Return a dict mapping every node that appears in the graph (as a key or a neighbor) to its shortest distance from source, using float('inf') for unreachable nodes.",
   "g = {'a': [('b', 7), ('c', 9), ('f', 14)], 'b': [('a', 7), ('c', 10), ('d', 15)], 'c': [('a', 9), ('b', 10), ('d', 11), ('f', 2)], 'd': [('b', 15), ('c', 11), ('e', 6)], 'e': [('d', 6), ('f', 9)], 'f': [('a', 14), ('c', 2), ('e', 9)], 'z': []}\nd = dijkstra(g, 'a')\nassert d == {'a': 0, 'b': 7, 'c': 9, 'd': 20, 'e': 20, 'f': 11, 'z': float('inf')}\nassert dijkstra({'x': [('y', 1.5)]}, 'x') == {'x': 0, 'y': 1.5}")
fn("d06_parse_duration", "Write a Python function parse_duration(s) that converts strings like '1h30m', '45s', '2d4h' or '1d2h3m4s' (units d, h, m, s, each at most once, in that order, at least one present) into a total number of seconds as an int, and raises ValueError for anything else (including empty strings).",
   "assert parse_duration('1h30m') == 5400\nassert parse_duration('45s') == 45\nassert parse_duration('2d4h') == 187200\nassert parse_duration('1d2h3m4s') == 93784\nfor bad in ['', '5x', 'h', '3m2h', '1h1h', '12']:\n    try:\n        parse_duration(bad); raise SystemExit('no error for ' + repr(bad))\n    except ValueError: pass")
fn("d07_spiral", "Write a Python function spiral_order(matrix) that returns the elements of a rectangular 2D list in clockwise spiral order starting from the top-left corner.",
   "assert spiral_order([[1,2,3],[4,5,6],[7,8,9]]) == [1,2,3,6,9,8,7,4,5]\nassert spiral_order([[1,2,3,4],[5,6,7,8],[9,10,11,12]]) == [1,2,3,4,8,12,11,10,9,5,6,7]\nassert spiral_order([]) == []\nassert spiral_order([[1],[2],[3]]) == [1,2,3]")
fn("d08_balanced", "Write a Python function is_balanced(s) that returns True when every bracket in s among (), [] and {} is correctly matched and nested; all other characters are ignored.",
   "assert is_balanced('a(b[c]{d}e)f')\nassert not is_balanced('(]')\nassert not is_balanced('([)]')\nassert is_balanced('')\nassert not is_balanced('((')\nassert is_balanced('{[()()]}x')")
fn("d09_rle", "Write two Python functions: rle_encode(s) that run-length encodes a string of letters as count followed by character (for example 'aaabcc' -> '3a1b2c'), and rle_decode(t) that inverts it (counts may have several digits).",
   "assert rle_encode('aaabcc') == '3a1b2c'\nassert rle_encode('') == ''\nassert rle_encode('a'*12 + 'b') == '12a1b'\nassert rle_decode('3a1b2c') == 'aaabcc'\nassert rle_decode('12a1b') == 'a'*12 + 'b'\nimport random\nr = random.Random(3)\nfor _ in range(50):\n    s = ''.join(r.choice('xyz') * r.randint(1, 15) for _ in range(r.randint(0, 6)))\n    assert rle_decode(rle_encode(s)) == s")
fn("d10_levenshtein", "Write a Python function levenshtein(a, b) returning the edit distance (insertions, deletions and substitutions all cost 1) between two strings.",
   "assert levenshtein('kitten', 'sitting') == 3\nassert levenshtein('', 'abc') == 3\nassert levenshtein('flaw', 'lawn') == 2\nassert levenshtein('same', 'same') == 0\nassert levenshtein('intention', 'execution') == 5")
fn("d11_topo_sort", "Write a Python function topo_sort(n, edges) for nodes 0..n-1 and a list of directed edges (u, v) meaning u must come before v. Return the lexicographically smallest valid ordering as a list, and raise ValueError if the graph has a cycle.",
   "assert topo_sort(4, [(1,0),(2,0),(3,1),(3,2)]) == [3,1,2,0]\nassert topo_sort(3, []) == [0,1,2]\nassert topo_sort(5, [(4,1),(0,1),(2,3)]) == [0,2,3,4,1]\ntry:\n    topo_sort(3, [(0,1),(1,2),(2,0)]); raise SystemExit('no cycle error')\nexcept ValueError: pass")
fn("d12_chunked", "Write a Python generator function chunked(iterable, size) that yields consecutive lists of at most size items from any iterable (the last chunk may be shorter) and raises ValueError if size < 1.",
   "assert list(chunked(range(7), 3)) == [[0,1,2],[3,4,5],[6]]\nassert list(chunked([], 2)) == []\nassert list(chunked(iter('abcd'), 2)) == [['a','b'],['c','d']]\nimport types\nassert isinstance(chunked([1], 1), types.GeneratorType)\ntry:\n    list(chunked([1], 0)); raise SystemExit('no error')\nexcept ValueError: pass")
fn("d13_flatten_dict", "Write a Python function flatten_dict(d, sep='.') that flattens nested dictionaries into a single-level dict whose keys are the joined key paths; non-dict values (including lists) are kept as they are, and empty nested dicts disappear.",
   "assert flatten_dict({'a': 1, 'b': {'c': 2, 'd': {'e': 3}}}) == {'a': 1, 'b.c': 2, 'b.d.e': 3}\nassert flatten_dict({'x': {'y': [1, 2]}, 'z': {}}, sep='/') == {'x/y': [1, 2]}\nassert flatten_dict({}) == {}")
fn("d14_sieve", "Write a Python function primes_up_to(n) that returns the list of all primes <= n using the sieve of Eratosthenes.",
   "assert primes_up_to(1) == []\nassert primes_up_to(2) == [2]\nassert primes_up_to(30) == [2,3,5,7,11,13,17,19,23,29]\nassert len(primes_up_to(100000)) == 9592")
fn("d15_lcs", "Write a Python function lcs(a, b) that returns one longest common subsequence of the two strings (any one if there are several).",
   "def _is_sub(s, t):\n    it = iter(t); return all(ch in it for ch in s)\nfor a, b, L in [('ABCBDAB', 'BDCABA', 4), ('', 'x', 0), ('AGGTAB', 'GXTXAYB', 4), ('abc', 'abc', 3)]:\n    s = lcs(a, b); assert len(s) == L and _is_sub(s, a) and _is_sub(s, b), (a, b, s)")
fn("d16_sliding_median", "Write a Python function sliding_median(nums, k) returning the list of medians (as floats) of every contiguous window of length k; for even k the median is the mean of the two middle values.",
   "assert sliding_median([1,3,-1,-3,5,3,6,7], 3) == [1.0,-1.0,-1.0,3.0,5.0,6.0]\nassert sliding_median([1,2,3,4], 2) == [1.5,2.5,3.5]\nassert sliding_median([5], 1) == [5.0]")
fn("d17_human_bytes", "Write a Python function human_bytes(n) that formats a non-negative byte count using binary units: below 1024 as '<n> B', otherwise in KiB, MiB, GiB or TiB (the largest unit with value >= 1, capped at TiB) with exactly one decimal place, for example 1536 -> '1.5 KiB'.",
   "assert human_bytes(0) == '0 B'\nassert human_bytes(1023) == '1023 B'\nassert human_bytes(1024) == '1.0 KiB'\nassert human_bytes(1536) == '1.5 KiB'\nassert human_bytes(5 * 1024**3) == '5.0 GiB'\nassert human_bytes(3 * 1024**5) == '3072.0 TiB'")
fn("d18_ipv4", "Write a Python function is_valid_ipv4(s) that returns True only for dotted-quad IPv4 addresses: exactly four decimal parts 0..255, no leading zeros (except the single digit 0), no spaces or signs.",
   "for s in ['192.168.0.1', '0.0.0.0', '255.255.255.255', '10.1.20.3']: assert is_valid_ipv4(s), s\nfor s in ['256.1.1.1', '1.1.1', '01.1.1.1', '1.1.1.1.1', ' 1.1.1.1', '1.-1.1.1', '1.1.1.a', '', '1..1.1']: assert not is_valid_ipv4(s), s")
fn("d19_grid_bfs", "Write a Python function shortest_path(grid, start, goal) where grid is a list of equal-length strings with '#' for walls and '.' for open cells, and start / goal are (row, col) tuples. Return the minimum number of 4-directional steps from start to goal, or -1 if it is unreachable.",
   "g = ['....#', '.##.#', '...#.', '#....']\nassert shortest_path(g, (0, 0), (3, 4)) == 7\nassert shortest_path(g, (0, 0), (0, 0)) == 0\nassert shortest_path(['.#.', '###', '...'], (0, 0), (2, 2)) == -1")
fn("d20_next_permutation", "Write a Python function next_permutation(nums) that returns a new list holding the next lexicographically greater permutation of nums, or the sorted ascending list if nums is already the greatest permutation.",
   "assert next_permutation([1,2,3]) == [1,3,2]\nassert next_permutation([3,2,1]) == [1,2,3]\nassert next_permutation([1,1,5]) == [1,5,1]\nassert next_permutation([1,3,2]) == [2,1,3]\nx = [2,3,1]; assert next_permutation(x) == [3,1,2] and x == [2,3,1]")

# ---------------- SVG ----------------
NS = "{http://www.w3.org/2000/svg}"
NAMED = dict(red=(255, 0, 0), crimson=(220, 20, 60), darkred=(139, 0, 0), yellow=(255, 255, 0), gold=(255, 215, 0), orange=(255, 165, 0), green=(0, 128, 0), lime=(0, 255, 0), limegreen=(50, 205, 50), black=(0, 0, 0), white=(255, 255, 255), blue=(0, 0, 255), gray=(128, 128, 128), grey=(128, 128, 128), amber=(255, 191, 0))
def rgb(c):
    c = (c or "").strip().lower()
    if c.startswith("#") and len(c) in (4, 7):
        h = c[1:]; h = "".join(ch * 2 for ch in h) if len(h) == 3 else h
        try: return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
        except ValueError: return None
    m = re.match(r"rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", c)
    if m: return tuple(int(x) for x in m.groups())
    m = re.match(r"hsl\(\s*([\d.]+)\s*,\s*([\d.]+)%\s*,\s*([\d.]+)%", c)
    if m: r_, g_, b_ = colorsys.hls_to_rgb(float(m.group(1)) / 360, float(m.group(3)) / 100, float(m.group(2)) / 100); return (int(r_ * 255), int(g_ * 255), int(b_ * 255))
    return NAMED.get(c)
def hue(c):
    t = rgb(c)
    if not t: return None
    h, l, s = colorsys.rgb_to_hls(*(x / 255 for x in t))
    if s < 0.25 or l < 0.08 or l > 0.95: return "neutral"
    d = h * 360
    return "red" if d < 20 or d >= 330 else "orange" if d < 42 else "yellow" if d < 70 else "green" if d < 170 else "blue" if d < 260 else "purple"
def fill_of(e):
    f = e.get("fill")
    st = e.get("style") or ""; m = re.search(r"fill\s*:\s*([^;]+)", st)
    return (m.group(1) if m else f)
def els(root, tag): return [e for e in root.iter() if e.tag in (NS + tag, tag)]
def fnum(v, d=0.0):
    try: return float(re.sub(r"[a-z%]+$", "", str(v).strip()))
    except Exception: return d
def pts(s): v = [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?(?:e-?\d+)?", s or "")]; return list(zip(v[0::2], v[1::2]))
def sv_traffic(r):
    cs = els(r, "circle") + els(r, "ellipse"); hs = {hue(fill_of(c)) for c in cs}
    return [("at least 3 circles (lamps)", len(cs) >= 3, len(cs)), ("red, yellow/orange and green lamps", {"red", "green"} <= hs and bool({"yellow", "orange"} & hs), hs)]
def sv_bars(r):
    vals = [3, 7, 2, 9, 5]; rs = [e for e in els(r, "rect") if fnum(e.get("height")) > 0]
    best = False
    for i in range(len(rs)):
        for j in range(i + 1, len(rs)):
            pass
    xs = sorted(rs, key=lambda e: fnum(e.get("x")))
    for a in range(len(xs) - 4):
        for sel in [xs[a:a + 5]]:
            h = [fnum(e.get("height")) for e in sel]
            if h[3] > 0 and all(abs(h[k] / h[3] - vals[k] / 9) < 0.05 for k in range(5)): best = True
    import itertools
    if not best and len(xs) <= 12:
        for sel in itertools.combinations(xs, 5):
            h = [fnum(e.get("height")) for e in sel]
            if h[3] > 0 and all(abs(h[k] / h[3] - vals[k] / 9) < 0.05 for k in range(5)): best = True; break
    return [("5 bars left-to-right with heights proportional to 3, 7, 2, 9, 5 (+/-5%)", best, [fnum(e.get("height")) for e in xs][:8])]
def sv_hexagon(r):
    ok = False; got = None
    for p in els(r, "polygon"):
        P = pts(p.get("points")); got = P
        if len(P) == 6 and all(abs(math.hypot(x - 100, y - 100) - 80) <= 1.0 for x, y in P): ok = True
    return [("a polygon with 6 vertices all 80 +/- 1 from (100, 100)", ok, got)]
def sv_checker(r):
    rs = els(r, "rect"); ws = sorted({round(fnum(e.get("width")), 2) for e in rs})
    cnt = max([sum(1 for e in rs if round(fnum(e.get("width")), 2) == w and abs(fnum(e.get("height")) - w) < 0.01) for w in ws] or [0])
    return [("at least 32 equal squares (one colour of the 8x8 board)", cnt >= 32, cnt)]
def sv_smiley(r):
    cs = els(r, "circle") + els(r, "ellipse"); rr = sorted([fnum(c.get("r") or c.get("rx")) for c in cs], reverse=True)
    paths = els(r, "path") + els(r, "polyline")
    return [("one large face circle and >= 2 smaller eye circles", len(rr) >= 3 and rr[1] < rr[0] * 0.5, rr[:4]), ("a mouth drawn as a path / arc", len(paths) >= 1, len(paths))]
def sv_target(r):
    cs = els(r, "circle"); cen = {}
    for c in cs: cen.setdefault((round(fnum(c.get("cx")), 1), round(fnum(c.get("cy")), 1)), set()).add(round(fnum(c.get("r")), 1))
    m = max([len(v) for v in cen.values()] or [0])
    return [("at least 5 concentric circles with distinct radii", m >= 5, m)]
def sv_pie(r):
    ps = els(r, "path"); arcs = [p for p in ps if re.search(r"[Aa]", p.get("d") or "")]; fills = {fill_of(p) for p in arcs}
    return [("3 slices drawn as arc paths", len(arcs) >= 3, len(arcs)), ("slices have distinct fills", len(fills) >= 3, fills)]
def sv_clock(r):
    cs = els(r, "circle"); hands = els(r, "line") + els(r, "path") + els(r, "polygon") + els(r, "rect")
    return [("clock face circle", len(cs) >= 1), ("12 hour ticks or numerals", len(els(r, "line")) + len(els(r, "text")) >= 12, (len(els(r, "line")), len(els(r, "text")))), ("at least 2 hands", len(hands) >= 2)]
def sv_star(r):
    ok = False; got = None
    for p in els(r, "polygon") + els(r, "polyline"):
        P = pts(p.get("points")); got = P
        if len(P) in (10, 11):
            cx = sum(x for x, _ in P[:10]) / 10; cy = sum(y for _, y in P[:10]) / 10; d = [math.hypot(x - cx, y - cy) for x, y in P[:10]]
            o, i = d[0::2], d[1::2]
            if (max(o) - min(o) < 0.05 * max(o) and max(i) - min(i) < 0.05 * max(o) and min(o) > 1.5 * max(i)) or (max(i) - min(i) < 0.05 * max(i) and max(o) - min(o) < 0.05 * max(i) and min(i) > 1.5 * max(o)): ok = True
    return [("a 10-vertex star polygon with alternating outer / inner radii", ok, (got or [])[:3])]
def sv_wave(r):
    pl = [len(pts(p.get("points"))) for p in els(r, "polyline")]; pa = [p.get("d") or "" for p in els(r, "path")]
    ok = any(n >= 20 for n in pl) or any(len(re.findall(r"[LlCcQqSsTt]", d)) >= 4 or len(re.findall(r"-?\d+(?:\.\d+)?", d)) >= 40 for d in pa)
    return [("a wave drawn as a polyline (>= 20 points) or curved path", ok, (pl, [len(d) for d in pa][:3]))]
svg("v01_traffic_light", "Draw a traffic light as a standalone SVG image: a dark rounded housing with red, amber and green lamps stacked vertically.", sv_traffic)
svg("v02_bar_chart", "Create an SVG bar chart (no JavaScript) of the values 3, 7, 2, 9, 5 for Mon through Fri, as vertical bars from left to right with axis labels.", sv_bars)
svg("v03_hexagon", "Write an SVG with viewBox 0 0 200 200 containing a regular hexagon as a single polygon centred at (100, 100) whose vertices are 80 units from the centre, filled teal with a dark outline.", sv_hexagon)
svg("v04_chessboard", "Produce an SVG of an 8x8 chessboard with alternating light and dark squares.", sv_checker)
svg("v05_smiley", "Draw a smiley face in SVG: a yellow face, two eyes, and a smiling mouth.", sv_smiley)
svg("v06_target", "Make an SVG archery target with five concentric rings in alternating colours.", sv_target)
svg("v07_pie", "Create an SVG pie chart with three slices of 50%, 30% and 20% in different colours, drawn with path arcs.", sv_pie)
svg("v08_clock", "Draw an analog clock face in SVG showing 3:00, with twelve hour marks and hour and minute hands.", sv_clock)
svg("v09_star", "Draw a five-pointed star in SVG as a single polygon with ten vertices, filled gold.", sv_star)
svg("v10_sine", "Plot two full periods of a sine wave in SVG with a horizontal axis line.", sv_wave)

# ---------------- data ----------------
SCHEMA = """CREATE TABLE departments (name TEXT PRIMARY KEY, budget REAL);
CREATE TABLE employees (id INTEGER PRIMARY KEY, name TEXT, dept TEXT REFERENCES departments(name), salary REAL, hire_date TEXT, manager_id INTEGER REFERENCES employees(id));
CREATE TABLE sales (id INTEGER PRIMARY KEY, emp_id INTEGER REFERENCES employees(id), amount REAL, sold_on TEXT);"""
ROWS = """INSERT INTO departments VALUES ('Engineering', 600000), ('Sales', 250000), ('Support', 150000), ('Research', 400000);
INSERT INTO employees VALUES (1,'Ada','Engineering',185000,'2019-03-01',NULL),(2,'Grace','Engineering',172000,'2020-07-15',1),(3,'Linus','Engineering',190000,'2021-01-10',1),
(4,'Mae','Sales',98000,'2018-11-05',NULL),(5,'Omar','Sales',105000,'2022-02-20',4),(6,'Priya','Sales',91000,'2023-06-01',4),(7,'Kofi','Support',64000,'2020-09-09',NULL),
(8,'Lena','Support',71000,'2024-01-08',7),(9,'Ivan','Research',150000,'2017-05-30',NULL),(10,'Sora','Research',158000,'2025-04-14',9),(11,'Tomas','Support',69000,'2025-08-01',7);
INSERT INTO sales VALUES (1,4,12000,'2026-01-15'),(2,5,8000,'2026-02-02'),(3,5,15500,'2026-03-30'),(4,6,4300,'2025-12-30'),(5,4,9100,'2026-06-11'),(6,6,7700,'2026-07-04'),(7,5,2500,'2025-11-20'),(8,4,300,'2027-01-02');"""
SQLP = "Our SQLite database has this schema:\n" + SCHEMA + "\nWrite one SQLite query that "
data("q01_top_paid", "sql", SQLP + "returns the name and salary of the three highest-paid employees, highest first.", "SELECT name, salary FROM employees ORDER BY salary DESC LIMIT 3")
data("q02_avg_salary", "sql", SQLP + "returns each department name with its average employee salary rounded to 2 decimals, ordered by department name.", "SELECT dept, ROUND(AVG(salary), 2) FROM employees GROUP BY dept ORDER BY dept")
data("q03_over_manager", "sql", SQLP + "returns the names of employees who earn more than their manager, in alphabetical order.", "SELECT e.name FROM employees e JOIN employees m ON e.manager_id = m.id WHERE e.salary > m.salary ORDER BY e.name")
data("q04_sales_2026", "sql", SQLP + "returns every employee in the Sales department with their total sales amount for calendar year 2026 (0 if none), ordered by that total descending.", "SELECT e.name, COALESCE(SUM(CASE WHEN s.sold_on BETWEEN '2026-01-01' AND '2026-12-31' THEN s.amount END), 0) t FROM employees e LEFT JOIN sales s ON s.emp_id = e.id WHERE e.dept = 'Sales' GROUP BY e.id ORDER BY t DESC")
data("q05_over_budget", "sql", SQLP + "returns the names of departments whose total salary bill exceeds their budget, alphabetically.", "SELECT d.name FROM departments d JOIN employees e ON e.dept = d.name GROUP BY d.name HAVING SUM(e.salary) > d.budget ORDER BY d.name")
data("r01_emails", "py", "Write a Python function extract_emails(text) using the re module that returns all email addresses in text in order of appearance (local part of letters, digits, dots, underscores, percent, plus or hyphens; a domain of labels separated by dots ending in a letters-only TLD of at least 2 characters).",
     "assert extract_emails('Contact ana.b+news@mail.example.org or ops@halcyon.dev, not foo@bar or @x.com.') == ['ana.b+news@mail.example.org', 'ops@halcyon.dev']\nassert extract_emails('none here') == []")
data("r02_log_line", "py", "Write a Python function parse_log_line(line) using a regular expression that parses lines like '2026-12-01 13:45:02 [ERROR] auth: token expired for user 42' into a dict with keys date, time, level, component and message (all strings), and returns None when the line does not match that format.",
     "assert parse_log_line('2026-12-01 13:45:02 [ERROR] auth: token expired for user 42') == {'date': '2026-12-01', 'time': '13:45:02', 'level': 'ERROR', 'component': 'auth', 'message': 'token expired for user 42'}\nassert parse_log_line('2027-01-09 00:00:59 [INFO] billing-sync: done: 12 rows') == {'date': '2027-01-09', 'time': '00:00:59', 'level': 'INFO', 'component': 'billing-sync', 'message': 'done: 12 rows'}\nassert parse_log_line('garbage line') is None")
data("r03_hex_color", "py", "Write a Python function is_hex_color(s) using a regular expression that returns True for CSS hex colours of the form #rgb or #rrggbb (case-insensitive) and False otherwise.",
     "for s in ['#fff', '#A1b2C3', '#000000']: assert is_hex_color(s), s\nfor s in ['fff', '#ffff', '#abcdeg', '#12345', ' #fff', '#fff ']: assert not is_hex_color(s), s")
CSV1 = "sku,name,price,qty,active\nA-100,Trail Mug,12.5,40,true\nA-101,Camp Stove,89.99,0,false\nB-200,Headlamp,24,15,true"
data("j01_csv_json", "json", "Convert this CSV into a JSON array of objects, one per row, with numbers as JSON numbers and true/false as JSON booleans:\n\n" + CSV1,
     [{"sku": "A-100", "name": "Trail Mug", "price": 12.5, "qty": 40, "active": True}, {"sku": "A-101", "name": "Camp Stove", "price": 89.99, "qty": 0, "active": False}, {"sku": "B-200", "name": "Headlamp", "price": 24, "qty": 15, "active": True}])
CSV2 = 'id,city,notes\n1,"Portland, OR","rainy, green"\n2,Austin,"says ""howdy"""\n3,"St. Louis",'
data("j02_csv_quoted", "json", "Turn this CSV (standard quoting rules) into a JSON array of objects keyed by the header; id should be a number and an empty field should become null:\n\n" + CSV2,
     [{"id": 1, "city": "Portland, OR", "notes": "rainy, green"}, {"id": 2, "city": "Austin", "notes": 'says "howdy"'}, {"id": 3, "city": "St. Louis", "notes": None}])
assert len(FN) == 20 and len(SVG) == 10 and len(DATA) == 10
TASKS = FN + SVG + DATA

THINK = "<|content_thinking|>"; TEXT = "<|content_text|>"; SPECIAL = re.compile(r"<\|[a-z_]+\|>")
F3 = chr(96) * 3
def final_text(raw):
    k = raw.rfind(TEXT); return (SPECIAL.sub("", raw[k + len(TEXT):]) if k >= 0 else ""), k >= 0
def blocks(t, langs=None):
    bl = re.findall(F3 + r"([A-Za-z0-9_+-]*)[ \t]*\r?\n(.*?)" + F3, t, re.S)
    return [b for l, b in bl if langs is None or l.lower() in langs]
def code_of(t, langs):
    b = blocks(t, langs) or blocks(t)
    return max(b, key=len) if b else t.strip()
def run_py(code, tests, timeout=20):
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "t.py"), "w").write(code + "\n\n# ---- tests ----\n" + tests + "\nprint('ALL_TESTS_PASSED')\n")
        try: p = subprocess.run([sys.executable, "t.py"], cwd=d, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired: return False, "timeout"
        return p.returncode == 0 and "ALL_TESTS_PASSED" in p.stdout, (p.stderr.strip().splitlines() or [""])[-1][:160]
def db():
    c = sqlite3.connect(":memory:"); c.executescript(SCHEMA + "\n" + ROWS); return c
def norm_rows(rows): return [tuple(round(v, 2) if isinstance(v, float) else v for v in r) for r in rows]
def score(task, rec):
    raw = rec.get("raw", ""); fin, has = final_text(raw)
    out = dict(obedient=bool(has and THINK not in raw), has_final=has and bool(fin.strip()), finish=rec.get("finish"), ctoks=rec.get("ctoks"))
    ok, why = False, "no final answer"
    if out["has_final"]:
        k = task["kind"]
        try:
            if k == "py":
                ok, why = run_py(code_of(fin, ("python", "py", "python3")), task.get("tests") or task["ref"])
            elif k == "svg":
                m = re.search(r"<svg\b.*?</svg>", fin, re.S | re.I); src = m.group(0) if m else None
                if not src: ok, why = False, "no <svg> element"
                else:
                    root = ET.fromstring(src); cs = [("root is <svg> with a viewBox or width/height", root.tag in (NS + "svg", "svg") and (root.get("viewBox") or (root.get("width") and root.get("height"))))] + [(n, v) for n, v, *_ in task["check"](root)]
                    bad = [n for n, v in cs if not v]; ok, why = not bad, "; ".join(bad)[:160]
            elif k == "sql":
                q = code_of(fin, ("sql", "sqlite")).strip().rstrip(";")
                got = norm_rows(db().execute(q).fetchall()); exp = norm_rows(db().execute(task["ref"]).fetchall())
                ok, why = got == exp, f"got {got[:4]} exp {exp[:4]}"
            elif k == "json":
                b = blocks(fin, ("json",)) or blocks(fin); src = max(b, key=len) if b else fin.strip()
                got = json.loads(src); ok = got == task["ref"] and all(type(a[x]) is type(e[x]) for a, e in zip(got, task["ref"]) for x in e); why = "" if ok else str(got)[:160]
        except Exception as e: ok, why = False, f"{type(e).__name__}: {str(e)[:140]}"
    out.update(task_pass=bool(ok), why=why if not ok else "")
    out["both"] = out["task_pass"] and out["obedient"]
    return out
