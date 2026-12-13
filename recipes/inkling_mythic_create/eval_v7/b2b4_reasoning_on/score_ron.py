#!/usr/bin/env python3
"""score_ron.py -- thin wrapper over the FROZEN src/score.py (byte-identical copy, manifest-verified). The ONLY change: EFF0 is emptied so B2/B3/B4 are scored
like the effort-0.9 blocks (B1/B5): pass = frozen verifier passes on the final answer after the last <|content_text|> (thinking block allowed; obedience not required)."""
import sys, os, json, gzip
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "src"))
import score
score.EFF0 = set()
if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--raw"); ap.add_argument("--tag"); ap.add_argument("--procs", type=int, default=6)
    a = ap.parse_args(); rdir = os.path.join(HERE, "results")
    rows = [json.loads(l) for l in open(a.raw)]; seen = {}
    for r in rows:
        if r["id"] in score.TASKS and r.get("finish") != "error": seen[(r["id"], r.get("seed"))] = r
    rows = list(seen.values()); print(a.tag, "rows", len(rows), flush=True)
    score.run(rows, a.tag, rdir, os.path.join(rdir, f"scores_{a.tag}.jsonl"), a.procs, 2)
    print("DONE", a.tag, flush=True)
