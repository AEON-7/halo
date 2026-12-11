#!/usr/bin/env python3
import json,re,os
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client
CAP_USD=float(os.environ.get("CAP_USD","1.5"))
TOPICS=[
"detect Log4Shell JNDI lookup strings in HTTP headers/body",
"detect base64-encoded powershell -enc payloads in command lines",
"detect SSH brute-force (repeated Failed password) lines in auth.log",
"detect SQL injection UNION SELECT attempts in URL query strings",
"detect directory traversal ../ and encoded %2e%2e sequences in request paths",
"detect AWS access key IDs (AKIA...) accidentally committed in text",
"detect reverse shell bash -i >& /dev/tcp patterns",
"detect XSS <script> and onerror= handlers in user input",
"detect suspicious curl|wget piped to sh in shell history",
"detect crontab persistence entries writing to /tmp or curling remote",
"detect private key PEM blocks in logs or pastes",
"detect DNS exfiltration via abnormally long TXT subdomain labels",
"detect Windows mimikatz sekurlsa invocation in command lines",
"detect nmap user-agent or scanning signatures in web logs",
"detect LD_PRELOAD / LD_LIBRARY_PATH injection in process env dumps",
"detect email addresses used in phishing sender spoofing display-name mismatch",
"detect JWT 'none' algorithm tokens (alg:none) in auth headers",
"detect kubernetes exec/attach to pods in audit logs",
"detect clear-text passwords in connection strings (password=...)",
"detect excessive 4xx/5xx from a single IP in nginx access log lines",
"detect obfuscated eval(atob( javascript loaders",
"detect sudo to root with suspicious binary (sh, python, perl) in secure log",
"detect CVE-style path /cgi-bin/ shellshock () { :; }; probes",
"detect credit-card PANs (basic Luhn-prefix 13-16 digit) in free text",
"detect SMB/RDP lateral movement net use \\\\host\\C$ patterns",
"detect webshell common names (c99, r57, cmd.php) in request paths",
"detect env var leakage of tokens (GITHUB_TOKEN=, SLACK_TOKEN=)",
"detect long sequences of hex-encoded shellcode (\\x41\\x41...) in payloads",
]*6
SYS=("You are a detection engineer. For the given THREAT, produce ONE Python-compatible regular expression that "
"flags it with low false positives. Output ONLY JSON: {\"explanation\":\"<2 sentences, defensive use>\","
"\"regex\":\"<python re pattern>\",\"flags\":[\"I\"|\"M\"|\"S\" ...],\"positives\":[\"<=4 strings that MUST match\"],"
"\"negatives\":[\"<=4 benign strings that MUST NOT match\"]}. Make positives realistic malicious samples and "
"negatives realistic benign traffic. This is for defensive monitoring only.")
FLAGMAP={"I":re.I,"M":re.M,"S":re.S,"X":re.X}
def work(i_t):
    i,t=i_t
    if or_client.spend()["usd"]>=CAP_USD: return None
    try: resp,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"THREAT: "+t}],max_tokens=500,temperature=0.4)
    except Exception as e: return {"ok":False,"err":str(e)[:60]}
    m=re.search(r'\{.*\}',resp,re.S)
    if not m: return {"ok":False,"nojson":1}
    try: j=json.loads(m.group(0))
    except: return {"ok":False,"badjson":1}
    pat=j.get("regex",""); pos=j.get("positives",[]) or []; neg=j.get("negatives",[]) or []
    if not pat or len(pos)<1: return {"ok":False,"empty":1}
    fl=0
    for f in (j.get("flags") or []): fl|=FLAGMAP.get(str(f).upper().strip(),0)
    try: rx=re.compile(pat,fl)
    except Exception: return {"ok":False,"recompile":1}
    try:
        if not all(rx.search(p) for p in pos): return {"ok":False,"posfail":1}
        if any(rx.search(n) for n in neg): return {"ok":False,"negfail":1}
    except Exception: return {"ok":False,"runerr":1}
    user=("Write a Python detection regex to "+t+". Give the pattern, the flags, a short defensive explanation, "
          "and realistic samples that should and should not match.")
    asst=(j.get("explanation","Defensive detection rule.")+"\n\nPattern (Python `re`): `"+pat+"`\nFlags: "+",".join(j.get("flags") or []) or "none"
          +"\n\nMatches (malicious):\n"+"\n".join("- "+p for p in pos)
          +"\n\nDoes not match (benign):\n"+"\n".join("- "+n for n in neg)
          +"\n\nUse for monitoring/alerting only; tune thresholds and all/deny lists to your environment.")
    return {"ok":True,"row":{"id":f"cyber-def-{i}","messages":[{"role":"user","content":user},{"role":"assistant","content":asst}],
        "source":"synthetic (detection engineering)","generator":"xiaomi/mimo-v2.6-flash@Featherless",
        "verified_by":"regex compiles + matches all positives + no negatives","domain":"cyber_defense","threat":t}}
np=nf=0
with open("cyber_candidates.jsonl","w") as o, ThreadPoolExecutor(max_workers=8) as ex:
    for f in as_completed([ex.submit(work,(i,t)) for i,t in enumerate(TOPICS)]):
        d=f.result()
        if d is None: continue
        if d.get("ok"): o.write(json.dumps(d["row"])+"\n"); o.flush(); np+=1
        else: nf+=1
        if (np+nf)%30==0: print(f"cyber pass={np} fail={nf} spend=$%.3f"%or_client.spend()["usd"],flush=True)
        if np>=160: break
print(f"CYBER DONE pass={np} fail={nf} spend=$%.4f"%or_client.spend()["usd"])
