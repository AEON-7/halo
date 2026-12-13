# score.py URL TAG [max_tokens] [concurrency] [samples]  -> results/TAG.jsonl + results/TAG.summary.json
import json, sys, os, time, urllib.request, concurrent.futures as cf
from abcommon import post_stream
from mathgrade import last_boxed, equal, gsm_pred, looped
URL,TAG=sys.argv[1],sys.argv[2]; MT=int(sys.argv[3]) if len(sys.argv)>3 else 6144
CONC=int(sys.argv[4]) if len(sys.argv)>4 else 64; NS=int(sys.argv[5]) if len(sys.argv)>5 else 1
items=[json.loads(l) for l in open("eval_set_v1.jsonl")]
def split(c):
    k=c.rfind("<|content_text|>")
    think=c[:k] if k>=0 else c; final=c[k+len("<|content_text|>"):] if k>=0 else ""
    for t in ("<|end_message|>","<|message_model|>","<|content_thinking|>","<|content_model_end_sampling|>"):
        think=think.replace(t,""); final=final.replace(t,"")
    return think.strip(), final.strip()
def run(job):
    it,s=job
    body={"model":"Inkling-2-Mini","messages":[{"role":"user","content":it["question"]+"\n\nPut the final answer in \\boxed{}."}],
          "max_tokens":MT,"temperature":0.6,"top_p":0.95,"seed":1000+s,"skip_special_tokens":False,"chat_template_kwargs":{"reasoning_effort":0.9}}
    for a in range(3):
        try:
            c_,f_,n_=post_stream(URL,body,int(os.environ.get('REQ_TIMEOUT','240'))); break
        except Exception as e:
            err=str(e); time.sleep(5)
    else: return {"id":it["id"],"src":it["src"],"level":it.get("level"),"s":s,"error":err,"finish":"timeout","ctoks":MT,"pred":None,"gold":it["answer"],
                  "correct":False,"loop":True,"no_final":True,"think":"","final":""}
    c=c_; fin=f_
    think,final=split(c)
    pred=gsm_pred(final) if it["src"].startswith("gsm8k") else last_boxed(final)
    lp=looped(c,fin)
    return {"id":it["id"],"src":it["src"],"level":it.get("level"),"s":s,"finish":fin,"ctoks":n_,"pred":pred,"gold":it["answer"],
            "correct":bool(equal(pred,it["answer"])),"loop":lp,"no_final":final=="" ,"think":think,"final":final}
import os; os.makedirs("results",exist_ok=True)
t0=time.time(); res=[]
if os.environ.get("RESUMMARIZE"):
    for l in open(f"results/{TAG}.jsonl"):
        r=json.loads(l)
        if "error" in r and "finish" not in r:
            it=[x for x in items if x["id"]==r["id"]][0]
            r.update({"src":it["src"],"level":it.get("level"),"finish":"timeout","ctoks":MT,"pred":None,"gold":it["answer"],"correct":False,"loop":True,"no_final":True,"think":"","final":""})
        res.append(r)
else:
    import threading; lk=threading.Lock(); pf=f"results/{TAG}.partial.jsonl"
    prev={}   # RESUME: keep completed non-error results from an interrupted run
    if os.path.exists(pf):
        for l in open(pf):
            try: r=json.loads(l)
            except Exception: continue
            if "error" not in r: prev[(r["id"],r["s"])]=r
    part=open(pf,"w")
    for r in prev.values(): part.write(json.dumps(r)+"\n")
    part.flush(); done=[len(prev)]; print("resumed",len(prev),flush=True)
    def run2(j):
        k=(j[0]["id"],j[1])
        if k in prev: return prev[k]
        r=run(j)
        with lk:
            part.write(json.dumps(r)+"\n"); part.flush(); done[0]+=1
            if done[0]%20==0: print(f"progress {done[0]} {time.time()-t0:.0f}s",flush=True)
        return r
    with cf.ThreadPoolExecutor(CONC) as ex:
        res=list(ex.map(run2,[(it,s) for s in range(NS) for it in items]))
with open(f"results/{TAG}.jsonl","w") as f:
    for r in res: f.write(json.dumps(r)+"\n")
ok=res  # timeouts (runaway generations) count as wrong + looped
def agg(rs):
    n=len(rs) or 1
    return {"n":len(rs),"acc":round(sum(r["correct"] for r in rs)/n,4),"loop_rate":round(sum(r["loop"] for r in rs)/n,4),
            "trunc_rate":round(sum(r["finish"]=="length" for r in rs)/n,4),"timeout_rate":round(sum(r["finish"]=="timeout" for r in rs)/n,4),"no_final_rate":round(sum(r["no_final"] for r in rs)/n,4),
            "mean_ctoks":round(sum(r["ctoks"] for r in rs)/n,1)}
S={"tag":TAG,"url_host":URL.split("//")[-1].split(":")[0],"max_tokens":MT,"samples":NS,"temperature":0.6,"reasoning_effort":0.9,"errors_timeouts":sum("error" in r for r in res),
   "all":agg(ok),"gsm8k":agg([r for r in ok if r["src"]=="gsm8k_test"]),"math500":agg([r for r in ok if r["src"]=="math500"]),
   "math500_by_level":{lv:agg([r for r in ok if r.get("level")==lv]) for lv in range(1,6)},"wall_s":round(time.time()-t0)}
json.dump(S,open(f"results/{TAG}.summary.json","w"),indent=1); print(json.dumps({k:S[k] for k in ("tag","errors_timeouts","all","gsm8k","math500","wall_s")}))
