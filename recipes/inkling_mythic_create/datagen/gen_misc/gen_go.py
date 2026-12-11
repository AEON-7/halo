#!/usr/bin/env python3
# Idiomatic Go, compiled+run offline in a bwrap sandbox (go run, no net). deepseek-v3.1.
import json,re,os,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
MODEL=os.environ.get("OR_MODEL","deepseek/deepseek-chat-v3.1")
SBX="/workspace/halo/gen/sandbox_go.sh"
TASKS=[
"a generic LRU cache (Go generics) with Get/Put and size-based eviction",
"a worker pool using goroutines, a jobs channel, a results channel and sync.WaitGroup",
"a concurrency-safe counter map using sync.RWMutex with Inc and Snapshot",
"a bounded semaphore implemented with a buffered channel, limiting concurrent sections",
"context-based cancellation: a function that respects ctx.Done() and returns ctx.Err()",
"a generic Set[T comparable] with Add, Has, Union and Intersect",
"error wrapping with fmt.Errorf(%w) and errors.Is/errors.As detection of a sentinel error",
"a trie (prefix tree) with Insert, Search and StartsWith",
"a generic binary search over a sorted slice returning index and found",
"a deterministic exponential backoff schedule generator (returns durations, no real sleeping)",
"a min-heap of ints using container/heap with Push/Pop and a sort test",
"a rune-safe string reverse that handles multibyte UTF-8 correctly",
"a JSON round-trip: define a struct with tags, marshal then unmarshal, assert equality",
"a token-bucket rate limiter whose Allow() uses an injected monotonic clock (no real time)",
"a generic Map/Filter/Reduce over slices",
"a thread-safe once-initializer using sync.Once returning a memoized value",
"a ring buffer (circular queue) of fixed capacity with overwrite-oldest",
"a simple state machine with typed states and a transition function rejecting illegal moves",
"a fan-in that merges multiple input channels into one using goroutines and WaitGroup",
"a safe integer parser that validates range and returns a wrapped error on failure",
]
SYS=("You write idiomatic, correct Go using ONLY the standard library. Output a COMPLETE single-file program: "
     "package main, all needed imports, the implementation, and a main() that runs assertions. Provide a helper "
     "`func check(cond bool, msg string){ if !cond { fmt.Println(\"FAIL:\", msg); os.Exit(1) } }` and call it to test "
     "normal and edge cases; print \"ok\" at the end. The program MUST compile and run OFFLINE (no network, no files) "
     "and finish quickly (no real time.Sleep in tests; inject clocks). Reply EXACTLY:\n<EXPLANATION>\n<=4 sentences: "
     "the design and one idiomatic-Go or concurrency tradeoff\n</EXPLANATION>\n<CODE>\nthe complete program\n</CODE>\n"
     "No markdown fences inside the tags.")
def grab(t,s):
    m=re.search(r"<"+t+r">\s*(.*?)\s*</"+t+r">",s,re.S); return m.group(1).strip() if m else ""
def sf(c):
    c=re.sub(r"^```[a-zA-Z]*\n","",c.strip()); c=re.sub(r"\n```$","",c); return c.strip()
def verify(code):
    with tempfile.NamedTemporaryFile("w",suffix=".go",delete=False,dir="/workspace/halo/gen/_sbx") as f: f.write(code); path=f.name
    try:
        r=subprocess.run([SBX,path],capture_output=True,text=True,timeout=75); return (r.returncode==0),(r.stderr or r.stdout)[-200:]
    except Exception as e: return False,str(e)[:80]
    finally:
        try: os.unlink(path)
        except Exception: pass
def work(i_t):
    i,t=i_t
    if or_client.ledger_total()>=or_client.GLOBAL_CAP: return None
    try: resp,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"TASK: write "+t}],model=MODEL,max_tokens=2000,temperature=0.3)
    except Exception: return {"ok":False}
    expl=grab("EXPLANATION",resp); code=sf(grab("CODE",resp))
    if not (expl and code and "package main" in code): return {"ok":False}
    ok,msg=verify(code)
    if not ok:
        rep="go run failed: "+msg+"\nReturn a corrected <CODE> (complete package main) that compiles and runs offline. Keep <EXPLANATION>."
        try: r2,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"TASK: write "+t},{"role":"assistant","content":resp},{"role":"user","content":rep}],model=MODEL,max_tokens=2000,temperature=0.2)
        except Exception: return {"ok":False}
        c2=sf(grab("CODE",r2)); e2=grab("EXPLANATION",r2) or expl
        if c2 and "package main" in c2:
            ok,msg=verify(c2)
            if ok: code,expl=c2,e2
    if not ok: return {"ok":False,"m":msg}
    user=("Write idiomatic Go (standard library only) for: "+t+". Explain the design and one tradeoff, then give a complete, compilable program with assertions.")
    asst=(expl+"\n\n```go\n"+code+"\n```")
    return {"ok":True,"row":{"messages":[{"role":"user","content":user},{"role":"assistant","content":asst}],"source":"synthetic (Go)","generator":MODEL+"@openrouter","verified_by":"go run in bwrap sandbox (no net): compiles+passes (box)","domain":"code","subdomain":"go","task":t}}
np=nf=0
with open("go_candidates.jsonl","w") as out, ThreadPoolExecutor(max_workers=4) as ex:
    for f in as_completed([ex.submit(work,(i,t)) for i,t in enumerate(TASKS*2)]):
        d=f.result()
        if d is None: continue
        if d.get("ok"): out.write(json.dumps(d["row"])+"\n"); out.flush(); np+=1
        else: nf+=1
        if (np+nf)%8==0: print(f"go pass={np} fail={nf} ledger=$%.3f"%or_client.ledger_total(),flush=True)
print(f"GO DONE pass={np} fail={nf} ledger=$%.4f"%or_client.ledger_total())
