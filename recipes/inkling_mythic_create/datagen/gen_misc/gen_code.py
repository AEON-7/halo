#!/usr/bin/env python3
import json,re,os,ast
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP_USD=float(os.environ.get("CAP_USD","2.0"))
TASKS=[
"a rate limiter (token bucket) class, thread-safe","a parser for untrusted JSON with size/depth limits",
"constant-time string comparison for HMAC verification","a retry decorator with exponential backoff and jitter and a max cap",
"an LRU cache with TTL expiry","validation of a user-supplied file path preventing traversal",
"a safe subprocess wrapper that forbids shell=True and validates argv","a sliding-window request counter for abuse detection",
"a password strength estimator (entropy-based, no external calls)","a function to redact PII (emails, phones, SSNs) from text",
"a circuit breaker (closed/open/half-open)","a bounded thread-safe producer/consumer queue",
"a merkle tree builder and proof verifier","a safe templating function that escapes HTML to prevent XSS",
"a deterministic exponential-backoff scheduler","validation and normalization of IPv4/IPv6 addresses",
"a secure random token generator with configurable alphabet/length","a CSV field sanitizer resistant to formula injection",
"a connection pool with max size and checkout timeout","a JSON schema enforcer (types/required) without external libs",
"a bloom filter with configurable false-positive rate","a debounce/throttle utility",
"an idempotency-key store with expiry","a binary-heap priority queue supporting decrease-key",
"a filename sanitizer for safe storage","a cursor-based paginator over a sorted list",
"a leaky-bucket rate limiter","a simple RBAC permission checker (roles->permissions)",
"a stable hash of a nested dict","a URL validator allowing only http/https and blocking SSRF to private ranges",
"a trie with prefix search","a thread-safe memoize decorator with max size",
"a sanitizer that strips ANSI escape sequences from logs","a safe integer parser with range bounds",
"a fixed-window counter with atomic increment","a backpressure-aware bounded buffer",
]*5
SYS=("You are a staff engineer writing production-grade, SECURE, standard-library-only Python. For the TASK, reply "
"in EXACTLY this template and nothing else:\n<EXPLANATION>\n<=3 sentences on design + the security property\n"
"</EXPLANATION>\n<CODE>\n# module code only, deterministic, stdlib only, no network/file writes\n</CODE>\n<TESTS>\n"
"# self-contained tests using plain asserts inside def test(): that raises on failure; call test() on the last line\n"
"</TESTS>\nDo not use markdown fences inside the tags.")
def grab(tag,s):
    m=re.search(r"<"+tag+r">\s*(.*?)\s*</"+tag+r">",s,re.S)
    return m.group(1).strip() if m else ""
def strip_fence(c):
    c=re.sub(r"^```[a-zA-Z]*\n","",c.strip()); c=re.sub(r"\n```$","",c); return c
def work(i_t):
    i,t=i_t
    if or_client.spend()["usd"]>=CAP_USD: return None
    try: resp,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"TASK: write "+t}],max_tokens=1500,temperature=0.3)
    except Exception as e: return {"ok":False,"err":str(e)[:60]}
    expl=grab("EXPLANATION",resp); code=strip_fence(grab("CODE",resp)); tests=strip_fence(grab("TESTS",resp))
    if not code or not tests or not expl: return {"ok":False,"template":1}
    prog=code+"\n\n"+tests
    try: ast.parse(prog)
    except Exception: return {"ok":False,"syntax":1}
    user=("Implement in secure, standard-library-only Python: "+t+". Explain the design and the key security "
          "property, then give the implementation and thorough tests.")
    asst=(expl+"\n\n```python\n"+code+"\n```\n\nTests:\n```python\n"+tests+"\n```")
    return {"ok":True,"row":{"id":f"code-sec-{i}","messages":[{"role":"user","content":user},{"role":"assistant","content":asst}],
        "_exec":{"code":code,"tests":tests},"source":"synthetic (secure engineering)",
        "generator":"xiaomi/mimo-v2.6-flash@Featherless","verified_by":"ast-parse(box)+pending docker exec(Spark)",
        "domain":"code","task":t}}
np=nf=0
with open("code_candidates.jsonl","w") as o, ThreadPoolExecutor(max_workers=8) as ex:
    for f in as_completed([ex.submit(work,(i,t)) for i,t in enumerate(TASKS)]):
        d=f.result()
        if d is None: continue
        if d.get("ok"): o.write(json.dumps(d["row"])+"\n"); o.flush(); np+=1
        else: nf+=1
        if (np+nf)%30==0: print(f"code pass={np} fail={nf} spend=$%.3f"%or_client.spend()["usd"],flush=True)
        if np>=200: break
print(f"CODE DONE pass={np} fail={nf} spend=$%.4f"%or_client.spend()["usd"])
