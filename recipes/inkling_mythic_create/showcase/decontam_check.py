#!/usr/bin/env python3
"""decontam_check.py: n-gram overlap of every showcase prompt (task text, excluding the shared deliverable-rules suffix) against all v4 training files.
Writes decontam_report.json. Flags any prompt sharing a 13-gram (word level, lowercased) with any training row; also reports 8-gram hit counts."""
import json, re, glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); # Training/eval rows to scan. Override with TRAIN_GLOB (colon-separated globs), e.g. a local download of
# AEON-7/Inkling-Mythic-Create-Data-v4 (+ the eval repo). Defaults: the staged recipe's eval_v4 files next to this folder,
# plus TRAIN_DIR (default /workspace/halo/mix_v4/final_v4) if present.
_REC = os.path.dirname(HERE)
if os.environ.get("TRAIN_GLOB"): TRAIN = sorted({f for g in os.environ["TRAIN_GLOB"].split(":") for f in glob.glob(g)})
else: TRAIN = sorted(glob.glob(os.path.join(os.environ.get("TRAIN_DIR", "/workspace/halo/mix_v4/final_v4"), "*.jsonl"))) + sorted(glob.glob(os.path.join(_REC, "eval", "*_v4.jsonl")))
assert TRAIN, "no training/eval files found; set TRAIN_GLOB"
tok = lambda s: re.findall(r"[a-z0-9]+", s.lower())
items = [json.loads(l) for l in open(os.path.join(HERE, "prompts.jsonl"))]
def body(p): return p["prompt"].split("\n\nDeliverable rules")[0]
G = {}
for it in items:
    w = tok(body(it))
    for n in (8, 13):
        for i in range(len(w) - n + 1): G.setdefault((n, " ".join(w[i:i + n])), set()).add(it["id"])
hits = {it["id"]: {"8": 0, "13": 0, "files13": []} for it in items}
for f in TRAIN:
    with open(f, errors="replace") as fh:
        for line in fh:
            w = tok(line); seen = set()
            for n in (8, 13):
                for i in range(len(w) - n + 1):
                    k = (n, " ".join(w[i:i + n]))
                    if k in G and k not in seen:
                        seen.add(k)
                        for pid in G[k]:
                            hits[pid][str(n)] += 1
                            if n == 13 and os.path.basename(f) not in hits[pid]["files13"]: hits[pid]["files13"].append(os.path.basename(f))
    print("scanned", os.path.basename(f), file=sys.stderr)
flag = [k for k, v in hits.items() if v["13"] > 0]
json.dump(dict(train_files=TRAIN, hits=hits, flagged_13gram=flag), open(os.path.join(HERE, "decontam_report.json"), "w"), indent=1)
print(json.dumps(dict(flagged_13gram=flag, any_8gram={k: v["8"] for k, v in hits.items() if v["8"]})))
