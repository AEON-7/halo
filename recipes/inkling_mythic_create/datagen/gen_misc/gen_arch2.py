#!/usr/bin/env python3
# Architecture-decision rows: "how to architect a solution" with explicit tradeoffs. Judge-gated (reasoning, not executable).
import json,re,os
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
MODEL=os.environ.get("OR_MODEL","deepseek/deepseek-chat-v3.1")
TASKS=[
"design an outbox pattern for reliable event publishing from a transactional service",
"choose between gRPC, REST, and GraphQL for an internal service mesh, with tradeoffs",
"design a blue-green vs canary deployment strategy and when to pick each",
"design read replicas and when to allow stale reads vs route to primary",
"design a distributed lock: when you actually need one, and the correctness pitfalls (fencing tokens)",
"design a data retention and deletion pipeline that satisfies GDPR-style erase requests",
"design a multi-region active-active vs active-passive setup with failover tradeoffs",
"design request coalescing and caching for an expensive downstream dependency",
"choose event sourcing vs CRUD for an auditable domain, with migration cost",
"design a bulk import pipeline that is resumable, idempotent, and reports partial failures",
"design API versioning strategy (URI vs header vs content negotiation) and deprecation",
"design a throttling and quota system per API key with burst allowance",
"design a secrets management approach for a small team without a dedicated vault team",
"design graceful degradation when a non-critical dependency is down",
"choose between a CDN-cached static site, SSR, and SPA for an e-commerce front end",
"design a dead-simple but correct leader election for a small cluster",
]
SYS=("You are a principal engineer. Give a decision-oriented architecture answer: state the recommended approach, "
 "then compare the main alternatives with concrete tradeoffs (consistency, latency, cost, operability, failure "
 "modes), call out when you'd choose differently, and note pitfalls / unintended consequences. Be specific and "
 "practical, not generic. Use short sections and, where helpful, a small pseudo-code or config sketch. 250-500 words.")
def work(i_t):
    i,t=i_t
    if or_client.ledger_total()>=or_client.GLOBAL_CAP: return None
    try: resp,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"Question: "+t}],model=MODEL,max_tokens=1400,temperature=0.4)
    except Exception: return {"ok":False}
    resp=resp.strip()
    if len(resp)<400 or "I cannot" in resp[:40]: return {"ok":False}
    user=t[0].upper()+t[1:]+". Recommend an approach and compare the main alternatives with concrete tradeoffs and pitfalls."
    return {"ok":True,"row":{"messages":[{"role":"user","content":user},{"role":"assistant","content":resp}],
        "source":"synthetic (architecture decision)","generator":MODEL+"@openrouter",
        "verified_by":"judge gate >=4 (reasoning row)","domain":"code","subdomain":"architecture","task":t}}
np=nf=0; seen=set()
with open("arch2_candidates.jsonl","w") as out, ThreadPoolExecutor(max_workers=5) as ex:
    for f in as_completed([ex.submit(work,(i,t)) for i,t in enumerate(TASKS)]):
        d=f.result()
        if d is None: continue
        if d.get("ok"):
            k=d["row"]["messages"][0]["content"]
            if k in seen: continue
            seen.add(k); out.write(json.dumps(d["row"])+"\n"); out.flush(); np+=1
        else: nf+=1
print(f"ARCH DONE pass={np} fail={nf} ledger=$%.4f"%or_client.ledger_total())
