import json,urllib.request,os,time,threading
OR_KEY=os.environ["OPENROUTER_API_KEY"]
URL="https://openrouter.ai/api/v1/chat/completions"
_lock=threading.Lock()
_spend={"in":0,"out":0,"calls":0,"usd":0.0}
# mimo-v2.6-flash Featherless pricing (filled from models API at startup; fallback conservative)
PRICE={"in":0.30/1e6,"out":0.30/1e6}
def set_price(pin,pout):
    PRICE["in"]=pin; PRICE["out"]=pout
import os as _os
def chat(messages, model=None, max_tokens=900, temperature=0.3, provider_featherless=None, reasoning_off=None, timeout=180):
    if model is None: model=_os.environ.get("OR_MODEL","xiaomi/mimo-v2.6-flash")
    is_mimo=model.startswith("xiaomi/mimo")
    if provider_featherless is None: provider_featherless=is_mimo
    if reasoning_off is None: reasoning_off=is_mimo
    if ledger_total()>=GLOBAL_CAP: raise RuntimeError('GLOBAL_CAP reached $%.2f'%GLOBAL_CAP)
    body={"model":model,"messages":messages,"max_tokens":max_tokens,"temperature":temperature}
    if provider_featherless:
        body["provider"]={"order":["Featherless"],"allow_fallbacks":False}
    if reasoning_off:
        body["reasoning"]={"enabled":False}
    req=urllib.request.Request(URL,data=json.dumps(body).encode(),
        headers={"Authorization":"Bearer "+OR_KEY,"Content-Type":"application/json","HTTP-Referer":"https://halo.local","X-Title":"halo-datagen"})
    d=None; last=None
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req,timeout=timeout) as r: d=json.load(r); break
        except urllib.error.HTTPError as e:
            last=e
            if e.code in (429,500,502,503,529):
                time.sleep(min(2.0*(2**attempt),30.0)+0.3*attempt); continue
            raise
        except Exception as e:
            last=e; time.sleep(2.0*(attempt+1)); continue
    if d is None: raise RuntimeError("retries exhausted: "+str(last)[:120])
    if "error" in d: raise RuntimeError(str(d["error"])[:200])
    u=d.get("usage",{}) or {}
    pin=u.get("prompt_tokens",0); pout=u.get("completion_tokens",0)
    rc=u.get("cost")
    with _lock:
        _spend["in"]+=pin; _spend["out"]+=pout; _spend["calls"]+=1
        if rc is not None: _spend["usd"]+=float(rc)
        else: _spend["usd"]+=pin*PRICE["in"]+pout*PRICE["out"]
    _ledger_add(float(rc) if rc is not None else pin*PRICE["in"]+pout*PRICE["out"])
    return d["choices"][0]["message"]["content"] or "", u

LEDGER=_os.environ.get("SPEND_LEDGER","/workspace/halo/gen/spend_ledger.json")
GLOBAL_CAP=float(_os.environ.get("GLOBAL_CAP","7.80"))
def _ledger_add(amount):
    import fcntl
    try:
        f=open(LEDGER,"a+"); 
    except Exception: return 0.0
    with f:
        fcntl.flock(f,fcntl.LOCK_EX); f.seek(0); txt=f.read().strip()
        try: cur=float(txt) if txt else 0.0
        except: cur=0.0
        cur+=amount; f.seek(0); f.truncate(); f.write("%.6f"%cur); f.flush()
        fcntl.flock(f,fcntl.LOCK_UN)
    return cur
def ledger_total():
    try: return float(open(LEDGER).read().strip() or 0.0)
    except: return 0.0

def spend(): 
    with _lock: return dict(_spend)
