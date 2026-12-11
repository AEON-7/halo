"""Build clean excerpt candidates from public-domain US Tax Court opinions + IRS revenue rulings (HF andrew-mitchel/*, MIT label on PD text) in /tmp/dsv/law (big disk). Run with /tmp/dsv/venv/bin/python."""
import pandas as pd, re, json, random, collections
random.seed(7)
cases = pd.read_parquet("/tmp/dsv/law/cases.parquet"); rr = pd.read_parquet("/tmp/dsv/law/revrul.parquet")
W = re.compile(r"[A-Za-z]+")
cnt = collections.Counter()
for t in cases.text.sample(1500, random_state=1): cnt.update(w.lower() for w in W.findall(t))
vocab = {w for w, c in cnt.items() if c >= 25}
def clean_ratio(s):
    ws = [w.lower() for w in W.findall(s)]
    return sum(w in vocab for w in ws) / max(1, len(ws))
def windows(text, n=2, size=(2200, 3600)):
    text = re.sub(r"\s+", " ", text)
    i = text.find("OPINION"); start = i + 7 if i > 0 else len(text) // 4
    out = []; pos = start
    for _ in range(40):
        if pos >= len(text) - size[0]: break
        e = min(len(text), pos + random.randint(*size)); seg = text[pos:e]
        k = seg.rfind(". ");
        if k > size[0] * 0.8: seg = seg[:k + 1]
        j = seg.find(". ")
        seg = seg[j + 2:] if 0 < j < 200 else seg
        if clean_ratio(seg) > 0.93 and seg.count("  ") == 0 and len(re.findall(r"[^\x00-\x7f]", seg)) == 0 and sum(c.isdigit() for c in seg) / len(seg) < 0.08: out.append(seg)
        pos += len(seg) + random.randint(0, 3000)
        if len(out) >= n: break
    return out
rows = []
def outcome(t):
    tail = re.sub(r"\s+", " ", t[-2500:]).lower()
    if re.search(r"decisions? will be entered (for|in favor of) (the )?petitioners?", tail) and "rule 155" not in tail: return "taxpayer"
    if re.search(r"decisions? will be entered (for|in favor of) (the )?respondent", tail) and "rule 155" not in tail: return "irs"
    return None
c2 = cases[(cases.year.astype(int) >= 1992) & (cases.text.str.len().between(8000, 90000))]
cnt_o = collections.Counter()
for _, r in c2.iterrows():
    oc = outcome(r.text)
    if not oc: continue
    for w in windows(r.text, 2):
        name = re.sub(r"\s+", " ", r.opinion_name).strip().title()
        rows.append({"kind": "case", "outcome": oc, "cite": f"{name} v. Commissioner, Docket No. {r.docket_number} (U.S. Tax Court, {r.year})", "src": r.filename, "excerpt": w}); cnt_o[oc] += 1
for _, r in rr.iterrows():
    t = r.text or ""
    if not (1500 < len(t) < 60000) or int(r.ruling_year or 0) < 1980: continue
    for w in windows(t, 1, (2000, 3200)):
        rows.append({"kind": "ruling", "outcome": "guidance", "cite": f"Rev. Rul. {r.ruling_year}-{r.ruling_number}", "src": f"revrul_{r.ruling_year}_{r.ruling_number}", "excerpt": w}); cnt_o["guidance"] += 1
random.shuffle(rows)
with open("/tmp/dsv/law/passages.jsonl", "w") as f:
    for i, x in enumerate(rows): x["pid"] = i; f.write(json.dumps(x) + "\n")
print(len(rows), dict(cnt_o))
