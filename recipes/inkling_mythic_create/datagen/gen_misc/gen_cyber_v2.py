#!/usr/bin/env python3
# cyber_defense playbooks: Sigma rules (YAML-validated), log-parsing regex (compile + pos/neg sample match), hardening configs (structural + unintended-consequence notes). Defensive only.
import json,re,os
from concurrent.futures import ThreadPoolExecutor, as_completed
import or_client, yaml
CAP=float(os.environ.get("CAP_USD","0.7"))
MODEL=os.environ.get("OR_MODEL","deepseek/deepseek-chat-v3.1")
SIGMA=[
"detect Windows process creation of cmd.exe spawned by a browser (Edge/Chrome) as a child",
"detect PowerShell with encoded command (-enc/-EncodedCommand) in process creation logs",
"detect many failed logons (EventID 4625) from one source then a success (possible brute force)",
"detect creation of a Run-key autostart value under HKCU/HKLM in registry logs",
"detect an unusual service installation (EventID 7045) with a binary path in a temp directory",
"detect clearing of the Windows Security event log (EventID 1102)",
"detect DNS queries to newly seen high-entropy domains (possible DGA) in DNS logs",
"detect outbound SMB (445) from a workstation to many internal hosts (lateral movement)",
"detect a scheduled task creation (EventID 4698) running from a user-writable path",
"detect wmic or mshta launching a remote script in process creation logs",
"detect sudo to root followed immediately by a new cron entry on Linux auditd",
"detect SSH login from a new country/ASN for a privileged account in auth logs",
]
LOGPARSE=[
"parse Linux sshd 'Failed password' lines to capture user, source IP, and port",
"parse nginx access log (combined format) to capture client IP, method, path, status, and bytes",
"parse Apache error log lines to capture timestamp, level, client IP, and message",
"parse a firewall DROP log line to capture src IP, dst IP, dst port, and protocol",
"parse syslog auth 'Accepted publickey' lines to capture user, source IP, and key fingerprint",
"parse an AWS CloudTrail-style flat line to capture eventName, userIdentity.arn, and sourceIPAddress",
"parse a Windows 4625 text export to capture Account Name, Source Network Address, and Logon Type",
"parse HTTP request lines to detect a path traversal attempt (../ sequences) capturing the decoded path",
"parse an IDS alert line to capture signature id, classification, src, and dst",
"parse a Postfix log to capture message id, from, to, and status (sent/bounced/deferred)",
]
HARDEN=[
("sshd_config","harden OpenSSH server: disable root login and password auth, limit ciphers/MACs/KEX to strong ones, set LoginGraceTime and MaxAuthTries"),
("sysctl","Linux network hardening via sysctl: rp_filter, disable source routing and redirects, tcp syncookies, disable IPv6 if unused, kernel pointer restriction"),
("nginx","nginx security headers + TLS hardening: HSTS, CSP (sane starter), X-Content-Type-Options, Referrer-Policy, disable server tokens, modern TLS only"),
("auditd","auditd rules to watch changes to /etc/passwd, /etc/shadow, sudoers, and execution of setuid binaries"),
("fail2ban","a fail2ban jail for sshd with sane findtime/maxretry/bantime and a note on log path"),
("pam","pam password quality (pwquality) and lockout (faillock) policy with reasonable thresholds"),
("iptables","a default-deny inbound iptables/nftables ruleset allowing only established + SSH from a management subnet"),
("ufw","a UFW baseline: default deny incoming, allow outgoing, allow SSH rate-limited, allow 80/443"),
]
def grab(tag,s):
    m=re.search(r"<"+tag+r">\s*(.*?)\s*</"+tag+r">",s,re.S); return m.group(1).strip() if m else ""
def strip_fence(c):
    c=re.sub(r"^```[a-zA-Z]*\n","",c.strip()); c=re.sub(r"\n```$","",c)
    c=re.sub(r"^<[a-zA-Z/]+>\s*\n","",c.strip())
    return c.strip()
# ---- Sigma ----
SYS_SIG=("You are a detection engineer. Output a valid Sigma rule (YAML) for the described threat. It MUST parse as "
 "YAML and include: title, status, description, logsource (with product/category), detection (one or more selection "
 "blocks + a 'condition' that references them), level, and falsepositives (a list). Reply EXACTLY:\n<EXPLANATION>\n"
 "<=4 sentences: the logic, likely false positives, and one tuning caveat\n</EXPLANATION>\n<RULE>\n(the complete YAML rule, nothing else)\n</RULE>\n"
 "No markdown inside tags.")
def vsigma(y):
    try: d=yaml.safe_load(y)
    except Exception as e: return False,"yaml:"+str(e)[:50]
    if not isinstance(d,dict): return False,"notdict"
    for k in ("title","logsource","detection"):
        if k not in d: return False,"missing:"+k
    det=d["detection"]
    if not isinstance(det,dict) or "condition" not in det: return False,"nocondition"
    cond=str(det["condition"]); sels=[k for k in det if k!="condition"]
    if not sels: return False,"noselection"
    if not any(re.search(r"\b"+re.escape(s)+r"\b",cond) or "them" in cond or "all of" in cond or "1 of" in cond for s in sels):
        return False,"cond-unref"
    return True,"ok"
def do_sigma(t):
    try: resp,_=or_client.chat([{"role":"system","content":SYS_SIG},{"role":"user","content":"THREAT: "+t}],model=MODEL,max_tokens=1100,temperature=0.3)
    except Exception: return {"ok":False}
    expl=grab("EXPLANATION",resp); rule=strip_fence(grab("RULE",resp))
    if not (expl and rule): return {"ok":False}
    ok,msg=vsigma(rule)
    if not ok:
        try: r2,_=or_client.chat([{"role":"system","content":SYS_SIG},{"role":"user","content":"THREAT: "+t},
            {"role":"assistant","content":resp},{"role":"user","content":"Invalid Sigma ("+msg+"). Return a corrected <RULE> that parses and has a condition referencing its selections. Keep <EXPLANATION>."}],model=MODEL,max_tokens=1100,temperature=0.2)
        except Exception: return {"ok":False}
        r=strip_fence(grab("RULE",r2)); expl=grab("EXPLANATION",r2) or expl
        if r: ok,msg=vsigma(r); rule=r if ok else rule
    if not ok: return {"ok":False,"m":msg}
    user=("Write a Sigma detection rule for: "+t+". Explain the logic, likely false positives, and one tuning caveat.")
    asst=(expl+"\n\n```yaml\n"+rule+"\n```")
    return {"ok":True,"row":{"messages":[{"role":"user","content":user},{"role":"assistant","content":asst}],
        "source":"synthetic (Sigma detection)","generator":MODEL+"@openrouter",
        "verified_by":"yaml parse + Sigma structure/condition check (box)","domain":"cyber_defense","subdomain":"sigma","task":t}}
# ---- log parsing ----
SYS_LP=("You are a detection engineer. Produce a Python regex to parse the described log line and capture named "
 "groups. Provide POSITIVE sample lines that MUST match and NEGATIVE lines that MUST NOT match. Reply EXACTLY:\n"
 "<EXPLANATION>\n<=4 sentences: what it captures and one robustness caveat\n</EXPLANATION>\n<REGEX>\nthe raw Python "
 "regex, no quotes, no re.compile\n</REGEX>\n<POS>\none sample line per line (>=2)\n</POS>\n<NEG>\none non-matching "
 "line per line (>=1)\n</NEG>\nNo markdown inside tags.")
def vlp(rx,pos,neg):
    try: c=re.compile(rx)
    except Exception as e: return False,"compile:"+str(e)[:50]
    P=[l for l in pos.splitlines() if l.strip()]; N=[l for l in neg.splitlines() if l.strip()]
    if len(P)<2: return False,"fewpos"
    for l in P:
        if not c.search(l): return False,"pos-nomatch"
    for l in N:
        if c.search(l): return False,"neg-match"
    return True,"ok"
def do_lp(t):
    try: resp,_=or_client.chat([{"role":"system","content":SYS_LP},{"role":"user","content":"LOG: "+t}],model=os.environ.get("OR_MODEL_CODE","qwen/qwen3-coder"),max_tokens=1000,temperature=0.3)
    except Exception: return {"ok":False}
    expl=grab("EXPLANATION",resp); rx=strip_fence(grab("REGEX",resp)); pos=grab("POS",resp); neg=grab("NEG",resp)
    if not (expl and rx and pos): return {"ok":False}
    ok,msg=vlp(rx,pos,neg)
    if not ok:
        try: r2,_=or_client.chat([{"role":"system","content":SYS_LP},{"role":"user","content":"LOG: "+t},
            {"role":"assistant","content":resp},{"role":"user","content":"Verification failed ("+msg+"). Fix so every POS matches and no NEG matches. Return <REGEX>/<POS>/<NEG>, keep <EXPLANATION>."}],model=os.environ.get("OR_MODEL_CODE","qwen/qwen3-coder"),max_tokens=1000,temperature=0.2)
        except Exception: return {"ok":False}
        rx2=strip_fence(grab("REGEX",r2)); p2=grab("POS",r2); n2=grab("NEG",r2); e2=grab("EXPLANATION",r2) or expl
        if rx2 and p2:
            ok,msg=vlp(rx2,p2,n2)
            if ok: rx,pos,neg,expl=rx2,p2,n2,e2
    if not ok: return {"ok":False,"m":msg}
    user=("Write a Python regex to parse: "+t+". Name the capture groups, explain one robustness caveat, and show sample lines it matches and lines it must not.")
    asst=(expl+"\n\n```python\nimport re\npattern = re.compile(r\"\"\"%s\"\"\", re.VERBOSE if False else 0)\n```\n\nMatches:\n```\n%s\n```\nDoes not match:\n```\n%s\n```"%(rx,pos.strip(),neg.strip()))
    return {"ok":True,"row":{"messages":[{"role":"user","content":user},{"role":"assistant","content":asst}],
        "source":"synthetic (log parsing)","generator":"qwen/qwen3-coder@openrouter",
        "verified_by":"regex compile + positive/negative sample match (box)","domain":"cyber_defense","subdomain":"log_parsing","task":t}}
# ---- hardening ----
SYS_HD=("You are a systems security engineer. Produce a hardening configuration snippet for the given subsystem. It "
 "must be realistic and defensive. CRUCIALLY, include an explicit 'unintended consequences' section: what could "
 "break, who could get locked out, and how to test safely before rollout. Reply EXACTLY:\n<EXPLANATION>\n<=3 sentences "
 "on intent\n</EXPLANATION>\n<CONFIG>\nthe config snippet\n</CONFIG>\n<CONSEQUENCES>\n- at least THREE bullet points of "
 "concrete unintended consequences / rollback / test-first notes\n</CONSEQUENCES>\nNo markdown fences inside tags.")
def vhd(cfg,cons):
    if len(cfg.strip())<40: return False,"short-cfg"
    bullets=[l for l in cons.splitlines() if l.strip().startswith(("-","*")) or re.match(r"\s*\d+[.)]",l)]
    if len(bullets)<3: return False,"few-consequences"
    return True,"ok"
def do_hd(kind,t):
    try: resp,_=or_client.chat([{"role":"system","content":SYS_HD},{"role":"user","content":"SUBSYSTEM="+kind+". TASK: "+t}],model=MODEL,max_tokens=1300,temperature=0.3)
    except Exception: return {"ok":False}
    expl=grab("EXPLANATION",resp); cfg=strip_fence(grab("CONFIG",resp)); cons=grab("CONSEQUENCES",resp)
    if not (expl and cfg and cons): return {"ok":False}
    ok,msg=vhd(cfg,cons)
    if not ok:
        try: r2,_=or_client.chat([{"role":"system","content":SYS_HD},{"role":"user","content":"SUBSYSTEM="+kind+". TASK: "+t},
            {"role":"assistant","content":resp},{"role":"user","content":"Need >=3 concrete unintended-consequence bullets and a real config. Fix and return <CONFIG>/<CONSEQUENCES>, keep <EXPLANATION>."}],model=MODEL,max_tokens=1300,temperature=0.2)
        except Exception: return {"ok":False}
        c2=strip_fence(grab("CONFIG",r2)); co2=grab("CONSEQUENCES",r2); e2=grab("EXPLANATION",r2) or expl
        if c2 and co2:
            ok,msg=vhd(c2,co2)
            if ok: cfg,cons,expl=c2,co2,e2
    if not ok: return {"ok":False,"m":msg}
    user=("Give a hardening configuration for "+kind+": "+t+". Include the config and an explicit list of unintended consequences and how to roll out safely.")
    asst=(expl+"\n\n```\n"+cfg+"\n```\n\n**Unintended consequences & safe rollout:**\n"+cons)
    return {"ok":True,"row":{"messages":[{"role":"user","content":user},{"role":"assistant","content":asst}],
        "source":"synthetic (hardening config)","generator":MODEL+"@openrouter",
        "verified_by":"structural check + >=3 consequence notes (box) + judge gate","domain":"cyber_defense","subdomain":"hardening","task":kind+": "+t}}
JOBS=[("sig",t) for t in SIGMA*2]+[("lp",t) for t in LOGPARSE*2]+[("hd",k,t) for k,t in HARDEN*2]
def work(j):
    if or_client.ledger_total()>=or_client.GLOBAL_CAP: return None
    if j[0]=="sig": return do_sigma(j[1])
    if j[0]=="lp": return do_lp(j[1])
    return do_hd(j[1],j[2])
np=nf=0; seen=set()
with open("cyber_v2_candidates.jsonl","w") as out, ThreadPoolExecutor(max_workers=4) as ex:
    for f in as_completed([ex.submit(work,j) for j in JOBS]):
        d=f.result()
        if d is None: continue
        if d.get("ok"):
            key=d["row"]["messages"][1]["content"][:400]
            if key in seen: continue
            seen.add(key); out.write(json.dumps(d["row"])+"\n"); out.flush(); np+=1
        else: nf+=1
        if (np+nf)%10==0: print(f"cyber_v2 pass={np} fail={nf} ledger=$%.3f"%or_client.ledger_total(),flush=True)
print(f"CYBER_V2 DONE pass={np} fail={nf} ledger=$%.4f"%or_client.ledger_total())
