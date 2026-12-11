#!/usr/bin/env python3
# Architecture-decision rows: "how to architect a solution" with explicit tradeoffs. Judge-gated (reasoning, not executable).
import json,re,os
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
MODEL=os.environ.get("OR_MODEL","deepseek/deepseek-chat-v3.1")
TASKS=[
"design a rate limiter for a public API: compare token bucket vs sliding window vs leaky bucket, and where to enforce it (gateway vs service vs DB)",
"choose between a monolith, modular monolith, and microservices for a 5-engineer startup, with migration triggers",
"design idempotent payment processing: idempotency keys, exactly-once vs at-least-once, and reconciliation",
"pick a datastore for an append-heavy event log: Postgres vs Kafka vs an object store, with tradeoffs",
"design a job queue: at-least-once vs at-most-once delivery, visibility timeouts, DLQs, and poison-message handling",
"cache strategy for a read-heavy service: cache-aside vs write-through vs write-behind, TTLs, and stampede protection",
"design pagination for a large, frequently-updated feed: offset vs keyset vs cursor, with consistency tradeoffs",
"choose sync vs async communication between two services, and when to introduce an event bus",
"design a multi-tenant schema: shared schema vs schema-per-tenant vs db-per-tenant, with isolation/cost tradeoffs",
"design safe schema migrations with zero downtime: expand/contract, backfills, and dual-writes",
"design an authN/authZ layer: sessions vs JWT vs opaque tokens, refresh/rotation, and revocation tradeoffs",
"design retries and timeouts across a call chain to avoid retry storms: budgets, jitter, and circuit breakers",
"choose between optimistic and pessimistic concurrency control for a booking system",
"design observability for a service: structured logs vs metrics vs traces, cardinality costs, and what to alert on",
"design a feature-flag system: evaluation location, consistency, and kill-switch safety",
"design file upload handling at scale: direct-to-object-store presigned URLs vs proxying, with validation and limits",
"design a search feature: Postgres full-text vs a dedicated search engine, and indexing/freshness tradeoffs",
"design a webhook delivery system: signing, retries with backoff, ordering, and consumer idempotency",
"choose a concurrency model for an IO-bound service: threads vs async vs processes, with failure-isolation tradeoffs",
"design backpressure for a streaming pipeline: bounded queues, load shedding, and when to drop vs buffer",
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
with open("arch_candidates.jsonl","w") as out, ThreadPoolExecutor(max_workers=5) as ex:
    for f in as_completed([ex.submit(work,(i,t)) for i,t in enumerate(TASKS)]):
        d=f.result()
        if d is None: continue
        if d.get("ok"):
            k=d["row"]["messages"][0]["content"]
            if k in seen: continue
            seen.add(k); out.write(json.dumps(d["row"])+"\n"); out.flush(); np+=1
        else: nf+=1
print(f"ARCH DONE pass={np} fail={nf} ledger=$%.4f"%or_client.ledger_total())
