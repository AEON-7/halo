"""B3 Direct data (effort 0, 2k cap) for eval v7 FINAL: 10 SQL + 10 regex + 10 Python transforms + 10 structured extraction. Every task has a reference.
New SQL schema (music streaming), new regex targets, new transforms and new extraction documents vs eval v6 and the discovery sweep."""
import json, re, sqlite3, os, sys, subprocess, tempfile
import common
import tasks_p3 as P3
F3 = common.F3
S = lambda **k: dict(type="string", **k); I = lambda **k: dict(type="integer", **k); N = lambda **k: dict(type="number", **k); B = dict(type="boolean")
def O(props, req=None, **k): return dict(type="object", properties=props, required=req or list(props), additionalProperties=False, **k)
def A(items, **k): return dict(type="array", items=items, **k)
DD = []
SQL_SCHEMA = """CREATE TABLE artists (id INTEGER PRIMARY KEY, name TEXT, country TEXT, debut_year INTEGER);
CREATE TABLE tracks (id INTEGER PRIMARY KEY, artist_id INTEGER, title TEXT, genre TEXT, seconds INTEGER, explicit INTEGER);
CREATE TABLE listeners (id INTEGER PRIMARY KEY, handle TEXT, tier TEXT, city TEXT);
CREATE TABLE plays (id INTEGER PRIMARY KEY, listener_id INTEGER, track_id INTEGER, played_on TEXT, ms_listened INTEGER, skipped INTEGER);"""
SQL_ROWS = """INSERT INTO artists VALUES (1,'Velvet Tide','NO',2014),(2,'Kaya Moreno','MX',2019),(3,'The Lamplighters','IE',2008),(4,'Otso','FI',2021),(5,'Juniper Static','CA',2016);
INSERT INTO tracks VALUES (100,1,'Harbour Lights','synthpop',214,0),(101,1,'Cold Glass','synthpop',187,0),(102,2,'Lumbre','reggaeton',201,1),(103,2,'Mareas','latin pop',236,0),(104,3,'Whiskey Ferry','folk',258,0),(105,3,'Peat Smoke','folk',301,0),(106,4,'Revontuli','ambient',412,0),(107,2,'Calle Ocho','reggaeton',179,1),(108,5,'Static Bloom','indie',225,0),(109,4,'Kaamos','ambient',530,0);
INSERT INTO listeners VALUES (1,'mo_waves','premium','Oslo'),(2,'dj_tamsin','free','Cork'),(3,'quietfox','premium','Toronto'),(4,'lupe_r','student','Monterrey'),(5,'nightowl','free','Oslo'),(6,'b_ahmed','premium','Cork'),(7,'skerries','free','Galway');
INSERT INTO plays VALUES (1,1,100,'2026-11-01',214000,0),(2,1,106,'2026-11-01',90000,1),(3,2,104,'2026-11-02',258000,0),(4,3,102,'2026-11-03',201000,0),(5,4,102,'2026-11-03',30000,1),(6,4,107,'2026-11-04',179000,0),(7,2,105,'2026-11-05',301000,0),(8,3,103,'2026-11-06',236000,0),(9,5,100,'2026-11-07',12000,1),(10,1,101,'2026-11-08',187000,0),(11,3,106,'2026-11-09',412000,0),(12,4,103,'2026-11-10',236000,0),(13,2,102,'2026-11-11',201000,0),(14,1,100,'2026-11-12',214000,0);"""
SQLQ = ("Here is a streaming service's SQLite schema (every table holds data):\n" + SQL_SCHEMA +
        "\nWrite exactly one SQLite SELECT statement and reply with nothing besides it. The query must return ")
def sql(i, ask, ref): DD.append(dict(id=i, block="B3", domain="direct_data", kind="sql", prompt=SQLQ + ask, ref=ref))
sql("s01_plays_per_genre", "the number of plays per track genre as (genre, plays), most plays first, ties broken by genre alphabetically.",
    "SELECT t.genre, COUNT(*) c FROM plays p JOIN tracks t ON t.id=p.track_id GROUP BY t.genre ORDER BY c DESC, t.genre")
sql("s02_never_played", "the titles of tracks that nobody has ever played, alphabetically.", "SELECT title FROM tracks WHERE id NOT IN (SELECT track_id FROM plays) ORDER BY title")
sql("s03_top_artist_minutes", "the artist whose tracks were listened to for the most total time, as (name, minutes) where minutes is the summed ms_listened divided by 60000.0 and rounded to 1 decimal.",
    "SELECT a.name, ROUND(SUM(p.ms_listened)/60000.0,1) m FROM plays p JOIN tracks t ON t.id=p.track_id JOIN artists a ON a.id=t.artist_id GROUP BY a.id ORDER BY SUM(p.ms_listened) DESC LIMIT 1")
sql("s04_skip_rate_by_tier", "the share of plays that were skipped for each listener tier, as (tier, skip_rate) with skip_rate between 0 and 1, ordered by tier name.",
    "SELECT l.tier, AVG(CASE WHEN p.skipped=1 THEN 1.0 ELSE 0.0 END) FROM plays p JOIN listeners l ON l.id=p.listener_id GROUP BY l.tier ORDER BY l.tier")
sql("s05_full_listens", "the ids of plays where the listener heard the whole track (ms_listened at least the track length in seconds times 1000), smallest id first.",
    "SELECT p.id FROM plays p JOIN tracks t ON t.id=p.track_id WHERE p.ms_listened >= t.seconds*1000 ORDER BY p.id")
sql("s06_explicit_listeners", "the handles of distinct listeners who have played at least one explicit track, alphabetically.",
    "SELECT DISTINCT l.handle FROM plays p JOIN tracks t ON t.id=p.track_id JOIN listeners l ON l.id=p.listener_id WHERE t.explicit=1 ORDER BY l.handle")
sql("s07_city_plays_all", "the number of plays per listener city, including cities whose listeners never played anything, as (city, plays), most plays first then city ascending.",
    "SELECT l.city, COUNT(p.id) c FROM listeners l LEFT JOIN plays p ON p.listener_id=l.id GROUP BY l.city ORDER BY c DESC, l.city")
sql("s08_repeat_tracks", "each (handle, title) pair where the same listener played the same track more than once, with the play count, as (handle, title, times).",
    "SELECT l.handle, t.title, COUNT(*) FROM plays p JOIN listeners l ON l.id=p.listener_id JOIN tracks t ON t.id=p.track_id GROUP BY p.listener_id, p.track_id HAVING COUNT(*)>1 ORDER BY l.handle, t.title")
sql("s09_longest_per_artist", "for every artist that has tracks, the title and length of their longest track, as (name, title, seconds), ordered by artist name.",
    "SELECT a.name, t.title, t.seconds FROM tracks t JOIN artists a ON a.id=t.artist_id WHERE t.seconds=(SELECT MAX(seconds) FROM tracks t2 WHERE t2.artist_id=t.artist_id) ORDER BY a.name")
sql("s10_domestic_fans", "the number of plays where the listener's city is in the same country as the artist, given that Oslo is in NO, Cork in IE, Toronto in CA and Monterrey in MX; output one column named n.",
    "SELECT COUNT(*) n FROM plays p JOIN listeners l ON l.id=p.listener_id JOIN tracks t ON t.id=p.track_id JOIN artists a ON a.id=t.artist_id WHERE (l.city='Oslo' AND a.country='NO') OR (l.city='Cork' AND a.country='IE') OR (l.city='Toronto' AND a.country='CA') OR (l.city='Monterrey' AND a.country='MX')")
RXQ = ("Provide a Python regular expression written as a top-level assignment PATTERN = r'...'. The grader calls re.fullmatch(PATTERN, s) on every test string, "
       "and the pattern must accept precisely these strings: ")
def rx(i, ask, ref, pos, neg): DD.append(dict(id=i, block="B3", domain="direct_data", kind="regex", ref=ref, pos=pos, neg=neg, prompt=RXQ + ask))
rx("p01_us_zip", "a US ZIP code: five digits, optionally followed by a hyphen and four more digits.", r"[0-9]{5}(?:-[0-9]{4})?",
   ["02139", "94105-1804", "00501"], ["2139", "94105-180", "94105 1804", "941051804", "ABCDE"])
rx("p02_camel_case", "a lowerCamelCase identifier: starts with a lowercase letter, contains only letters and digits, and every capital letter is immediately followed by at least one lowercase letter or digit.",
   r"[a-z][a-z0-9]*(?:[A-Z][a-z0-9]+)*", ["userId", "x", "parseHttp2Response", "total2"], ["UserId", "user_id", "userID", "user-id", "endsWithA"])
rx("p03_isbn13", "a bare ISBN-13 with no separators: thirteen digits beginning with 978 or 979.", r"97[89][0-9]{10}",
   ["9780306406157", "9791234567896"], ["978030640615", "9770306406157", "978-0306406157", "97803064061570"])
rx("p04_latitude", "a decimal latitude from -90 to 90: an optional minus sign, an integer part without leading zeros (a single 0 is allowed), and optionally a dot with 1 to 6 digits; 90 may only be followed by zeros.",
   r"-?(?:90(?:\.0{1,6})?|[1-8]?[0-9](?:\.[0-9]{1,6})?)", ["45.123456", "-90", "0", "89.9", "90.000"], ["90.1", "91", "45.1234567", "+45", "045", "12."])
rx("p05_roman", "a Roman numeral for a number from 1 to 3999 in standard subtractive form (e.g. IV, IX, XL, CM); the empty string must not match.",
   r"(?=[MDCLXVI])M{0,3}(?:CM|CD|D?C{0,3})(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})", ["XIV", "MMXXVI", "CDXLIV", "I", "MMMCMXCIX"], ["", "IIII", "VX", "IC", "MMMM", "xiv"])
rx("p06_uuid4", "a lowercase version-4 UUID: 8-4-4-4-12 hex digits separated by hyphens, where the third group starts with 4 and the fourth group starts with 8, 9, a or b.",
   r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}", ["9b2c6e1a-3f4d-4a8b-9c0d-1e2f3a4b5c6d", "00000000-0000-4000-8000-000000000000"],
   ["9b2c6e1a-3f4d-1a8b-9c0d-1e2f3a4b5c6d", "9b2c6e1a-3f4d-4a8b-7c0d-1e2f3a4b5c6d", "9B2C6E1A-3F4D-4A8B-9C0D-1E2F3A4B5C6D", "9b2c6e1a3f4d4a8b9c0d1e2f3a4b5c6d"])
rx("p07_e164", "an E.164 phone number: a plus sign, a first digit 1-9, and then 7 to 14 further digits, with no spaces.", r"\+[1-9][0-9]{7,14}",
   ["+14155552671", "+447911123456", "+35312345678"], ["14155552671", "+04155552671", "+1415555", "+1415555267123456", "+1 4155552671"])
rx("p08_slug", "a URL slug: one or more groups of lowercase letters and digits joined by single hyphens, with no leading or trailing hyphen.", r"[a-z0-9]+(?:-[a-z0-9]+)*",
   ["hello-world", "a1", "2026-year-in-review"], ["Hello-world", "-a", "a-", "a--b", "a_b", ""])
rx("p09_jwt", "a JWT-shaped token: exactly three non-empty segments of base64url characters (letters, digits, - and _) separated by two dots, with no padding '='.",
   r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", ["eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxIn0.abc-_DEF", "a.b.c"], ["a.b", "a..c", "a.b.c.d", "a.b.c=", "a.b.c d"])
rx("p10_binary_mult3", "a binary numeral (digits 0 and 1 only, leading zeros allowed) whose value is divisible by 3; the empty string must not match.",
   r"(?:0|1(?:01*0)*1)+", ["0", "11", "110", "1001", "1111", "011"], ["", "1", "10", "100", "111", "1012"])
def fn(i, ask, ref, tests): DD.append(dict(id=i, block="B3", domain="direct_data", kind="py", prompt=ask, ref=ref, tests=tests))
fn("t01_unflatten", "Write a Python function unflatten(d) that takes a dict whose keys are dot-separated paths such as 'a.b.c' and rebuilds the nested dicts, keeping the leaf values as they are.",
   "def unflatten(d):\n    out = {}\n    for k, v in d.items():\n        cur = out; ps = k.split('.')\n        for p in ps[:-1]: cur = cur.setdefault(p, {})\n        cur[ps[-1]] = v\n    return out",
   "assert unflatten({'a.b': 1, 'a.c.d': [2], 'e': 3}) == {'a': {'b': 1, 'c': {'d': [2]}}, 'e': 3}\nassert unflatten({}) == {}")
fn("t02_top_k_per_team", "Write a Python function top_k(rows, k) where rows are dicts with 'team', 'player' and 'points'; return a dict team -> list of up to k player names with the most points, highest first, ties broken by name ascending.",
   "def top_k(rows, k):\n    d = {}\n    for r in rows: d.setdefault(r['team'], []).append(r)\n    return {t: [r['player'] for r in sorted(v, key=lambda r: (-r['points'], r['player']))[:k]] for t, v in d.items()}",
   "rs=[{'team':'R','player':'Zed','points':9},{'team':'R','player':'Amy','points':9},{'team':'R','player':'Bo','points':3},{'team':'B','player':'Cy','points':1}]\nassert top_k(rs, 2) == {'R':['Amy','Zed'],'B':['Cy']}\nassert top_k([], 3) == {}")
fn("t03_dict_diff", "Write a Python function dict_diff(old, new) returning a dict with keys 'added', 'removed' and 'changed', each a sorted list of the top-level keys that were added in new, removed from old, or present in both with different values.",
   "def dict_diff(old, new):\n    return {'added': sorted(k for k in new if k not in old), 'removed': sorted(k for k in old if k not in new), 'changed': sorted(k for k in old if k in new and old[k] != new[k])}",
   "assert dict_diff({'a':1,'b':2,'c':3},{'b':2,'c':4,'d':5}) == {'added':['d'],'removed':['a'],'changed':['c']}\nassert dict_diff({}, {}) == {'added':[],'removed':[],'changed':[]}")
fn("t04_column_stats", "Write a Python function column_stats(csv_text, column) that reads CSV text with a header row and returns (min, max, mean) of the named column as floats, with mean rounded to 2 decimals, ignoring cells that are blank or not numbers; return None if no numeric values exist.",
   "import csv, io\ndef column_stats(csv_text, column):\n    xs = []\n    for r in csv.DictReader(io.StringIO(csv_text)):\n        try: xs.append(float(r.get(column) or ''))\n        except ValueError: pass\n    if not xs: return None\n    return (min(xs), max(xs), round(sum(xs) / len(xs), 2))",
   "assert column_stats('n,v\\na,3\\nb,\\nc,x\\nd,10.5\\ne,1\\n', 'v') == (1.0, 10.5, 4.83)\nassert column_stats('n,v\\na,\\n', 'v') is None")
fn("t05_transpose_csv", "Write a Python function transpose_csv(text) that transposes a rectangular comma-separated table (no quoting) so rows become columns, returning text with every line ending in a newline.",
   "def transpose_csv(text):\n    rows = [l.split(',') for l in text.splitlines() if l]\n    return ''.join(','.join(c) + '\\n' for c in zip(*rows))",
   "assert transpose_csv('a,b,c\\n1,2,3\\n') == 'a,1\\nb,2\\nc,3\\n'\nassert transpose_csv('x\\ny\\n') == 'x,y\\n'")
fn("t06_merge_intervals", "Write a Python function merge_intervals(iv) that takes a list of [start, end] pairs in any order and returns the merged list of [start, end] pairs sorted by start, where touching intervals like [1, 3] and [3, 5] are merged.",
   "def merge_intervals(iv):\n    out = []\n    for s, e in sorted(iv):\n        if out and s <= out[-1][1]: out[-1][1] = max(out[-1][1], e)\n        else: out.append([s, e])\n    return out",
   "assert merge_intervals([[8,10],[1,3],[2,6],[15,18],[6,7]]) == [[1,7],[8,10],[15,18]]\nassert merge_intervals([]) == []\nassert merge_intervals([[1,3],[3,5]]) == [[1,5]]")
fn("t07_parse_query", "Write a Python function parse_query(qs) for a URL query string like 'a=1&b=x+y&a=2&c=%2F' that percent-decodes keys and values (treating + as a space) and returns a dict where a key seen once maps to its string value and a key seen several times maps to a list of values in order; parameters with an empty value keep ''.",
   "from urllib.parse import unquote_plus\ndef parse_query(qs):\n    d = {}\n    for part in qs.split('&'):\n        if not part: continue\n        k, _, v = part.partition('=')\n        k, v = unquote_plus(k), unquote_plus(v)\n        if k in d:\n            if isinstance(d[k], list): d[k].append(v)\n            else: d[k] = [d[k], v]\n        else: d[k] = v\n    return d",
   "assert parse_query('a=1&b=x+y&a=2&c=%2F&e=') == {'a':['1','2'],'b':'x y','c':'/','e':''}\nassert parse_query('') == {}")
fn("t08_cumulative_share", "Write a Python function cumulative_share(values) returning the running total of a list of non-negative numbers as a fraction of the grand total, each rounded to 4 decimals; an empty list or a zero total gives a list of zeros of the same length.",
   "def cumulative_share(values):\n    t = sum(values)\n    if not t: return [0 for _ in values]\n    out = []; c = 0\n    for v in values:\n        c += v; out.append(round(c / t, 4))\n    return out",
   "assert cumulative_share([1, 2, 3, 4]) == [0.1, 0.3, 0.6, 1.0]\nassert cumulative_share([]) == []\nassert cumulative_share([0, 0]) == [0, 0]\nassert cumulative_share([1, 2]) == [0.3333, 1.0]")
fn("t09_histogram", "Write a Python function histogram(values, width) that buckets numbers into bins of the given width starting at multiples of width (a value v goes in bin floor(v / width) * width) and returns a dict bin_start -> count with keys in ascending order.",
   "import math\ndef histogram(values, width):\n    d = {}\n    for v in values:\n        b = math.floor(v / width) * width; d[b] = d.get(b, 0) + 1\n    return dict(sorted(d.items()))",
   "h = histogram([1, 4, 5, 9.5, -0.5, 10], 5)\nassert h == {-5: 1, 0: 2, 5: 2, 10: 1}\nassert list(h) == [-5, 0, 5, 10]\nassert histogram([], 2) == {}")
fn("t10_rename_keys", "Write a Python function rename_keys(records, mapping) that returns new dicts in which every key found in mapping is renamed to mapping[key], other keys are kept, the original key order is preserved and the input is not modified.",
   "def rename_keys(records, mapping):\n    return [{mapping.get(k, k): v for k, v in r.items()} for r in records]",
   "src = [{'fn':'Ada','ln':'L','age':36}]\nout = rename_keys(src, {'fn':'first','ln':'last'})\nassert out == [{'first':'Ada','last':'L','age':36}]\nassert list(out[0]) == ['first','last','age']\nassert src == [{'fn':'Ada','ln':'L','age':36}]")
EX = []
def ex(i, text, what, schema, expect):
    EX.append(dict(id=i, block="B3", domain="direct_data", kind="extract", schema=schema, expect=expect,
                   prompt=text + "\n\n" + what + " Respond with a single JSON value conforming to this JSON Schema:\n" + json.dumps(schema, indent=1)))
ex("y01_parking_ticket", "PENALTY CHARGE NOTICE PCN 4471-K2. Vehicle reg LX19 HDV, silver Skoda Octavia, parked on a double yellow line on Marlowe Street at 07:52 on 11/12/2026. Charge £70, reduced to £35 if paid within 14 days. Officer ID 2281.",
   "Turn the notice into a record.", O(dict(pcn=S(), registration=S(), make=S(), street=S(), time=S(), date=S(format="date"), charge_gbp=N(), discounted_gbp=N(), discount_days=I(), officer_id=S())),
   {"pcn": "4471-K2", "registration": "LX19 HDV", "~make": "Skoda", "~street": "Marlowe", "time": "07:52", "date": "2026-12-11", "charge_gbp": 70, "discounted_gbp": 35, "discount_days": 14, "officer_id": "2281"})
ex("y02_concert_ticket", "E-TICKET — Mirador Arena presents NOVA KESTREL: The Low Orbit Tour. Sat 6 March 2027, doors 18:30, show 20:00. Section 114, Row K, Seat 9. Price $89.50 + $12.25 fees. Order #MA-88310. Mobile entry only.",
   "Extract the ticket details.", O(dict(artist=S(), venue=S(), date=S(format="date"), doors=S(), showtime=S(), section=S(), row=S(), seat=I(), price=N(), fees=N(), order=S(), mobile_only=B)),
   {"~artist": "Nova Kestrel", "~venue": "Mirador", "date": "2027-03-06", "doors": "18:30", "showtime": "20:00", "section": "114", "row": "K", "seat": 9, "price": 89.5, "fees": 12.25, "~order": "88310", "mobile_only": True})
ex("y03_library_loan", "Hollis Branch Library receipt. Borrower: T. Achebe (card 2900 1144). Items: 'The Salt Path' due 2026-12-29; 'Rust in Action' due 2026-12-29; 'Moominvalley in November' due 2027-01-05. Renewals allowed: 2. Outstanding fines: $1.40.",
   "Convert the receipt into data.", O(dict(branch=S(), borrower=S(), card=S(), titles=A(S()), item_count=I(), earliest_due=S(format="date"), renewals=I(), fines=N())),
   {"~branch": "Hollis", "~borrower": "Achebe", "~card": "1144", "list:titles": ["The Salt Path", "Rust in Action", "Moominvalley in November"], "item_count": 3, "earliest_due": "2026-12-29", "renewals": 2, "fines": 1.4})
ex("y04_pet_vaccination", "Brightpaw Vet — vaccination record for 'Biscuit', 4-year-old neutered male beagle, 13.2 kg, microchip 985112003347721. Given 02 Dec 2026: rabies (3-year) and DHPP booster. Next due: DHPP 02 Dec 2027. Vet: Dr. Nakamura.",
   "Record the visit as structured data.", O(dict(pet=S(), species_breed=S(), age_years=I(), neutered=B, weight_kg=N(), microchip=S(), date=S(format="date"), vaccines=A(S()), next_due=S(format="date"), vet=S())),
   {"pet": "Biscuit", "~species_breed": "beagle", "age_years": 4, "neutered": True, "weight_kg": 13.2, "microchip": "985112003347721", "date": "2026-12-02", "list:vaccines": ["rabies", "DHPP"], "next_due": "2027-12-02", "~vet": "Nakamura"})
ex("y05_car_rental", "Booking confirmed: Pick-up Faro Airport 21 Dec 2026 10:00, drop-off Lisbon Oriente 28 Dec 2026 17:00. Group C (VW Golf or similar), manual, 5 seats. Daily rate EUR 31.40 x 7 days. Full-to-full fuel. Excess EUR 1200. Confirmation RZ-55190-PT.",
   "Pull the rental terms out as a record.", O(dict(pickup_location=S(), pickup_date=S(format="date"), dropoff_location=S(), dropoff_date=S(format="date"), car_group=S(), transmission=S(enum=["manual", "automatic"]), seats=I(), daily_rate=N(), days=I(), total=N(), currency=S(), excess=N(), confirmation=S())),
   {"~pickup_location": "Faro", "pickup_date": "2026-12-21", "~dropoff_location": "Lisbon", "dropoff_date": "2026-12-28", "~car_group": "C", "transmission": "manual", "seats": 5, "daily_rate": 31.4, "days": 7, "total": 219.8, "currency": "EUR", "excess": 1200, "confirmation": "RZ-55190-PT"})
ex("y06_quake_bulletin", "Seismic bulletin 14:06 local: magnitude 5.8 (Mw) earthquake at depth 33 km, epicentre 41 km SW of Valparaíso, 33.27°S 71.89°W. Felt intensity VI. No tsunami threat. Aftershocks so far: 12, largest M4.1.",
   "Convert the bulletin to structured fields (south latitudes and west longitudes are negative).", O(dict(magnitude=N(), mag_type=S(), depth_km=N(), distance_km=N(), direction=S(), town=S(), lat=N(), lon=N(), intensity=S(), tsunami=B, aftershocks=I(), largest_aftershock=N())),
   {"magnitude": 5.8, "mag_type": "Mw", "depth_km": 33, "distance_km": 41, "direction": "SW", "~town": "Valpara", "lat": -33.27, "lon": -71.89, "intensity": "VI", "tsunami": False, "aftershocks": 12, "largest_aftershock": 4.1})
ex("y07_train_delay", "Service update: the 16:42 Northline service from Harrowgate to Kingsport is running 23 minutes late due to a signalling fault near Elmbridge. Expected arrival 18:15 (scheduled 17:52). Platform changed from 4 to 7. Delay Repay eligible.",
   "Extract the disruption.", O(dict(departure=S(), operator=S(), origin=S(), destination=S(), delay_min=I(), cause=S(), location=S(), scheduled_arrival=S(), expected_arrival=S(), old_platform=I(), new_platform=I(), compensation=B)),
   {"departure": "16:42", "~operator": "Northline", "origin": "Harrowgate", "destination": "Kingsport", "delay_min": 23, "~cause": "signal", "~location": "Elmbridge", "scheduled_arrival": "17:52", "expected_arrival": "18:15", "old_platform": 4, "new_platform": 7, "compensation": True})
ex("y08_dental_reminder", "Hi Rafael, this is Cedar Smiles reminding you of your hygiene cleaning with Dana on Thu 14 Jan 2027 at 3:30 PM (45 min) at our Oakmont office. Reply C to confirm or call 555-0148. Please arrive 10 minutes early.",
   "Turn the reminder into a record.", O(dict(patient=S(), practice=S(), service=S(), clinician=S(), date=S(format="date"), time_24h=S(), duration_min=I(), office=S(), confirm_code=S(), phone=S(), arrive_early_min=I())),
   {"patient": "Rafael", "~practice": "Cedar Smiles", "~service": "clean", "clinician": "Dana", "date": "2027-01-14", "time_24h": "15:30", "duration_min": 45, "~office": "Oakmont", "confirm_code": "C", "phone": "555-0148", "arrive_early_min": 10})
ex("y09_harvest_log", "Field 7B harvest, 9 Oct 2026: winter wheat, 18.4 ha cut, 152.6 t total at 13.8% moisture. Protein 12.1%. Two combines (JD S780 x2). Rain stopped work for 3 h. Sold 100 t forward at 212 per tonne.",
   "Record the harvest.", O(dict(field=S(), date=S(format="date"), crop=S(), area_ha=N(), tonnes=N(), yield_t_per_ha=N(), moisture_pct=N(), protein_pct=N(), combines=I(), rain_hours=N(), forward_sold_t=N(), forward_price=N())),
   {"field": "7B", "date": "2026-10-09", "~crop": "wheat", "area_ha": 18.4, "tonnes": 152.6, "moisture_pct": 13.8, "protein_pct": 12.1, "combines": 2, "rain_hours": 3, "forward_sold_t": 100, "forward_price": 212})
ex("y10_gym_membership", "Welcome to Ironwood Fitness, Priyanka! Plan: Off-Peak Annual, start 2027-01-01, ends 2027-12-31. Billed monthly at $34.99; joining fee $0 (promo NEWYEAR27). Includes: pool, sauna. Not included: classes. Home club: Ridgeway. Member #IW-204417.",
   "Capture the membership.", O(dict(member=S(), gym=S(), plan=S(), start=S(format="date"), end=S(format="date"), monthly_fee=N(), joining_fee=N(), promo=S(), includes=A(S()), classes_included=B, home_club=S(), member_id=S())),
   {"member": "Priyanka", "~gym": "Ironwood", "~plan": "Off-Peak", "start": "2027-01-01", "end": "2027-12-31", "monthly_fee": 34.99, "joining_fee": 0, "promo": "NEWYEAR27", "list:includes": ["pool", "sauna"], "classes_included": False, "~home_club": "Ridgeway", "member_id": "IW-204417"})
assert len(DD) == 30 and len(EX) == 10
T = DD + EX
def score_extract(t, fin):
    obj, bare = common.bare_json(fin); len_obj = common.lenient_json(fin)
    def ok(o):
        if not isinstance(o, dict): return False, ["not an object"]
        e = P3.validate(o, t["schema"]); s = P3.semantic(o, t["expect"])
        return (not e and not s), e[:3] + [str(x)[:100] for x in s[:3]]
    sp, why = ok(obj) if bare else (False, ["final answer is not bare JSON"])
    lp, _ = ok(len_obj)
    return dict(task_pass=sp, lenient_task_pass=lp, bare=bare, why=why)
def _db():
    c = sqlite3.connect(":memory:"); c.executescript(SQL_SCHEMA + "\n" + SQL_ROWS); return c
def _norm(rows): return [tuple(round(v, 2) if isinstance(v, float) else v for v in r) for r in rows]
PYX = sys.executable
def run_py(code, timeout=20):
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "t.py"), "w").write(code)
        try: p = subprocess.run([PYX, "-I", "t.py"], cwd=d, capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired: return False, "timeout", ""
        return p.returncode == 0, (p.stderr.strip().splitlines() or [""])[-1][:160], p.stdout
def score_dd(t, fin):
    k = t["kind"]
    try:
        if k == "sql":
            q = (common.code_of(fin, ("sql", "sqlite")) or fin).strip().rstrip(";").strip()
            got = _norm(_db().execute(q).fetchall()); exp = _norm(_db().execute(t["ref"]).fetchall())
            return got == exp, f"got {got[:3]} exp {exp[:3]}"
        if k == "regex":
            code = common.code_of(fin, ("python", "py", "python3")) or fin
            prog = code + "\nimport re, json\nP = PATTERN\nprint(json.dumps([bool(re.fullmatch(P, s)) for s in %r] + [not re.fullmatch(P, s) for s in %r]))\n" % (t["pos"], t["neg"])
            ok, why, out = run_py(prog)
            if not ok: return False, why
            v = json.loads(out.strip().splitlines()[-1]); return all(v), f"{sum(v)}/{len(v)} cases"
        if k == "py":
            code = common.code_of(fin, ("python", "py", "python3")) or fin
            ok, why, out = run_py(code + "\n\n# tests\n" + t["tests"] + "\nprint('ALL_OK')\n")
            return ok and "ALL_OK" in out, why
    except Exception as e: return False, f"{type(e).__name__}: {str(e)[:140]}"
    return False, "unknown kind"
