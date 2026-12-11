#!/usr/bin/env python3
import json,sys,os,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
inp,outp=sys.argv[1],sys.argv[2]
IMAGE=sys.argv[3] if len(sys.argv)>3 else "python:3.12-slim"
rows=[json.loads(l) for l in open(inp)]
def run(r):
    ex=r.get("_exec")
    if not ex: return (r,False,"no_exec")
    prog=ex["code"]+"\n\n"+ex["tests"]+"\n"
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d,"prog.py"),"w").write(prog)
        try:
            p=subprocess.run(["docker","run","--rm","--network","none","--memory","512m","--cpus","1",
                "-v",f"{d}:/w:ro",IMAGE,"timeout","15","python","/w/prog.py"],
                capture_output=True,text=True,timeout=40)
            return (r,p.returncode==0,(p.stderr or p.stdout)[-120:])
        except Exception as e: return (r,False,str(e)[:80])
ok=0;bad=0
with open(outp,"w") as o, ThreadPoolExecutor(max_workers=6) as ex:
    for f in as_completed([ex.submit(run,r) for r in rows]):
        r,passed,msg=f.result()
        if passed:
            r=dict(r); r.pop("_exec",None); r["verified_by"]="docker exec --network none: tests pass"
            o.write(json.dumps(r)+"\n"); ok+=1
        else: bad+=1
print(f"CODE_EXEC pass={ok} fail={bad} rate={ok/(ok+bad):.2%}")
