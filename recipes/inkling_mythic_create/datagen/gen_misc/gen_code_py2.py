#!/usr/bin/env python3
# Advanced/secure Python + best-vs-merely-working tradeoff rows, exec-verified in a bwrap sandbox (no net, rlimits) on the box.
import json,re,os,ast,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP=float(os.environ.get("CAP_USD","1.1"))
MODEL=os.environ.get("OR_MODEL","qwen/qwen3-coder")
SBX="/workspace/halo/gen/sandbox_py.sh"
# ---- Type 1: advanced data-structures / systems / secure (distinct from round-2 web/crypto set) ----
ADV=[
"a Bloom filter with configurable false-positive rate (derive m,k), with add/contains and a test on fp bounds",
"consistent hashing with virtual nodes and a test showing minimal remapping when a node is removed",
"a Merkle tree over a list of byte leaves with a root and inclusion proofs, and proof verify tests",
"an in-memory write-ahead log + checkpoint replay giving crash-consistent state, with a replay test",
"a last-writer-wins CRDT register and a grow-only counter that merge commutatively, with convergence tests",
"a Trie (prefix tree) with insert, search, startswith and delete, with tests",
"an interval tree supporting insert and overlap-query, with tests",
"a fixed-capacity ring buffer (bytes) with overwrite-oldest semantics and tests",
"a topological sort with cycle detection returning the cycle when present, with tests",
"a disjoint-set (union-find) with path compression and union by rank, with tests",
"a min-heap based Dijkstra shortest path on an adjacency dict, with tests",
"a streaming reservoir sampler (Algorithm R) with a seeded-RNG determinism test",
"a token-bucket and a leaky-bucket limiter compared, with tests for burst vs smoothing",
"a tiny SQL-ish query builder that emits parameterized (text, params) with no string interpolation, with injection-safety tests",
"a finite state machine engine (states/transitions/guards) raising on illegal transitions, with tests",
"an LRU cache with per-entry TTL and O(1) ops using a doubly linked list + dict, with eviction/expiry tests",
"a byte-stream framing codec (length-prefixed) with a partial-buffer reassembler, with tests",
"a stable external-merge of pre-sorted iterators (heapq.merge-style) by key, with tests",
"a rate-limited retry with exponential backoff + full jitter returning after success, with a seeded deterministic test",
"a schema validator for nested dict data (types, required, enums, ranges) returning a list of path-errors, with tests",
"a simple B-tree node split on insert (order m) keeping keys sorted, with a split-correctness test",
"a sliding-window counter rate limiter (sub-windows) approximating a rolling window, with tests",
"a priority queue with decrease-key support via an index map, with tests",
"a deterministic top-k using a bounded min-heap over a stream, with tests",
"a safe arithmetic expression evaluator over +,-,*,/,() using an AST walk (no eval), rejecting names/calls, with tests",
"a content-addressable store mapping sha256 -> bytes with dedup and integrity verify on read, with tests",
"a cooperative async rate limiter (token bucket) as an async context manager tested with asyncio and a fake clock",
"a circuit breaker (closed/open/half-open) with a rolling failure window, tested deterministically",
]
# ---- Type 2: best-vs-merely-working (naive + improved + tradeoff) ----
BVW=[
"two-sum: a naive O(n^2) scan vs an O(n) hash-map solution",
"deduplicate a list preserving order: a naive 'in list' O(n^2) vs a set-tracking O(n) approach",
"fibonacci: naive exponential recursion vs memoized/iterative O(n)",
"substring search: naive O(nm) vs a prefix-function (KMP) O(n+m)",
"counting word frequencies: manual dict increment vs collections.Counter, discuss readability vs control",
"flattening a nested list: recursion vs an explicit stack (recursion-depth tradeoff)",
"computing a running median: re-sort each step O(n log n) vs two-heap O(log n) per insert",
"checking anagrams: sort-based O(n log n) vs frequency-count O(n)",
"merging k sorted lists: concatenate-then-sort vs a heap-based k-way merge",
"finding the top-k largest: full sort vs heapq.nlargest / bounded heap",
"removing duplicates from a stream with memory limits: full set vs a Bloom filter (accuracy tradeoff)",
"parsing a large file to sum a column: readlines() into memory vs a streaming generator",
]
SYS_ADV=("You are a staff engineer writing production-grade, SECURE Python. Beyond stdlib you MAY import ONLY: "
 "cryptography, fastapi, starlette, httpx, flask, werkzeug, pydantic, numpy, aiohttp. Tests MUST run fully OFFLINE "
 "(no network/sockets/files). Reply EXACTLY:\n<EXPLANATION>\n<=5 sentences: the design, the key correctness/security "
 "property, and one architecture tradeoff\n</EXPLANATION>\n<CODE>\nmodule code\n</CODE>\n<TESTS>\nself-contained tests "
 "using plain asserts inside def test(): that raises on failure; call test() on the last line; exercise edge cases\n"
 "</TESTS>\nNo markdown fences inside the tags.")
SYS_BVW=("You are a senior engineer teaching clean code. Show a NAIVE but working solution, then a BETTER one, and "
 "explain the tradeoff (time/space/readability/robustness). Pure stdlib + numpy only. Reply EXACTLY:\n<EXPLANATION>\n"
 "why the better version is better and what it trades off (<=5 sentences)\n</EXPLANATION>\n<NAIVE>\ndef solve_naive(...):"
 " ...\n</NAIVE>\n<BEST>\ndef solve_best(...): ...\n</BEST>\n<TESTS>\nplain-assert tests inside def test(): that call BOTH "
 "solve_naive and solve_best and assert they agree on several inputs incl. edge cases; call test() last\n</TESTS>\n"
 "No markdown fences inside tags.")
def grab(tag,s):
    m=re.search(r"<"+tag+r">\s*(.*?)\s*</"+tag+r">",s,re.S); return m.group(1).strip() if m else ""
def strip_fence(c):
    c=re.sub(r"^```[a-zA-Z]*\n","",c.strip()); c=re.sub(r"\n```$","",c); return c
def sbx(prog):
    try: ast.parse(prog)
    except Exception as e: return False,"ast:"+str(e)[:60]
    with tempfile.NamedTemporaryFile("w",suffix=".py",delete=False,dir="/workspace/halo/gen/_sbx") as f:
        f.write(prog); path=f.name
    try:
        r=subprocess.run([SBX,path],capture_output=True,text=True,timeout=60)
        return (r.returncode==0),(r.stderr or r.stdout)[-140:]
    except Exception as e: return False,str(e)[:70]
    finally:
        try: os.unlink(path)
        except Exception: pass
def do_adv(i,t):
    try: resp,_=or_client.chat([{"role":"system","content":SYS_ADV},{"role":"user","content":"TASK: write "+t}],model=MODEL,max_tokens=2000,temperature=0.3)
    except Exception: return {"ok":False}
    expl=grab("EXPLANATION",resp); code=strip_fence(grab("CODE",resp)); tests=strip_fence(grab("TESTS",resp))
    if not (expl and code and tests): return {"ok":False}
    ok,msg=sbx(code+"\n\n"+tests+"\n")
    if not ok:
        rep=("Run failed: "+msg+"\nReturn corrected <CODE>/<TESTS> that pass offline. Keep <EXPLANATION>.")
        try: r2,_=or_client.chat([{"role":"system","content":SYS_ADV},{"role":"user","content":"TASK: write "+t},
            {"role":"assistant","content":resp},{"role":"user","content":rep}],model=MODEL,max_tokens=2000,temperature=0.2)
        except Exception: return {"ok":False}
        c2=strip_fence(grab("CODE",r2)); t2=strip_fence(grab("TESTS",r2)); e2=grab("EXPLANATION",r2) or expl
        if c2 and t2:
            ok,msg=sbx(c2+"\n\n"+t2+"\n")
            if ok: code,tests,expl=c2,t2,e2
    if not ok: return {"ok":False,"m":msg}
    user=("Implement in secure, production-grade Python (stdlib + only cryptography/fastapi/flask/pydantic/numpy/httpx/"
          "aiohttp where needed): "+t+". Explain the design, the correctness/security property, and an architecture "
          "tradeoff, then give the implementation and thorough offline tests.")
    asst=(expl+"\n\n```python\n"+code+"\n```\n\nTests:\n```python\n"+tests+"\n```")
    return {"ok":True,"row":{"messages":[{"role":"user","content":user},{"role":"assistant","content":asst}],
        "source":"synthetic (advanced secure engineering)","generator":MODEL+"@openrouter",
        "verified_by":"bwrap exec sandbox (no net): tests pass (box)","domain":"code","subdomain":"advanced_python","task":t}}
def do_bvw(i,t):
    try: resp,_=or_client.chat([{"role":"system","content":SYS_BVW},{"role":"user","content":"TASK: "+t}],model=MODEL,max_tokens=1800,temperature=0.3)
    except Exception: return {"ok":False}
    expl=grab("EXPLANATION",resp); naive=strip_fence(grab("NAIVE",resp)); best=strip_fence(grab("BEST",resp)); tests=strip_fence(grab("TESTS",resp))
    if not (expl and naive and best and tests): return {"ok":False}
    prog=naive+"\n\n"+best+"\n\n"+tests+"\n"
    ok,msg=sbx(prog)
    if not ok:
        rep=("Run failed: "+msg+"\nReturn corrected <NAIVE>/<BEST>/<TESTS> where tests assert both agree. Keep <EXPLANATION>.")
        try: r2,_=or_client.chat([{"role":"system","content":SYS_BVW},{"role":"user","content":"TASK: "+t},
            {"role":"assistant","content":resp},{"role":"user","content":rep}],model=MODEL,max_tokens=1800,temperature=0.2)
        except Exception: return {"ok":False}
        n2=strip_fence(grab("NAIVE",r2)); b2=strip_fence(grab("BEST",r2)); t2=strip_fence(grab("TESTS",r2)); e2=grab("EXPLANATION",r2) or expl
        if n2 and b2 and t2:
            ok,msg=sbx(n2+"\n\n"+b2+"\n\n"+t2+"\n")
            if ok: naive,best,tests,expl=n2,b2,t2,e2
    if not ok: return {"ok":False,"m":msg}
    user=("For "+t+": show a naive but working Python solution, then a better one, and explain the tradeoff. Prove with tests that both agree.")
    asst=("**Tradeoff:** "+expl+"\n\nNaive (works, but costly):\n```python\n"+naive+"\n```\n\nBetter:\n```python\n"+best+
          "\n```\n\nEquivalence tests:\n```python\n"+tests+"\n```")
    return {"ok":True,"row":{"messages":[{"role":"user","content":user},{"role":"assistant","content":asst}],
        "source":"synthetic (best-vs-working, tradeoff)","generator":MODEL+"@openrouter",
        "verified_by":"bwrap exec sandbox: both solutions agree, tests pass (box)","domain":"code","subdomain":"tradeoff","task":t}}
JOBS=[("adv",i,t) for i,t in enumerate(ADV*2)]+[("bvw",i,t) for i,t in enumerate(BVW*2)]
def work(j):
    kind,i,t=j
    if or_client.ledger_total()>=or_client.GLOBAL_CAP: return None
    return do_adv(i,t) if kind=="adv" else do_bvw(i,t)
np=nf=0; seen=set()
with open("code_py2_candidates.jsonl","w") as out, ThreadPoolExecutor(max_workers=4) as ex:
    for f in as_completed([ex.submit(work,j) for j in JOBS]):
        d=f.result()
        if d is None: continue
        if d.get("ok"):
            key=d["row"]["messages"][0]["content"]
            if key in seen: continue
            seen.add(key); out.write(json.dumps(d["row"])+"\n"); out.flush(); np+=1
        else: nf+=1
        if (np+nf)%10==0: print(f"code_py2 pass={np} fail={nf} ledger=$%.3f"%or_client.ledger_total(),flush=True)
print(f"CODE_PY2 DONE pass={np} fail={nf} ledger=$%.4f"%or_client.ledger_total())
