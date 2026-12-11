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
SYS=("You are a senior blue-team detection engineer. For the THREAT, design ONE Python-compatible detection regex "
"with low false positives, then write a defensive playbook entry. Reply in EXACTLY this template, nothing else:\n"
"<REGEX>\nthe python re pattern on ONE line\n</REGEX>\n<FLAGS>\ncomma list of I/M/S or none\n</FLAGS>\n"
"<POS>\nup to 4 realistic malicious samples that MUST match, each on its own line\n</POS>\n"
"<NEG>\nup to 4 realistic benign samples that MUST NOT match, each on its own line\n</NEG>\n<ANSWER>\n"
"a markdown write-up: ## Threat, ## Detection regex (fenced + flags), ## How it works (break down the pattern), "
"## Test cases (positives/negatives + expected), ## Tuning & false positives, ## Response\n</ANSWER>\n"
"Defensive monitoring only.")
FLAGMAP={"I":re.I,"M":re.M,"S":re.S,"X":re.X}
def grab(tag,s):
    m=re.search(r"<"+tag+r">\s*(.*?)\s*</"+tag+r">",s,re.S); return m.group(1).strip() if m else ""
def parse(resp):
    pat=grab("REGEX",resp).strip().strip("`")
    ma=re.search(r"<ANSWER>\s*(.*)",resp,re.S); ans=(ma.group(1) if ma else "").split("</ANSWER>")[0].strip()
    pos=[x for x in grab("POS",resp).splitlines() if x.strip()][:4]
    neg=[x for x in grab("NEG",resp).splitlines() if x.strip()][:4]
    flags=[x.strip() for x in grab("FLAGS",resp).replace(",","\n").splitlines() if x.strip().upper() in FLAGMAP]
    return pat,ans,pos,neg,flags
def test_gate(pat,pos,neg,flags):
    fl=0
    for f in flags: fl|=FLAGMAP[f.upper()]
    try: rx=re.compile(pat,fl)
    except Exception: return None,["COMPILE"],[]
    try:
        posfail=[p for p in pos if not rx.search(p)]
        negmatch=[n for n in neg if rx.search(n)]
    except Exception: return None,["RUN"],[]
    return rx,posfail,negmatch
def work(i_t):
    i,t=i_t
    if or_client.spend()["usd"]>=CAP_USD: return None
    try: resp,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"THREAT: detect "+t}],max_tokens=1600,temperature=0.4)
    except Exception: return {"ok":False}
    pat,ans,pos,neg,flags=parse(resp)
    if not pat or not pos or len(ans)<200: return {"ok":False}
    rx,posfail,negmatch=test_gate(pat,pos,neg,flags)
    if posfail or negmatch:
        # one repair round
        msg=("Your detection regex is inconsistent with your own samples.\nREGEX: "+pat+"\nFLAGS: "+",".join(flags)
             +"\nPositives that FAILED to match: "+repr(posfail)+"\nNegatives that WRONGLY matched: "+repr(negmatch)
             +"\nReturn ONLY corrected <REGEX> (one line), <FLAGS>, <POS> (<=4), <NEG> (<=4) so EVERY positive matches "
             "and NO negative matches. Keep samples realistic.")
        try: resp2,_=or_client.chat([{"role":"system","content":SYS},{"role":"user","content":"THREAT: detect "+t},
             {"role":"assistant","content":resp},{"role":"user","content":msg}],max_tokens=500,temperature=0.2)
        except Exception: return {"ok":False}
        p2,_a,pos2,neg2,fl2=parse(resp2)
        if p2 and pos2:
            rx2,pf2,nm2=test_gate(p2,pos2,neg2,fl2)
            if rx2 is not None and not pf2 and not nm2:
                pat,pos,neg,flags,rx=p2,pos2,neg2,fl2,rx2; posfail=negmatch=[]
    if posfail or negmatch or rx is None: return {"ok":False}
    user=("As a blue-team detection engineer, write a defensive detection for: "+t+". Give a Python regex, explain "
          "how it works, provide test cases that should and should not match, and tuning and response guidance.")
    return {"ok":True,"row":{"id":f"cyber-def-{i}","messages":[{"role":"user","content":user},{"role":"assistant","content":ans}],
        "source":"synthetic (detection engineering)","generator":__import__("os").environ.get("OR_MODEL","xiaomi/mimo-v2.6-flash")+"@openrouter",
        "verified_by":"regex compiles + matches all positives + no negatives","domain":"cyber_defense","threat":t,
        "regex":pat,"flags":flags}}
np=nf=0
with open("cyber3_candidates.jsonl","w") as o, ThreadPoolExecutor(max_workers=8) as ex:
    for f in as_completed([ex.submit(work,(i,t)) for i,t in enumerate(TOPICS)]):
        d=f.result()
        if d is None: continue
        if d.get("ok"): o.write(json.dumps(d["row"])+"\n"); o.flush(); np+=1
        else: nf+=1
        if (np+nf)%30==0: print(f"cyber3 pass={np} fail={nf} spend=$%.3f"%or_client.spend()["usd"],flush=True)
        if np>=120: break
print(f"CYBER3 DONE pass={np} fail={nf} spend=$%.4f"%or_client.spend()["usd"])
