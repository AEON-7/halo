#!/usr/bin/env python3
# Modern JavaScript (Node ESM), executed under Node's permission sandbox (no fs-write outside tmp, no child_process). Tests assert and throw on failure.
import json,re,os,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP=float(os.environ.get("CAP_USD","0.6"))
MODEL=os.environ.get("OR_MODEL","qwen/qwen3-coder")
NODE="/workspace/halo/mm/envs/tools/bin/node"
TASKS=[
"an LRU cache class with a max size and O(1) get/set using a Map, with tests for eviction order",
"a debounce() higher-order function (leading/trailing options) tested with a fake clock you implement",
"a deep structural equality function deepEqual(a,b) handling nested objects, arrays, Dates, and NaN, with tests",
"a safe JSON parse wrapper that returns a Result-like {ok,value|error} instead of throwing, with tests",
"a retry(fn,{attempts,baseMs}) with exponential backoff returning a promise, tested with a flaky mock",
"an event emitter class with on/off/once/emit and listener-isolation, with tests",
"a function to chunk an array into groups of n, validating n>=1, with edge-case tests",
"a tiny immutable 'produce' helper that returns a structurally-shared updated copy for plain objects, with tests",
"a currency-safe Money type using integer minor units with add/sub/format, with tests",
"a topological sort of a DAG given edges, detecting cycles, with tests",
"a function that validates an object against a small schema (required keys, types, enums) returning errors[], with tests",
"a sliding-window rate limiter class (requests per window ms) with tests using a fake clock",
"a memoize() that caches by a JSON key with an optional max-size, with tests",
"a function to deep-freeze a nested object and a test proving mutation throws in strict mode",
"a priority queue (binary heap) with push/pop/peek, with tests",
"a function to parse a query string into a nested object (a[b]=1 style), with tests",
"a promise pool that runs async tasks with a concurrency limit preserving result order, with tests",
"a function to group an array by a key selector into a Map, with tests",
"a small finite state machine factory (states, transitions, guards), with tests",
"a function to safely get a nested path value with a default (like lodash get), with tests",
"a stable sort-by multiple comparators utility, with tests",
"a function to detect and remove cycles when serializing an object to a safe JSON string, with tests",
"a tagged-template 'sql' helper that returns {text,values} with $1..$n placeholders (no interpolation into text), with tests",
"a once-per-key async lock (keyed mutex) that serializes concurrent calls per key, with tests",
]
SYS=("You write modern, clean Node.js ESM (import syntax). No external packages: use only built-ins (node:assert, "
     "node:crypto, node:util) and plain JS. Tests MUST be self-contained, run OFFLINE (no network, no fs writes, no "
     "child processes), use node:assert, and THROW on failure. Call the test runner on the last line so an "
     "uncaught failure exits nonzero. Reply EXACTLY:\n<EXPLANATION>\n<=4 sentences: design, correctness/edge handling, "
     "one tradeoff\n</EXPLANATION>\n<CODE>\nmodule code (may export)\n</CODE>\n<TESTS>\nself-contained tests using "
     "node:assert; define and invoke runTests() on the last line\n</TESTS>\nNo markdown fences inside tags. Keep "
     "everything in one module scope (tests can reference code directly; no imports between the two blocks).")
def grab(tag,s):
    m=re.search(r"<"+tag+r">\s*(.*?)\s*</"+tag+r">",s,re.S); return m.group(1).strip() if m else ""
def strip_fence(c):
    c=re.sub(r"^```[a-zA-Z]*\n","",c.strip()); c=re.sub(r"\n```$","",c); return c
def verify(code,tests):
    prog=code+"\n\n"+tests+"\n"
    with tempfile.TemporaryDirectory() as d:
        p=os.path.join(d,"prog.mjs"); open(p,"w").write(prog)
        try:
            r=subprocess.run([NODE,"--permission","--allow-fs-read="+d,p],
                capture_output=True,text=True,timeout=25)
            return (r.returncode==0),(r.stderr or r.stdout)[-140:]
        except Exception as e: return False,str(e)[:80]
def work(i_t):
    i,t=i_t
    if or_client.ledger_total()>=or_client.GLOBAL_CAP: return None
    try: resp,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"TASK: write "+t}],model=MODEL,max_tokens=1600,temperature=0.3)
    except Exception: return {"ok":False}
    expl=grab("EXPLANATION",resp); code=strip_fence(grab("CODE",resp)); tests=strip_fence(grab("TESTS",resp))
    if not code or not tests or not expl: return {"ok":False}
    ok,msg=verify(code,tests)
    if not ok:
        rep=("Node run failed: "+msg+"\nReturn corrected <CODE> and <TESTS> that run clean under node --permission "
             "(no fs writes, no imports between blocks). Keep <EXPLANATION>.")
        try: resp2,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"TASK: write "+t},
            {"role":"assistant","content":resp},{"role":"user","content":rep}],model=MODEL,max_tokens=1600,temperature=0.2)
        except Exception: return {"ok":False,"m":msg}
        c2=strip_fence(grab("CODE",resp2)); t2=strip_fence(grab("TESTS",resp2)); e2=grab("EXPLANATION",resp2) or expl
        if c2 and t2:
            ok,msg=verify(c2,t2)
            if ok: code,tests,expl=c2,t2,e2
    if not ok: return {"ok":False,"m":msg}
    user=("Write clean, modern Node.js (ESM, built-ins only) for: "+t+". Explain the design and one tradeoff, then give the implementation and self-contained assert-based tests.")
    assistant=(expl+"\n\n```javascript\n"+code+"\n```\n\nTests:\n```javascript\n"+tests+"\n```")
    return {"ok":True,"row":{"messages":[{"role":"user","content":user},{"role":"assistant","content":assistant}],
        "source":"synthetic (JavaScript/Node)","generator":MODEL+"@openrouter",
        "verified_by":"node --permission sandbox: tests pass (box)","domain":"code","subdomain":"javascript","task":t}}
np=nf=0
with open("js_candidates.jsonl","w") as out, ThreadPoolExecutor(max_workers=3) as ex:
    for f in as_completed([ex.submit(work,(i,t)) for i,t in enumerate(TASKS)]):
        d=f.result()
        if d is None: continue
        if d.get("ok"): out.write(json.dumps(d["row"])+"\n"); out.flush(); np+=1
        else: nf+=1
        if (np+nf)%8==0: print(f"js pass={np} fail={nf} ledger=$%.3f"%or_client.ledger_total(),flush=True)
print(f"JS DONE pass={np} fail={nf} ledger=$%.4f"%or_client.ledger_total())
