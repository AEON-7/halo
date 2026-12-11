#!/usr/bin/env python3
# Bash/shell scripting, verified with shellcheck (-S warning, must be clean) + bash -n parse. Static only (no exec of generated scripts).
import json,re,os,subprocess,tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP=float(os.environ.get("CAP_USD","0.6"))
MODEL=os.environ.get("OR_MODEL","qwen/qwen3-coder")
MM="/workspace/halo/mm/bin/micromamba"; ENV="/workspace/halo/mm/envs/tools"
TASKS=[
"a log-rotation script that gzips logs older than N days in a given dir, with a dry-run flag",
"a safe backup script using rsync --dry-run preview then real copy, with a lockfile via flock to prevent concurrent runs",
"an idempotent setup script that creates a dir tree and config only if missing, safe to re-run",
"a script parsing options with getopts (-v verbose, -o output, -n dry-run) and validating required args",
"a script that atomically writes a file via a temp file + mv, with a trap to clean up the temp on exit/error",
"a retry-with-backoff wrapper that runs a command up to N times with increasing sleeps, exiting nonzero if all fail",
"a disk-usage guard that warns if any mounted filesystem is above a threshold percentage",
"a script that tails a CSV and sums a numeric column using awk, skipping the header",
"a deterministic 'wait for port' helper that polls a host:port up to a timeout using bash /dev/tcp",
"a script that validates its input is an integer in a range and errors cleanly otherwise",
"a batch rename tool that lowercases filenames and replaces spaces with underscores, dry-run by default",
"a script that reads key=value config safely without eval, into an associative array",
"a JSON-free structured logger function (log INFO/WARN/ERROR to stderr with timestamps)",
"a script that computes and verifies sha256 checksums of files in a manifest",
"a service-health checker that curls a URL, checks the HTTP code, and exits with a clear status",
"a cleanup script that deletes files matching a glob older than N days ONLY under a required base dir, refusing an empty base",
"a script that de-duplicates lines preserving order using awk",
"a portable script to find the largest N files under a directory",
"a git pre-commit-style script that blocks commits containing the literal TODO-FIXME marker",
"a script that counts occurrences of each HTTP status code in an access log using awk",
"a script that rotates a secret file: back up old, write new with 600 perms, verify readable",
"a wrapper that runs a command with a hard timeout and captures stdout/stderr to separate files",
"a script that parses /etc/os-release safely and prints the distro id and version",
"a script that enforces 'set -euo pipefail' and demonstrates safe handling of an empty loop",
"a script that validates a YAML-free .env file: each line KEY=VALUE, KEY uppercase, no duplicate keys",
"a safe 'confirm before destructive action' prompt that defaults to no and respects a --yes flag",
"a script that archives a directory to a timestamped tar.gz and prunes archives older than N days",
"a round-robin load printer that distributes input lines across N output files",
"a script that checks a list of required commands exist, printing which are missing and exiting nonzero",
"a script that parses a duration like '1h30m' into seconds",
]
SYS=("You write robust, portable Bash that passes shellcheck with NO warnings or errors. Rules: start with "
     "'#!/usr/bin/env bash' then 'set -euo pipefail'; quote all expansions; use [[ ]]; prefer printf over echo -e; "
     "no useless cat; handle errors explicitly; never run destructive commands without a guard. Reply EXACTLY:\n"
     "<EXPLANATION>\n<=4 sentences: what it does, the key safety/robustness choice, and one tradeoff or caveat\n"
     "</EXPLANATION>\n<SCRIPT>\nthe complete script\n</SCRIPT>\nNo markdown fences inside the tags.")
def grab(tag,s):
    m=re.search(r"<"+tag+r">\s*(.*?)\s*</"+tag+r">",s,re.S); return m.group(1).strip() if m else ""
def strip_fence(c):
    c=re.sub(r"^```[a-zA-Z]*\n","",c.strip()); c=re.sub(r"\n```$","",c); return c
def verify(script):
    with tempfile.TemporaryDirectory() as d:
        p=os.path.join(d,"s.sh"); open(p,"w").write(script)
        try:
            n=subprocess.run(["bash","-n",p],capture_output=True,text=True,timeout=15)
            if n.returncode!=0: return False,"parse:"+n.stderr[-80:]
        except Exception as e: return False,"parse-exc:"+str(e)[:60]
        try:
            sc=subprocess.run([MM,"run","-p",ENV,"shellcheck","-S","warning","-e","SC1091","--",p],
                capture_output=True,text=True,timeout=40)
            if sc.returncode!=0: return False,"shellcheck:"+(sc.stdout or sc.stderr)[-120:]
        except Exception as e: return False,"sc-exc:"+str(e)[:60]
    return True,"ok"
def work(i_t):
    i,t=i_t
    if or_client.ledger_total()>=or_client.GLOBAL_CAP: return None
    try: resp,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"TASK: write "+t}],model=MODEL,max_tokens=1200,temperature=0.3)
    except Exception: return {"ok":False}
    expl=grab("EXPLANATION",resp); script=strip_fence(grab("SCRIPT",resp))
    if not script or not expl or "bash" not in script.split("\n")[0]: return {"ok":False}
    ok,msg=verify(script)
    if not ok:
        rep=("shellcheck/parse failed: "+msg+"\nReturn a corrected <SCRIPT> that passes shellcheck -S warning and bash -n. Keep <EXPLANATION>.")
        try: resp2,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"TASK: write "+t},
            {"role":"assistant","content":resp},{"role":"user","content":rep}],model=MODEL,max_tokens=1200,temperature=0.2)
        except Exception: return {"ok":False,"m":msg}
        script2=strip_fence(grab("SCRIPT",resp2)); expl=grab("EXPLANATION",resp2) or expl
        if script2: 
            ok,msg=verify(script2)
            if ok: script=script2
    if not ok: return {"ok":False,"m":msg}
    user=("Write a robust, shellcheck-clean Bash script: "+t+". Use set -euo pipefail, quote expansions, and note one tradeoff or caveat.")
    assistant=(expl+"\n\n```bash\n"+script+"\n```")
    return {"ok":True,"row":{"messages":[{"role":"user","content":user},{"role":"assistant","content":assistant}],
        "source":"synthetic (bash scripting)","generator":MODEL+"@openrouter",
        "verified_by":"shellcheck -S warning + bash -n (box, clean)","domain":"code","subdomain":"bash","task":t}}
np=nf=0
with open("bash_candidates.jsonl","w") as out, ThreadPoolExecutor(max_workers=3) as ex:
    for f in as_completed([ex.submit(work,(i,t)) for i,t in enumerate(TASKS)]):
        d=f.result()
        if d is None: continue
        if d.get("ok"): out.write(json.dumps(d["row"])+"\n"); out.flush(); np+=1
        else: nf+=1
        if (np+nf)%10==0: print(f"bash pass={np} fail={nf} ledger=$%.3f"%or_client.ledger_total(),flush=True)
print(f"BASH DONE pass={np} fail={nf} ledger=$%.4f"%or_client.ledger_total())
