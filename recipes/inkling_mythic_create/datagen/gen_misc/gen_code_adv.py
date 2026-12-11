#!/usr/bin/env python3
import json,re,os,ast
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP_USD=float(os.environ.get("CAP_USD","1.6"))
TASKS=[
"a FastAPI endpoint POST /users validating input with a pydantic v2 model (email, age>=0) returning 422 on bad input",
"a Flask endpoint /transfer that validates a JSON body and rejects negative or non-numeric amounts",
"an async bounded-concurrency gather() that runs coroutines with a semaphore limit and per-task timeout",
"AES-256-GCM authenticated encryption using the cryptography library, with tamper-detection on decrypt",
"password hashing with scrypt via cryptography.hazmat, including verify() and wrong-password rejection",
"a Fernet-based token issuer with TTL expiry using the cryptography library",
"constant-time HMAC-SHA256 request signing and verification using hmac",
"a pydantic v2 settings model that validates and coerces config with bounds and enum fields",
"an asyncio producer/consumer pipeline using asyncio.Queue with graceful shutdown",
"an async retry wrapper with exponential backoff, jitter, and a max-attempts cap",
"an SSRF-safe URL validator that allows only http/https and blocks private/loopback/link-local ranges (no network calls)",
"a FastAPI dependency that enforces a per-client token-bucket rate limit (in-process)",
"a numpy-based stable softmax and a test comparing against a slow reference",
"a repository pattern with an in-memory backend behind an interface, with tests",
"a JWT-style signed token (HS256 via hmac) with exp claim and signature/expiry verification",
"an async circuit breaker (closed/open/half-open) wrapping a flaky coroutine",
"a Flask app factory with a /health route and a blueprint, tested with test_client",
"input sanitization that strips control chars and enforces max length, with property tests",
"a pydantic model with a custom validator rejecting SQL-meta characters in a username",
"an idempotency-key cache that dedupes POST handlers within a TTL (async)",
"a secure random API-key generator (secrets) with a checksum suffix and a verify function",
"a content-type / size guard for uploads that rejects oversize or disallowed MIME, with tests",
"an AES-GCM envelope that binds associated data (AAD) and fails if AAD is altered",
"a bounded LRU+TTL async cache with a lock, tested for eviction and expiry",
"a strategy-pattern pricing engine with two strategies and a test showing the tradeoff",
"an httpx-based client wrapper with ret/timeout config, tested against an in-process ASGI app (no network)",
"a dataclass-based immutable money type with currency-safe arithmetic and rounding, with tests",
"a token-bucket rate limiter as async context manager, tested for burst + refill",
]*4
SYS=("You are a staff engineer writing production-grade, SECURE Python. Beyond the stdlib you MAY import ONLY: "
"cryptography, fastapi, starlette, httpx, flask, werkzeug, pydantic, numpy, aiohttp. Tests MUST run fully OFFLINE "
"(no real network/sockets/files): use FastAPI/Starlette TestClient or Flask test_client (in-process), asyncio.run, "
"and httpx.ASGITransport for ASGI. Reply in EXACTLY this template, nothing else:\n<EXPLANATION>\n<=4 sentences: the "
"design, the security property, and one architecture tradeoff\n</EXPLANATION>\n<CODE>\nmodule code\n</CODE>\n<TESTS>\n"
"self-contained tests using plain asserts inside def test(): that raises on failure; call test() on the last line; "
"exercise edge cases and the security property\n</TESTS>\nNo markdown fences inside the tags.")
def grab(tag,s):
    m=re.search(r"<"+tag+r">\s*(.*?)\s*</"+tag+r">",s,re.S); return m.group(1).strip() if m else ""
def strip_fence(c):
    c=re.sub(r"^```[a-zA-Z]*\n","",c.strip()); c=re.sub(r"\n```$","",c); return c
def work(i_t):
    i,t=i_t
    if or_client.spend()["usd"]>=CAP_USD: return None
    try: resp,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"TASK: write "+t}],max_tokens=1800,temperature=0.3)
    except Exception: return {"ok":False}
    expl=grab("EXPLANATION",resp); code=strip_fence(grab("CODE",resp)); tests=strip_fence(grab("TESTS",resp))
    if not code or not tests or not expl: return {"ok":False}
    try: ast.parse(code+"\n\n"+tests)
    except Exception: return {"ok":False}
    user=("Implement in secure, production-grade Python (stdlib plus only cryptography/fastapi/flask/pydantic/numpy/"
          "httpx/aiohttp where needed): "+t+". Explain the design, the security property, and an architecture tradeoff, "
          "then give the implementation and thorough offline tests.")
    asst=(expl+"\n\n```python\n"+code+"\n```\n\nTests:\n```python\n"+tests+"\n```")
    return {"ok":True,"row":{"id":f"code-adv-{i}","messages":[{"role":"user","content":user},{"role":"assistant","content":asst}],
        "_exec":{"code":code,"tests":tests},"source":"synthetic (advanced secure engineering)",
        "generator":__import__("os").environ.get("OR_MODEL","xiaomi/mimo-v2.6-flash")+"@openrouter","verified_by":"ast-parse(box)+pending docker exec codeverify(Spark)",
        "domain":"code","task":t}}
np=nf=0
with open("code_adv_candidates.jsonl","w") as o, ThreadPoolExecutor(max_workers=4) as ex:
    for f in as_completed([ex.submit(work,(i,t)) for i,t in enumerate(TASKS)]):
        d=f.result()
        if d is None: continue
        if d.get("ok"): o.write(json.dumps(d["row"])+"\n"); o.flush(); np+=1
        else: nf+=1
        if (np+nf)%30==0: print(f"code_adv pass={np} fail={nf} spend=$%.3f"%or_client.spend()["usd"],flush=True)
        if np>=170: break
print(f"CODE_ADV DONE pass={np} fail={nf} spend=$%.4f"%or_client.spend()["usd"])
