#!/usr/bin/env python3
# Wave-2 Python scale: advanced algorithms/systems + refactors + more tradeoff rows. deepseek-v3.1, exec-verified in bwrap sandbox.
import json,re,os,ast,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
MODEL=os.environ.get("OR_MODEL","deepseek/deepseek-chat-v3.1")
SBX="/workspace/halo/gen/sandbox_py.sh"
ADV2=[
"a Aho-Corasick multi-pattern matcher building the automaton and finding all matches, with tests",
"a skip list with probabilistic levels supporting insert/search/delete, with tests",
"a splay-tree-free self-balancing via an AVL tree with rotations, insert and height checks, with tests",
"a min-cost cache admission policy (TinyLFU-style sketch using count-min) with tests",
"a count-min sketch for frequency estimation with an over-estimate-only guarantee test",
"a HyperLogLog cardinality estimator (small precision) with an approximate-count tolerance test",
"a cooperative async task scheduler with priorities over asyncio, deterministic ordering test",
"a byte-range HTTP-style merge of overlapping intervals into canonical ranges, with tests",
"a tokenizer for a tiny expression language returning typed tokens, with tests",
"a recursive-descent parser for JSON (subset) producing Python objects, with tests",
"a safe YAML-free INI parser with sections and type coercion, with tests",
"a deterministic topological scheduler that also computes the critical path length, with tests",
"a bloom-filter-backed set with union of two filters (same params), with tests",
"a copy-on-write persistent vector supporting append and indexed read, with tests",
"a disjoint-interval set supporting add/remove/contains over integers, with tests",
"a priority-aging task queue preventing starvation with a deterministic tick, with tests",
"a streaming percentile estimator (P2 algorithm) with a tolerance test vs exact, with tests",
"a safe arithmetic evaluator supporting variables from a whitelist dict (no eval), with tests",
"a Levenshtein edit distance with a reconstructed alignment, with tests",
"a trie-based autocomplete returning top-k by frequency, with tests",
"a deterministic consistent-hash ring with weighted nodes, with remap-minimization test",
"a simple transactional key-value store with begin/commit/rollback, with tests",
"a rope data structure for efficient string concatenation and indexing, with tests",
"a sliding-window maximum using a monotonic deque, with tests",
"a BK-tree for fuzzy string lookup within an edit-distance threshold, with tests",
]
REFACTOR=[
("sum of squares of evens","def f(nums):\n    r=0\n    for i in range(len(nums)):\n        if nums[i]%2==0:\n            r=r+nums[i]*nums[i]\n    return r"),
("flatten one level","def f(ll):\n    out=[]\n    for x in ll:\n        for y in x:\n            out.append(y)\n    return out"),
("count words","def f(s):\n    d={}\n    ws=s.split(' ')\n    for w in ws:\n        if w in d:\n            d[w]=d[w]+1\n        else:\n            d[w]=1\n    return d"),
("dedupe keep order","def f(a):\n    out=[]\n    for x in a:\n        found=False\n        for y in out:\n            if y==x: found=True\n        if not found: out.append(x)\n    return out"),
("safe divide list","def f(nums,den):\n    res=[]\n    for n in nums:\n        res.append(n/den)\n    return res  # crashes if den==0"),
("group by parity","def f(nums):\n    e=[];o=[]\n    for n in nums:\n        if n%2==0: e.append(n)\n        else: o.append(n)\n    return [e,o]"),
("read config kv","def f(lines):\n    d={}\n    for line in lines:\n        parts=line.split('=')\n        d[parts[0]]=parts[1]\n    return d  # no strip, breaks on '=' in value"),
("max subarray (naive)","def f(a):\n    best=a[0]\n    for i in range(len(a)):\n        for j in range(i,len(a)):\n            s=sum(a[i:j+1])\n            if s>best: best=s\n    return best"),
("merge dicts summing","def f(a,b):\n    out={}\n    for k in a: out[k]=a[k]\n    for k in b:\n        if k in out: out[k]=out[k]+b[k]\n        else: out[k]=b[k]\n    return out"),
("validate email-ish","def f(s):\n    if '@' in s and '.' in s: return True\n    return False  # too permissive"),
("fib recursive","def f(n):\n    if n<2: return n\n    return f(n-1)+f(n-2)  # exponential"),
("find duplicates","def f(a):\n    dups=[]\n    for i in range(len(a)):\n        for j in range(i+1,len(a)):\n            if a[i]==a[j] and a[i] not in dups:\n                dups.append(a[i])\n    return dups"),
]
BVW2=[
"integer square root: float math.sqrt+int vs a pure-integer Newton/bisection method (precision tradeoff)",
"unique pairs summing to target: nested loops vs a seen-set single pass",
"rotating a list by k: slice concatenation vs in-place reversal trick (space tradeoff)",
"majority element: count with a dict vs Boyer-Moore voting (space tradeoff)",
"longest common prefix: compare-all vs vertical scanning with early exit",
"is-permutation of each other: sort-both vs Counter compare",
"kth largest: full sort vs heapq.nlargest / quickselect-ish",
"moving average over a stream: recompute window sum vs incremental add/subtract",
]
SYS_ADV=("You are a staff engineer writing production-grade, SECURE Python. Beyond stdlib import ONLY cryptography, numpy. "
 "Tests MUST run fully OFFLINE (no network/sockets/file writes). Reply EXACTLY:\n<EXPLANATION>\n<=5 sentences: design, the "
 "key correctness/security property, one architecture tradeoff\n</EXPLANATION>\n<CODE>\nmodule code\n</CODE>\n<TESTS>\n"
 "plain-assert tests inside def test(): that raises on failure; call test() on the last line; cover edge cases\n</TESTS>\n"
 "No markdown fences inside tags.")
SYS_REF=("You are a senior engineer improving legacy code. Given a messy function, produce a clean, correct, efficient, "
 "and safe rewrite named solve(...) with the SAME behavior (but fixing latent bugs), and explain what you improved and "
 "why. Pure stdlib only. Reply EXACTLY:\n<EXPLANATION>\n<=5 sentences: concrete improvements (correctness, complexity, "
 "safety, readability) and one tradeoff\n</EXPLANATION>\n<CODE>\ndef solve(...): clean implementation\n</CODE>\n<TESTS>\n"
 "plain-assert tests inside def test(): exercising normal and edge/bug cases on solve(); call test() last\n</TESTS>\n"
 "No markdown fences inside tags.")
SYS_BVW=("You are a senior engineer teaching clean code. Show a NAIVE working solution then a BETTER one and explain the "
 "tradeoff. Pure stdlib + numpy only. Reply EXACTLY:\n<EXPLANATION>\nwhy better and what it trades off (<=5 sentences)\n"
 "</EXPLANATION>\n<NAIVE>\ndef solve_naive(...): ...\n</NAIVE>\n<BEST>\ndef solve_best(...): ...\n</BEST>\n<TESTS>\nplain-"
 "assert tests inside def test(): calling BOTH and asserting they agree on several inputs incl edge cases; call test() "
 "last\n</TESTS>\nNo markdown fences inside tags.")
def grab(t,s):
    m=re.search(r"<"+t+r">\s*(.*?)\s*</"+t+r">",s,re.S); return m.group(1).strip() if m else ""
def sf(c):
    c=re.sub(r"^```[a-zA-Z]*\n","",c.strip()); c=re.sub(r"\n```$","",c); c=re.sub(r"^<[a-zA-Z/]+>\s*\n","",c.strip()); return c.strip()
def sbx(prog):
    try: ast.parse(prog)
    except Exception as e: return False,"ast:"+str(e)[:60]
    with tempfile.NamedTemporaryFile("w",suffix=".py",delete=False,dir="/workspace/halo/gen/_sbx") as f: f.write(prog); path=f.name
    try:
        r=subprocess.run([SBX,path],capture_output=True,text=True,timeout=60); return (r.returncode==0),(r.stderr or r.stdout)[-140:]
    except Exception as e: return False,str(e)[:70]
    finally:
        try: os.unlink(path)
        except Exception: pass
def retry(sysm,um,parse_build):
    try: resp,_=or_client.chat([{"role":"system","content":sysm},{"role":"user","content":um}],model=MODEL,max_tokens=2000,temperature=0.3)
    except Exception: return None
    res=parse_build(resp)
    if res and res[0]: return res
    if res is None: return None
    _,prog,_pieces=res
    rep="Run failed: "+(_pieces.get("msg","") if isinstance(_pieces,dict) else "")+"\nReturn corrected tagged blocks that pass offline. Keep <EXPLANATION>."
    try: resp2,_=or_client.chat([{"role":"system","content":sysm},{"role":"user","content":um},{"role":"assistant","content":resp},{"role":"user","content":rep}],model=MODEL,max_tokens=2000,temperature=0.2)
    except Exception: return None
    return parse_build(resp2)
def do_adv(t):
    um="TASK: write "+t
    def pb(resp):
        e=grab("EXPLANATION",resp);c=sf(grab("CODE",resp));te=sf(grab("TESTS",resp))
        if not(e and c and te): return (False,None,{"msg":"parse"})
        ok,msg=sbx(c+"\n\n"+te+"\n")
        return (ok,(e,c,te),{"msg":msg})
    r=retry(SYS_ADV,um,pb)
    if not r or not r[0]: return {"ok":False}
    e,c,te=r[1]
    user=("Implement in secure, production-grade Python (stdlib + only cryptography/numpy where needed): "+t+". Explain the design, the correctness/security property, and an architecture tradeoff, then give the implementation and thorough offline tests.")
    asst=(e+"\n\n```python\n"+c+"\n```\n\nTests:\n```python\n"+te+"\n```")
    return {"ok":True,"row":{"messages":[{"role":"user","content":user},{"role":"assistant","content":asst}],"source":"synthetic (advanced secure engineering)","generator":MODEL+"@openrouter","verified_by":"bwrap exec sandbox (no net): tests pass (box)","domain":"code","subdomain":"advanced_python","task":t}}
def do_ref(name,legacy):
    um="Refactor this legacy function (and fix any latent bugs):\n```python\n"+legacy+"\n```\nTask intent: "+name
    def pb(resp):
        e=grab("EXPLANATION",resp);c=sf(grab("CODE",resp));te=sf(grab("TESTS",resp))
        if not(e and c and te): return (False,None,{"msg":"parse"})
        ok,msg=sbx(c+"\n\n"+te+"\n")
        return (ok,(e,c,te),{"msg":msg})
    r=retry(SYS_REF,um,pb)
    if not r or not r[0]: return {"ok":False}
    e,c,te=r[1]
    user=("Refactor this function to be clean, correct, efficient and safe ("+name+"), fixing latent bugs, and explain what you improved:\n```python\n"+legacy+"\n```")
    asst=("**Refactor notes:** "+e+"\n\n```python\n"+c+"\n```\n\nTests:\n```python\n"+te+"\n```")
    return {"ok":True,"row":{"messages":[{"role":"user","content":user},{"role":"assistant","content":asst}],"source":"synthetic (refactor of representative legacy pattern)","generator":MODEL+"@openrouter","verified_by":"bwrap exec sandbox: refactor tests pass (box)","domain":"code","subdomain":"refactor","task":name}}
def do_bvw(t):
    um="TASK: "+t
    def pb(resp):
        e=grab("EXPLANATION",resp);n=sf(grab("NAIVE",resp));b=sf(grab("BEST",resp));te=sf(grab("TESTS",resp))
        if not(e and n and b and te): return (False,None,{"msg":"parse"})
        ok,msg=sbx(n+"\n\n"+b+"\n\n"+te+"\n")
        return (ok,(e,n,b,te),{"msg":msg})
    r=retry(SYS_BVW,um,pb)
    if not r or not r[0]: return {"ok":False}
    e,n,b,te=r[1]
    user=("For "+t+": show a naive but working Python solution, then a better one, and explain the tradeoff. Prove with tests that both agree.")
    asst=("**Tradeoff:** "+e+"\n\nNaive:\n```python\n"+n+"\n```\n\nBetter:\n```python\n"+b+"\n```\n\nEquivalence tests:\n```python\n"+te+"\n```")
    return {"ok":True,"row":{"messages":[{"role":"user","content":user},{"role":"assistant","content":asst}],"source":"synthetic (best-vs-working, tradeoff)","generator":MODEL+"@openrouter","verified_by":"bwrap exec sandbox: both agree, tests pass (box)","domain":"code","subdomain":"tradeoff","task":t}}
JOBS=[("a",t) for t in ADV2*2]+[("b",t) for t in BVW2]
def work(j):
    if or_client.ledger_total()>=or_client.GLOBAL_CAP: return None
    if j[0]=="a": return do_adv(j[1])
    if j[0]=="r": return do_ref(j[1],j[2])
    return do_bvw(j[1])
np=nf=0; seen=set()
with open("py4_candidates.jsonl","w") as out, ThreadPoolExecutor(max_workers=6) as ex:
    for f in as_completed([ex.submit(work,j) for j in JOBS]):
        d=f.result()
        if d is None: continue
        if d.get("ok"):
            key=d["row"]["messages"][0]["content"]
            if key in seen: continue
            seen.add(key); out.write(json.dumps(d["row"])+"\n"); out.flush(); np+=1
        else: nf+=1
        if (np+nf)%10==0: print(f"py4 pass={np} fail={nf} ledger=$%.3f"%or_client.ledger_total(),flush=True)
print(f"PY4 DONE pass={np} fail={nf} ledger=$%.4f"%or_client.ledger_total())
