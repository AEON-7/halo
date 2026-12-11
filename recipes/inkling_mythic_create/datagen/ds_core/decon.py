"""13-gram overlap check of rows vs eval copies available on the box (PHYBench public questions). usage: decon.py rows/PH.jsonl [...] -> prints counts, writes decon/hits.jsonl (ids only)."""
import json, re, sys, glob, os
W = re.compile(r"[a-z0-9]+")
def grams(t, n=13):
    w = W.findall(t.lower()); return {hash(tuple(w[i:i + n])) for i in range(len(w) - n + 1)} if len(w) >= n else set()
def strs(o):
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for v in o.values(): yield from strs(v)
    elif isinstance(o, list):
        for v in o: yield from strs(v)
H = os.path.dirname(os.path.abspath(__file__)); eg = set(); src = []
for p in [x for x in glob.glob(H + "/decon/*.json") if not os.path.basename(x).startswith("hits_")]:
    d = json.load(open(p)); n0 = len(eg)
    for s in strs(d): eg |= grams(s)
    src.append((os.path.basename(p), len(eg) - n0))
tot = hit = 0; hits = []
for p in sys.argv[1:]:
    for l in open(p):
        r = json.loads(l); tot += 1
        if grams(" ".join(m["content"] for m in r["messages"])) & eg: hit += 1; hits.append(r["id"])
json.dump(hits, open(H + "/state/decon_hits.json", "w"))
print(json.dumps({"eval_sources_grams": src, "rows": tot, "13gram_hits": hit, "hit_ids": hits[:20]}))
