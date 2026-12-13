#!/usr/bin/env python3
"""check_selftest.py RUN_SUFFIX -- asserts 100% strict pass on valid fixtures, 0% strict pass on broken ones, lenient behaviour for effort-0 thinking fixtures."""
import json, sys, os, collections
HERE = os.path.dirname(os.path.abspath(__file__)); suf = sys.argv[1] if len(sys.argv) > 1 else ""
ld = lambda n: [json.loads(l) for l in open(os.path.join(HERE, "results", f"scores_{n}{suf}.jsonl"))]
V, B = ld("valid"), ld("broken")
EFF0 = {"B2", "B3", "B4"}
res = dict(n_valid=len(V), n_broken=len(B), per_block={})
fails = []
for r in V:
    if not r["pass"]: fails.append(("valid_fail", r["id"], [c for c in r["checks"] if not c["ok"]][:2]))
    if r["block"] in EFF0 and not r.get("lenient_pass"): fails.append(("valid_lenient_fail", r["id"]))
for r in B:
    if r["pass"]: fails.append(("broken_pass", r["id"], r["seed"]))
    if r["block"] in EFF0:
        want_len = r["seed"] == 2
        if bool(r.get("lenient_pass")) != want_len: fails.append(("broken_lenient_mismatch", r["id"], r["seed"], r.get("lenient_pass")))
    if r["seed"] == 2 and r["block"] in EFF0 and r["obedient"]: fails.append(("thinking_fixture_marked_obedient", r["id"]))
for b in sorted({r["block"] for r in V}):
    v = [r for r in V if r["block"] == b]; br = [r for r in B if r["block"] == b]
    res["per_block"][b] = dict(valid_pass=sum(r["pass"] for r in v), n_valid=len(v), broken_pass=sum(r["pass"] for r in br), n_broken=len(br))
res["valid_pass_rate"] = sum(r["pass"] for r in V) / len(V); res["broken_pass_rate"] = sum(r["pass"] for r in B) / len(B)
res["failures"] = fails; res["ok"] = not fails and len(V) == 190 and len(B) == 380
json.dump(res, open(os.path.join(HERE, f"selftest_result{suf}.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in res.items() if k != "failures"}, indent=0)); print("failures", len(fails)); [print(f) for f in fails[:25]]
