#!/usr/bin/env python3
import json,re,os
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP_USD=float(os.environ.get("CAP_USD","1.8"))
TOPICS=[
"Log4Shell JNDI lookup strings in HTTP headers/body","base64-encoded powershell -enc payloads in command lines",
"SSH brute-force (repeated Failed password) in auth.log","SQL injection UNION SELECT attempts in URL query strings",
"directory traversal ../ and encoded %2e%2e in request paths","AWS access key IDs (AKIA...) committed in text",
"reverse shell bash -i >& /dev/tcp patterns","stored/reflected XSS <script> and onerror= handlers in input",
"curl|wget piped to sh in shell history","crontab persistence writing to /tmp or curling remote",
"private key PEM blocks leaked in logs or pastes","DNS exfiltration via abnormally long TXT subdomain labels",
"mimikatz sekurlsa invocation in command lines","nmap scanning signatures / user-agents in web logs",
"LD_PRELOAD / LD_LIBRARY_PATH injection in process env","JWT alg:none tokens in auth headers",
"kubernetes exec/attach to pods in audit logs","clear-text passwords in connection strings",
"excessive 4xx/5xx from a single IP in nginx access logs","obfuscated eval(atob( javascript loaders",
"sudo to root with suspicious interpreter in secure log","shellshock () { :; }; probes to /cgi-bin/",
"credit-card PANs in free text (Luhn-prefix 13-16 digit)","SMB lateral movement net use to admin shares",
"common webshell filenames (c99,r57,cmd.php) in paths","secret token env leakage (GITHUB_TOKEN=, SLACK_TOKEN=)",
"long hex-encoded shellcode sequences in payloads","Office macro AutoOpen/Shell download cradle strings",
"suspicious new systemd service units in /etc/systemd","Kerberoasting / AS-REP roasting event patterns",
]*5
SYS=("You are a senior detection/blue-team engineer. For the THREAT, design ONE Python-compatible detection regex "
"with low false positives, then write a thorough defensive playbook entry. Output ONLY JSON with keys: "
"\"regex\" (python re pattern string), \"flags\" (array of I/M/S), \"positives\" (<=4 realistic malicious samples "
"that MUST match), \"negatives\" (<=4 realistic benign samples that MUST NOT match), and \"answer\" (a markdown "
"write-up with: ## Threat, ## Detection regex (fenced, with the flags), ## How it works (break down the pattern), "
"## Test cases (the positive/negative samples and expected result), ## Tuning & false positives, ## Response. "
"Defensive monitoring only; never include working offensive payloads beyond minimal detection samples.")
FLAGMAP={"I":re.I,"M":re.M,"S":re.S,"X":re.X}
def work(i_t):
    i,t=i_t
    if or_client.spend()["usd"]>=CAP_USD: return None
    try: resp,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"THREAT: detect "+t}],max_tokens=1200,temperature=0.4)
    except Exception as e: return {"ok":False}
    m=re.search(r'\{.*\}',resp,re.S)
    if not m: return {"ok":False}
    try: j=json.loads(m.group(0))
    except: return {"ok":False}
    pat=j.get("regex",""); pos=j.get("positives") or []; neg=j.get("negatives") or []; ans=j.get("answer","")
    if not pat or len(pos)<1 or len(ans)<200: return {"ok":False}
    fl=0
    for f in (j.get("flags") or []): fl|=FLAGMAP.get(str(f).upper().strip(),0)
    try: rx=re.compile(pat,fl)
    except Exception: return {"ok":False}
    try:
        if not all(rx.search(p) for p in pos): return {"ok":False}
        if any(rx.search(n) for n in neg): return {"ok":False}
    except Exception: return {"ok":False}
    user=("As a blue-team detection engineer, write a defensive detection for: "+t+". Give a Python regex, explain "
          "how it works, provide test cases that should and should not match, and tuning and response guidance.")
    return {"ok":True,"row":{"id":f"cyber-def-{i}","messages":[{"role":"user","content":user},{"role":"assistant","content":ans}],
        "source":"synthetic (detection engineering)","generator":"xiaomi/mimo-v2.6-flash@Featherless",
        "verified_by":"regex compiles + matches all positives + no negatives","domain":"cyber_defense","threat":t,
        "regex":pat,"flags":j.get("flags") or []}}
np=nf=0
with open("cyber2_candidates.jsonl","w") as o, ThreadPoolExecutor(max_workers=8) as ex:
    for f in as_completed([ex.submit(work,(i,t)) for i,t in enumerate(TOPICS)]):
        d=f.result()
        if d is None: continue
        if d.get("ok"): o.write(json.dumps(d["row"])+"\n"); o.flush(); np+=1
        else: nf+=1
        if (np+nf)%30==0: print(f"cyber2 pass={np} fail={nf} spend=$%.3f"%or_client.spend()["usd"],flush=True)
        if np>=130: break
print(f"CYBER2 DONE pass={np} fail={nf} spend=$%.4f"%or_client.spend()["usd"])
