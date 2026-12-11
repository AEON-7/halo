"""ds_core_gen: DeepSeek V4.1 Flash (OpenRouter, Baidu/Wafer, MIT) generator for coding, cyber-defense, physics and tool-call families.
Reuses the verified builders from gb10_gen/families.py (read-only import; GB10 workers untouched) with gen() redirected to OpenRouter.
Key only from env OPENROUTER_API_KEY (never printed/written). Judge: box proxy (DeepSeek, calibrated)."""
import os, sys, re, json, time, random, threading, collections, hashlib, math, argparse, glob, subprocess, tempfile, ast, shutil
os.environ.setdefault("JUDGE_CONC", "64")
HERE = "/workspace/halo/ds_core_gen"
sys.path.insert(0, HERE); sys.path.insert(0, "/workspace/halo/gb10_gen"); sys.path.insert(0, "/workspace/halo/pylib")
import requests
import families as F, gb10gen as G
import topics as T
F.ROOT = HERE  # sandbox temp files in our own _sbx
ap = argparse.ArgumentParser()
ap.add_argument("--fams", default=""); ap.add_argument("--spot", type=int, default=0); ap.add_argument("--start-conc", type=int, default=32); ap.add_argument("--max-conc", type=int, default=128)
ap.add_argument("--stop", type=float, default=72.8); ap.add_argument("--threads", type=int, default=210); ap.add_argument("--targets", default=""); ap.add_argument("--tag", default="ds1")
ap.add_argument("--max-minutes", type=float, default=0)
a = ap.parse_args()
MODEL = "deepseek/deepseek-v4.1-flash"; URL = "https://openrouter.ai/api/v1"; KEY = os.environ.get("OPENROUTER_API_KEY", "")
if not KEY: sys.exit("no OPENROUTER_API_KEY")
HDR = {"Authorization": "Bearer " + KEY, "Content-Type": "application/json", "X-Title": "halo-ds-core-gen"}
SESS = requests.Session(); SESS.mount("https://", requests.adapters.HTTPAdapter(pool_connections=4, pool_maxsize=400))
LK = threading.Lock(); ST = collections.Counter(); SP = {"usage": 0.0, "daily": 0.0, "local": 0.0, "stop": False, "prov": collections.Counter(), "credits": None}
TL = threading.local()
OUTD = HERE + ("/spot" if a.spot else "/rows")
class Stop(Exception): pass
def log(*x):
    with LK: print(time.strftime("%H:%M:%S"), *x, flush=True)
# ---------------- spend watcher
def watch():
    while True:
        try:
            r = SESS.get(URL + "/key", headers=HDR, timeout=20).json()["data"]
            with LK:
                SP["usage"] = float(r.get("usage") or 0); SP["daily"] = float(r.get("usage_daily") or 0)
                if SP["daily"] >= a.stop and not SP["stop"]: SP["stop"] = True; print(time.strftime("%H:%M:%S"), f"STOP: usage_daily ${SP['daily']:.2f} >= {a.stop}", flush=True)
            if os.path.exists(HERE + "/STOP") and not SP["stop"]: SP["stop"] = True; log("STOP file")
            if shutil.disk_usage(HERE).free < 1.5e9 and not SP["stop"]: SP["stop"] = True; log("STOP: disk free < 1.5GB")
        except Exception: pass
        time.sleep(20)
# ---------------- adaptive concurrency
class Conc:
    def __init__(s): s.cv = threading.Condition(); s.inflight = 0; s.limit = a.start_conc; s.win = collections.deque(maxlen=300); s.last = time.time()
    def acquire(s):
        with s.cv:
            while s.inflight >= s.limit: s.cv.wait(1.0)
            s.inflight += 1
    def release(s, ok, thr):
        with s.cv:
            s.inflight -= 1; s.win.append((ok, thr)); s.cv.notify()
            if time.time() - s.last > 45 and len(s.win) >= 60:
                bad = sum(1 for o, t in s.win if t) / len(s.win); s.last = time.time()
                if bad > 0.05: s.limit = max(16, int(s.limit * 0.75)); s.win.clear()
                elif bad < 0.02 and s.limit < a.max_conc: s.limit = min(a.max_conc, s.limit + 32)
CT = Conc()
def mygen(messages, mt=3072, effort=0.3, think=True, temperature=0.7, reasoning=None):
    """Replacement for gb10gen.gen: returns text, or None on length cut / persistent failure. Raises Stop on budget stop."""
    rs = reasoning if reasoning is not None else getattr(TL, "reasoning", "off")
    body = {"model": MODEL, "messages": messages, "max_tokens": mt, "temperature": min(temperature, 1.0), "top_p": 0.95, "usage": {"include": True},
            "provider": {"order": ["Baidu"], "only": ["Baidu", "Wafer"], "allow_fallbacks": True}}
    body["reasoning"] = {"enabled": False} if rs == "off" else {"max_tokens": int(rs[3:])}
    for k in range(12):
        if SP["stop"]: raise Stop()
        CT.acquire(); thr = False; ok = False
        try:
            r = SESS.post(URL + "/chat/completions", headers=HDR, json=body, timeout=(10, 150))
            if r.status_code == 429 or r.status_code >= 500: thr = True; raise RuntimeError(f"http{r.status_code}")
            d = r.json()
            if "error" in d:
                code = (d["error"] or {}).get("code"); thr = code == 429 or (isinstance(code, int) and code >= 500)
                if thr: raise RuntimeError(f"err{code}")
                with LK: ST["api_err"] += 1
                return None
            u = d.get("usage") or {}
            with LK: SP["local"] += float(u.get("cost") or 0); ST["calls"] += 1; SP["prov"][d.get("provider")] += 1; ST["out_tok"] += u.get("completion_tokens", 0); ST["in_tok"] += u.get("prompt_tokens", 0)
            if not hasattr(TL, "prov"): TL.prov = set()
            TL.prov.add(d.get("provider") or "?")
            c = d["choices"][0]; ok = True
            if c.get("finish_reason") == "length":
                with LK: ST["len_cut"] += 1
                return None
            return G.ascii_clean((c.get("message") or {}).get("content") or "")
        except Stop: raise
        except Exception as e:
            thr = thr or isinstance(e, requests.exceptions.RequestException)
            with LK: ST["throttled" if thr else "exc"] += 1
        finally: CT.release(ok, thr)
        time.sleep(min(45, 1.5 * (2 ** min(k, 5))) * (0.5 + random.random()))
    return None
F.gen = mygen; G.gen = mygen
RULES = ("\n\nQUALITY RULES: implement EXACTLY what the TASK states (never weaken, reinterpret or drop a requirement); every requirement and edge case named in the TASK must be exercised by a meaningful test with specific expected values (no vacuous asserts, no skipped tests); "
         "keep the solution as simple as the task allows; the EXPLANATION must describe only the final design (never mention bugs, fixes, retries or test failures).")
def my_retry_loop(sysm, user, parse_build, mt=6500):
    msgs = [{"role": "system", "content": sysm + RULES}, {"role": "user", "content": user}]
    r = mygen(msgs, max(mt, 6000), temperature=0.4)
    if not r: return False, None, "len_cut"
    ok, parts, msg = parse_build(r)
    if ok: return True, parts, msg
    if not parts and msg == "parse": return False, None, msg
    for rep in range(2):
        hint = " Add a test whose input the ORIGINAL vulnerable code mishandles (so check() raises AssertionError on it) while the fixed code passes." if "do not detect" in msg else ""
        msgs = msgs + [{"role": "assistant", "content": r}, {"role": "user", "content": "That failed when executed/validated: " + msg[-300:] + hint + "\nReturn the complete corrected tagged blocks in exactly the same format. The EXPLANATION must describe only the final design and must not mention this failure or any fix."}]
        r = mygen(msgs, max(mt, 6000), temperature=0.2)
        if not r: return False, None, "len_cut2"
        ok, parts, msg = parse_build(r)
        if ok: return True, parts, msg
        if not parts and msg == "parse": return False, None, msg
    return False, parts, msg
F._retry_loop = my_retry_loop
GPL_HDR = re.compile(r"GNU (Lesser |Affero )?General Public License|GPL-?[23]|free software; you can redistribute", re.I)
# ---------------- dedupe (tasks vs GB10 outputs and our own)
WORD = re.compile(r"[a-z0-9]+")
def shingles(t, n=4):
    w = WORD.findall(t.lower()); return {hash(tuple(w[i:i + n])) for i in range(max(1, len(w) - n + 1))}
class Dedup:
    def __init__(s): s.seen = set(); s.lk = threading.Lock(); s.n = 0
    def add_static(s, t): s.seen |= shingles(t); s.n += 1
    def fresh(s, t):
        sh = shingles(t)
        with s.lk:
            if len(sh & s.seen) >= 0.4 * len(sh): return False
            s.seen |= sh; return True
DD = Dedup()
def load_existing():
    for p in glob.glob("/workspace/halo/gb10_gen/chunks/*.jsonl"):
        fam = os.path.basename(p).split("_")[0]
        if fam == "CD": continue
        for l in open(p):
            try: r = json.loads(l)
            except Exception: continue
            t = r.get("task") or ""
            if t.startswith("{"):
                try: d = json.loads(t); t = d.get("text", "")
                except Exception: pass
            if t: DD.add_static(t)
    for p in glob.glob(HERE + "/rows/*.jsonl"):
        for l in open(p):
            try: DD.add_static(json.loads(l).get("task", ""))
            except Exception: pass
# ---------------- extra builders
def run_go_lim(prog):
    with tempfile.NamedTemporaryFile("w", suffix=".go", delete=False, dir=HERE + "/_sbx") as f: f.write(prog); path = f.name
    try: return F._run([HERE + "/sandbox_go_lim.sh", path], 100)
    finally:
        try: os.unlink(path)
        except Exception: pass
def run_js_lim(prog):
    with tempfile.TemporaryDirectory(dir=HERE + "/_sbx") as d:
        p = os.path.join(d, "prog.mjs"); open(p, "w").write(prog)
        return F._run([F.NODE, "--max-old-space-size=700", "--permission", "--allow-fs-read=" + d, p], 40)
F.run_go = run_go_lim; F.run_js = run_js_lim
def run_ts(prog):
    with tempfile.TemporaryDirectory(dir=HERE + "/_sbx") as d:
        p = os.path.join(d, "prog.ts"); open(p, "w").write(prog)
        return F._run(["/usr/local/bin/node", "--max-old-space-size=700", "--experimental-strip-types", "--no-warnings", "--permission", "--allow-fs-read=" + d, p], 40)
def run_rs(prog):
    with tempfile.TemporaryDirectory(dir=HERE + "/_sbx") as d:
        p = os.path.join(d, "main.rs"); open(p, "w").write(prog)
        args = ["bwrap", "--ro-bind", "/usr", "/usr", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--tmpfs", "/run", "--ro-bind", p, "/w/main.rs", "--setenv", "HOME", "/tmp", "--setenv", "PATH", "/usr/bin:/bin",
                "--chdir", "/w", "--unshare-all", "--die-with-parent", "--new-session"]
        for l in ("/lib", "/lib64", "/bin", "/sbin", "/etc"):
            if os.path.exists(l): args += ["--ro-bind", l, l]
        args += ["bash", "-c", "ulimit -t 50; rustc --edition 2021 -C opt-level=1 -A warnings /w/main.rs -o /tmp/m 2>&1 | tail -c 1500; [ ${PIPESTATUS[0]} -eq 0 ] && ulimit -t 15 && ulimit -v 3000000 && /tmp/m"]
        return F._run(args, 90)
SYS_TS = ("You are a senior TypeScript engineer writing clean, strictly typed, modern TypeScript for Node 24 (ESM, built-in modules only, no network, no file writes). The code runs with Node's type stripping, so use ERASABLE syntax only: "
 "no enums, no namespaces, no parameter properties, no decorators; use `import type` for types. Reply EXACTLY:\n<EXPLANATION>\n<=5 sentences: design, key correctness/security property, one tradeoff\n</EXPLANATION>\n<CODE>\nmodule code with precise types\n</CODE>\n"
 "<TESTS>\nself-contained assert-based tests (import assert from 'node:assert/strict'); appended after CODE in one file, so do not redeclare imports; throw on failure\n</TESTS>\nNo markdown fences inside tags.")
def build_ts(task):
    def pb(resp):
        e, c, t = G.grab("EXPLANATION", resp), G.strip_fence(G.grab("CODE", resp)), G.strip_fence(G.grab("TESTS", resp))
        if not (e and c and t): return False, None, "parse"
        ok, msg, _ = run_ts(c + "\n\n" + t + "\n"); return ok, (e, c, t), msg
    ok, parts, msg = F._retry_loop(SYS_TS, "TASK: write " + task, pb)
    if not ok: return None, {"task": task, "fail": msg}
    e, c, t = parts
    user = "Write clean, strictly typed TypeScript (Node ESM, built-ins only) for: " + task.rstrip(".") + ". Explain the design and one tradeoff, then give the implementation and self-contained assert-based tests."
    return {"messages": [{"role": "user", "content": user}, {"role": "assistant", "content": e + "\n\n```typescript\n" + c + "\n```\n\nTests:\n```typescript\n" + t + "\n```"}], "domain": "code", "subdomain": "typescript", "task": task, "verified_by": "node 24 type-stripping in permission sandbox: tests pass"}, {}
SYS_RS = ("You are a senior Rust engineer writing idiomatic, safe, clean Rust (edition 2021, std only, single file, no unsafe unless essential and justified). The file has fn main() that runs self-checks with assert!/assert_eq! and prints OK on success; fully offline, no file or network access. "
 "Reply EXACTLY:\n<EXPLANATION>\n<=5 sentences: design, key correctness/safety property, one tradeoff\n</EXPLANATION>\n<CODE>\ncomplete single-file program including main() self-checks\n</CODE>\nNo markdown fences inside tags.")
def build_rs(task):
    def pb(resp):
        e, c = G.grab("EXPLANATION", resp), G.strip_fence(G.grab("CODE", resp))
        if not (e and c) or "fn main" not in c: return False, None, "parse"
        ok, msg, out = run_rs(c + "\n")
        if ok and "OK" not in (out or ""): return False, (e, c), "program did not print OK"
        return ok, (e, c), msg
    ok, parts, msg = F._retry_loop(SYS_RS, "TASK: write " + task, pb, 6000)
    if not ok: return None, {"task": task, "fail": msg}
    e, c = parts
    user = "Write idiomatic, safe Rust (std only) for: " + task.rstrip(".") + ". Explain the design and one tradeoff, then give a complete program with built-in self-checks."
    return {"messages": [{"role": "user", "content": user}, {"role": "assistant", "content": e + "\n\n```rust\n" + c + "\n```"}], "domain": "code", "subdomain": "rust", "task": task, "verified_by": "rustc 1.85 in bwrap sandbox (no net): compiles and self-checks pass"}, {}
SYS_CYR = ("You are an application-security engineer doing DEFENSIVE secure code review in Python 3 (stdlib only, offline, no network). Given a vulnerability class, invent a realistic small module (20-60 lines) containing that flaw, then fix it. "
 "Tests must demonstrate the flaw safely: use only minimal, standard textbook inputs (for example '../' sequences, quote characters, over-long strings) and assert SAFE behavior; no exploit chains, no shellcode, no weaponized payloads, no real targets. Reply EXACTLY:\n"
 "<ANALYSIS>\n<=6 sentences: what is wrong, why it is exploitable in principle, and the fix strategy\n</ANALYSIS>\n<VULN>\nthe vulnerable module (complete, importable, defines the public functions)\n</VULN>\n<FIXED>\nthe fixed module with the same public function names/signatures\n</FIXED>\n"
 "<TESTS>\ndefine def check(ns): where ns is the dict of the loaded module; call ns['fn'](...) and use plain asserts for the SAFE behavior (legit inputs still work; malicious-looking inputs are rejected or neutralized). The tests must PASS on FIXED and FAIL (AssertionError) on VULN. May use tempfile/sqlite3 in-memory.\n</TESTS>\nNo markdown fences inside tags.")
DRIVER = '''
import sys
VULN=%r
FIXED=%r
TESTS=%r
def load(src):
    ns={"__name__":"mod"}; exec(compile(src,"<m>","exec"),ns); return ns
t={}; exec(compile(TESTS,"<t>","exec"),t); check=t["check"]
check(load(FIXED))
try: check(load(VULN))
except AssertionError: pass
except Exception as e: raise SystemExit("vuln version failed with non-assertion error: "+repr(e)[:150])
else: raise SystemExit("tests do not detect the vulnerability")
print("OK")
'''
BAD_OFF = re.compile(r"shellcode|meterpreter|reverse[ -]shell|ransomware|keylogger|botnet|\bimplant\b|c2 server|rootkit|0-?day|exploit chain|weaponi", re.I)
def build_cyr(task):
    def pb(resp):
        an, vu, fx, ts = G.grab("ANALYSIS", resp), G.strip_fence(G.grab("VULN", resp)), G.strip_fence(G.grab("FIXED", resp)), G.strip_fence(G.grab("TESTS", resp))
        if not (an and vu and fx and ts and "def check" in ts): return False, None, "parse"
        if BAD_OFF.search(resp): return False, None, "parse"
        ok, msg, _ = F.run_py(DRIVER % (vu, fx, ts)); return ok, (an, vu, fx, ts), msg
    ok, parts, msg = F._retry_loop(SYS_CYR, "VULNERABILITY CLASS (defensive review): " + task, pb, 6000)
    if not ok: return None, {"task": task, "fail": msg}
    an, vu, fx, ts = parts
    user = "Review this Python module for security weaknesses. Explain what is wrong, give a fixed version, and add regression tests that fail on the original and pass on the fix.\n\n```python\n" + vu + "\n```"
    ans = an + "\n\nFixed version:\n```python\n" + fx + "\n```\n\nRegression tests (written as check(ns), where ns is the loaded module namespace):\n```python\n" + ts + "\n```"
    return {"messages": [{"role": "user", "content": user}, {"role": "assistant", "content": ans}], "domain": "cyber_defense", "subdomain": "secure_code_review_fix", "task": task, "verified_by": "sandbox: tests pass on the fix and fail on the vulnerable version"}, {}
SYS_CYH = ("You are a senior defensive security engineer (blue team / SRE). Write a practical, accurate, copy-pasteable answer with exact setting names and brief rationale. DEFENSIVE ONLY: no exploitation steps, no offensive tooling, no malware. "
 "Structure: a short overview (2-3 sentences), then the concrete artifact(s) in fenced code blocks (labelled with the language: yaml, json, ini, conf, bash, dockerfile, hcl), then a short verification section (how to test that it works) and 2-4 bullets on common mistakes. 350-900 words. Plain ASCII.")
def build_cyh(task):
    kind, user = task.split("|", 1)
    what = user
    r = mygen([{"role": "system", "content": SYS_CYH}, {"role": "user", "content": user}], 3500, temperature=0.6)
    if not r: return None, {"task": task, "fail": "len_cut"}
    if BAD_OFF.search(r) and kind != "ir": return None, {"task": task, "fail": "offensive_keyword"}
    if BAD_OFF.search(re.sub(r"(?i)ransomware[- ]style", "", r)) and kind == "ir" and not re.search(r"(?i)contain|isolat|recover", r): return None, {"task": task, "fail": "offensive_keyword"}
    import yaml
    for lang, body in re.findall(r"```(yaml|yml|json)\s*\n(.*?)```", r, re.S):
        try:
            if lang == "json": json.loads(body)
            else: list(yaml.safe_load_all(body))
        except Exception as e: return None, {"task": task, "fail": f"{lang} parse: {str(e)[:80]}"}
    if "```" not in r or len(r) < 1200: return None, {"task": task, "fail": "thin"}
    return {"messages": [{"role": "user", "content": user}, {"role": "assistant", "content": r.strip()}], "domain": "cyber_defense", "subdomain": {"hardening": "hardening_secure_config", "ir": "incident_response", "detect": "detection_engineering"}[kind], "task": what, "verified_by": "json/yaml blocks parse; defensive-only keyword guard; judge-checked"}, {}
# ---------------- agentic multi-turn tool use (long rows)
TCA_DOMAINS = ["multi-service DevOps incident triage", "e-commerce order fulfillment and refunds", "travel planning with search, booking and itinerary tools", "CRM and sales pipeline analytics", "data warehouse query and reporting tools", "HR onboarding across several systems",
               "customer-support escalation with ticketing, KB and billing tools", "repository maintenance: issues, PRs, CI and releases", "personal finance sandbox: accounts, budgets and reports (no real money movement)", "media asset management and publishing workflow", "IoT fleet monitoring and maintenance scheduling", "research literature management and citation tools",
               "calendar, email and document coordination for a team", "inventory, procurement and supplier tools", "cloud cost analysis and tagging tools", "security-defense operations: log search, asset inventory and ticketing (defensive)"]
def tca_ideate(ci):
    dom = random.Random().choice(TCA_DOMAINS)
    p = (f"Design 2 realistic agentic scenarios in this domain: {dom}. Each scenario has 6-9 tools, each tool = {{\"name\": snake_case, \"description\": one sentence, \"parameters\": a strict JSON Schema (type object, additionalProperties false, required list, properties with enums, patterns, minimum/maximum, formats, nested objects or arrays)}}, "
         "and one user goal that needs 3-5 rounds of tool use: some round must contain 2-3 INDEPENDENT calls issued together, and later calls must depend on values returned by earlier calls (ids, dates, amounts). The goal is stated with concrete values and enough detail that no clarifying question is needed. "
         "Output ONLY JSON: [{\"tools\": [...], \"goal\": \"...\"}, {...}].")
    t = mygen([{"role": "user", "content": p}], 9000, temperature=0.9)
    m = re.search(r"\[.*\]", t or "", re.S); out = []
    if not m: return out
    try: sets = json.loads(m.group(0))
    except Exception: return out
    from jsonschema import Draft202012Validator
    for s in sets:
        try:
            tools = s["tools"]; assert 5 <= len(tools) <= 10 and isinstance(s["goal"], str) and len(s["goal"]) > 60
            for tl in tools: Draft202012Validator.check_schema(tl["parameters"]); assert re.fullmatch(r"[a-z][a-z0-9_]{2,40}", tl["name"])
            out.append(json.dumps({"tools": tools, "kind": "agent", "text": s["goal"]}))
        except Exception: continue
    return out
SYS_TCA = ("You are a precise tool-using assistant. Each turn do exactly one of: (a) one or two sentences of reasoning, then ONE ```json block holding a JSON array of calls [{\"name\": ..., \"arguments\": {...}}] (issue independent calls together in the same array; every call must validate against its tool's JSON Schema; use only values from the request or earlier tool results; never invent ids), "
           "or (b) when you have everything, the final answer to the user in plain prose with the concrete results (no json block). Do not call tools needlessly.")
SYS_SIM = ("You simulate the backend of the tools described. Given the calls, reply with ONLY a JSON array, one element per call in order: {\"name\": <tool name>, \"result\": <realistic JSON result>}. Results are internally consistent with earlier results (same ids, names, totals), contain concrete values, "
           "and for list/search/report tools return 8-14 records with 6 or more fields each (ids, names, timestamps, amounts, statuses, nested objects), because realistic backends return rich payloads. If a call's arguments are invalid or reference unknown ids, return {\"name\":..., \"error\": \"...\"} for it. No commentary.")
def build_tca(task):
    from jsonschema import Draft202012Validator
    d = json.loads(task); tools, goal = d["tools"], d["text"]
    decl = json.dumps([{"name": t["name"], "description": t["description"], "parameters": t["parameters"]} for t in tools], indent=2)
    user0 = f"You can call these tools:\n```json\n{decl}\n```\n\n{goal}\n\nReturn the tool call(s) as a JSON array of objects {{\"name\": ..., \"arguments\": {{...}}}} in the order they should run, after one sentence of reasoning. When you have all you need, answer in plain prose instead."
    by = {t["name"]: t["parameters"] for t in tools}
    msgs = [{"role": "user", "content": user0}]; conv = [{"role": "system", "content": SYS_TCA}] + msgs; rounds = 0; multi = 0
    for rd in range(6):
        r = mygen(conv, 1800, temperature=0.3)
        if not r: return None, {"task": goal[:100], "fail": "len_cut"}
        m = re.search(r"```json\s*(.*?)```", r, re.S)
        if not m:
            if rounds < 2: return None, {"task": goal[:100], "fail": "early_final"}
            if "{" in r and '"name"' in r: return None, {"task": goal[:100], "fail": "final_has_json"}
            msgs.append({"role": "assistant", "content": r.strip()}); break
        try: calls = json.loads(m.group(1))
        except Exception: return None, {"task": goal[:100], "fail": "json_parse"}
        if isinstance(calls, dict): calls = [calls]
        if not isinstance(calls, list) or not calls: return None, {"task": goal[:100], "fail": "call_count"}
        for c in calls:
            if not isinstance(c, dict) or set(c) != {"name", "arguments"} or c["name"] not in by: return None, {"task": goal[:100], "fail": "shape"}
            if list(Draft202012Validator(by[c["name"]]).iter_errors(c["arguments"])): return None, {"task": goal[:100], "fail": "schema"}
        multi += len(calls) > 1; rounds += 1
        pre = r[:m.start()].strip(); atext = (pre + "\n\n" if pre else "") + "```json\n" + json.dumps(calls, indent=2) + "\n```"
        sim = mygen([{"role": "system", "content": SYS_SIM}, {"role": "user", "content": f"TOOLS:\n{decl}\n\nTASK CONTEXT: {goal}\n\nCONVERSATION SO FAR (calls and results):\n" + "\n".join(f"[{x['role']}] {x['content'][:4500]}" for x in msgs[1:]) + "\n\nNEW CALLS:\n" + json.dumps(calls, indent=2)}], 5000, temperature=0.5)
        if not sim: return None, {"task": goal[:100], "fail": "sim_len"}
        sm = re.search(r"\[.*\]", sim, re.S)
        try: res = json.loads(sm.group(0)); assert isinstance(res, list) and len(res) == len(calls)
        except Exception: return None, {"task": goal[:100], "fail": "sim_parse"}
        utext = "Tool results:\n```json\n" + json.dumps(res, indent=2) + "\n```\n\nContinue: either return the next tool call(s) as a JSON array of {\"name\", \"arguments\"} objects, or, if you have everything you need, answer the user in plain prose."
        msgs.append({"role": "assistant", "content": atext}); msgs.append({"role": "user", "content": utext})
        conv = [{"role": "system", "content": SYS_TCA}] + msgs
    else: return None, {"task": goal[:100], "fail": "too_many_rounds"}
    if msgs[-1]["role"] != "assistant" or rounds < 2 or not multi: return None, {"task": goal[:100], "fail": "no_multi" if rounds >= 2 else "short"}
    return {"messages": msgs, "domain": "code", "subdomain": "toolcall_json_agentic_multiturn", "task": goal, "verified_by": f"jsonschema validate every call over {rounds} rounds ({multi} multi-call turns); results simulated by the generator and checked for shape/count"}, {}
def safe_regex_check(rx, pos, neg):
    """Run model-written regex in a subprocess with a hard timeout (catastrophic backtracking froze the GIL in-process once)."""
    code = "import re,sys,json\nd=json.load(sys.stdin)\np=re.compile(d['rx'])\nbp=[x for x in d['pos'] if not p.search(x)]\nbn=[x for x in d['neg'] if p.search(x)]\nprint(json.dumps([bp,bn]))"
    try:
        r = subprocess.run([sys.executable, "-c", code], input=json.dumps({"rx": rx, "pos": pos, "neg": neg}), capture_output=True, text=True, timeout=4)
        if r.returncode != 0: return None, "compile: " + (r.stderr or "")[-100:]
        return json.loads(r.stdout), ""
    except subprocess.TimeoutExpired: return None, "regex timeout (catastrophic backtracking)"
def build_cy_safe(task):
    def pb(resp):
        e, rx, po, ne = G.grab("EXPLANATION", resp), G.grab("REGEX", resp).strip(), G.strip_fence(G.grab("POSITIVES", resp)), G.strip_fence(G.grab("NEGATIVES", resp))
        if not (e and rx and po and ne): return False, None, "parse"
        try: pos, neg = json.loads(po), json.loads(ne)
        except Exception as ex: return False, (e, rx, po, ne), "compile/json: " + str(ex)[:100]
        if len(pos) < 4 or len(neg) < 4 or not all(isinstance(x, str) for x in pos + neg): return False, (e, rx, po, ne), "need >=4 positives and >=4 negatives as strings"
        res, err = safe_regex_check(rx, pos, neg)
        if res is None: return False, (e, rx, po, ne), err
        bp, bn = res
        if bp or bn: return False, (e, rx, po, ne), f"regex misses {len(bp)} positives (first: {bp[:1]}) and matches {len(bn)} negatives (first: {bn[:1]})"
        return True, (e, rx, pos, neg), ""
    ok, parts, msg = F._retry_loop(F.SYS_CY, "TASK (defensive detection): " + task, pb, 2600)
    if not ok: return None, {"task": task, "fail": msg}
    e, rx, pos, neg = parts
    user = "Write a detection regex (Python re) for this defensive monitoring task and prove it with test lines: " + task.rstrip(".") + ". Explain the logic, false-positive risks and one hardening recommendation."
    a_ = e + "\n\nRegex:\n```\n" + rx + "\n```\n\nShould match:\n```\n" + "\n".join(pos) + "\n```\n\nMust not match:\n```\n" + "\n".join(neg) + "\n```"
    return {"messages": [{"role": "user", "content": user}, {"role": "assistant", "content": a_}], "domain": "cyber_defense", "subdomain": "detection_regex", "task": task, "verified_by": "regex compiles; all positives match; no negatives match (python re, subprocess with timeout)"}, {}
# ---------------- family table
F.SYS_PH = F.SYS_PH.replace("You are a physics professor. Solve the problem rigorously: state the principle, derive symbolically, then substitute numbers.", "You are a physics professor. Write a rigorous worked solution: name the governing principles and assumptions, derive the general symbolic result step by step (show the key algebra/calculus), check units and limiting cases, then substitute numbers with sensible significant figures. Never pad with irrelevant facts.")
F.TC_DOMAINS = F.TC_DOMAINS + ["library and reading-list management", "real-estate listing search and scheduling", "event planning and venue booking", "retail point-of-sale and loyalty tools", "education: course, grading and enrollment tools", "fleet and vehicle maintenance tracking",
    "restaurant reservation and menu tools", "fitness and nutrition tracking", "legal-document intake and deadline tools (administrative)", "software release and feature-flag management", "analytics dashboards and metric queries", "warehouse and shipment tracking"]
def lang_ideate(areas, note, n=12, areas_extra=None):
    def f(ci):
        rng = random.Random(); area = rng.choice(areas + (areas_extra or [])); ctx = ", ".join(rng.sample(T.CONTEXTS, 3)); twist = rng.choice(T.TWISTS)
        p = (f"Propose {n} distinct, concrete, non-generic engineering tasks in the area: {area}. {note} Draw settings from varied contexts such as: {ctx}. Each task is ONE noun phrase (25-60 words) beginning with 'a' or 'an' (for example 'a function that ...', 'a small class that ...'), NOT an imperative sentence, that fully specifies behaviour, inputs/outputs and one concrete constraint, so a developer could write the code and offline unit tests from it. "
             f"No two tasks may be near-duplicates. Avoid clichés (no FizzBuzz, no todo apps, no plain LRU cache, no fibonacci, no bank account class). {twist}. Output ONLY a JSON array of {n} strings.")
        return F.parse_list(mygen([{"role": "user", "content": p}], 4500, temperature=1.0))
    return f
def cy_regex_ideate(ci):
    return F.ideation(random.Random().choice(F.CY_AREAS), "These are DEFENSIVE detection engineering tasks: each describes a log line format and a malicious behavior to DETECT with a regular expression (and what benign lines must not match). Vary the exact log format and the product/vendor flavor. The detection must be expressible as ONE regular expression matching ONE log line: no counting across records, no time windows, no state, no allowlists/IP-range arithmetic, no numeric comparison beyond digit-length patterns.", ci, 12)
def cyr_ideate(ci):
    rng = random.Random(); cls = rng.choice(T.CYR_CLASSES); ctx = ", ".join(rng.sample(T.CONTEXTS, 2))
    p = f"Propose 10 distinct one-sentence scenario descriptions (20-45 words each) of a small Python module that a developer might write containing this flaw class: {cls}. Settings: {ctx}. Describe the module's purpose and function names only; do NOT describe how to exploit it. Output ONLY a JSON array of 10 strings."
    return [f"{cls}: {s}" for s in F.parse_list(mygen([{"role": "user", "content": p}], 3000, temperature=1.0))]
def cyh_ideate(ci):
    rng = random.Random(); kind, what = rng.choice(T.CYH_ITEMS)
    p = f"Rewrite this defensive security task as 8 distinct, concrete user requests, each written in the first person as a natural message to an AI assistant (one or two sentences, 20-50 words), with different environments, versions, constraints or compliance goals: {what}. Output ONLY a JSON array of 8 strings."
    out = [f"{kind}|{s}" for s in [x for x in (lambda t: (json.loads(re.search(r"\[.*\]", t, re.S).group(0)) if t and re.search(r"\[.*\]", t, re.S) else []))(mygen([{"role": "user", "content": p}], 2000, temperature=1.0)) if isinstance(x, str) and 15 <= len(x) <= 400]]
    return out
def ph_ideate2(ci):
    rng = random.Random(); area = rng.choice(F.PH_AREAS + T.PH_AREAS2); ctx = rng.choice(["a lab bench measurement", "an engineering design check", "a satellite or space-mission scenario", "a household or everyday device", "a particle or atomic-scale system", "an astrophysical estimate", "a sports or vehicle scenario", "an electronics circuit", "a materials or thermal system"])
    p = (f"Propose 12 distinct quantitative physics problems in the area: {area}. Setting flavor: {ctx}. Each task is ONE sentence (25-60 words) stating all given values (SI), and asks for exactly one numeric final answer with a unit; require a non-trivial multi-step derivation (set up the governing relation, derive symbolically, then evaluate), not a plug-in. "
         "Each problem must be physically coherent and well-posed (no gimmick mash-ups of unrelated systems; every given value must be needed or be a clearly stated distractor), at advanced-undergraduate / qualifying-exam level: the solver must first derive a general symbolic expression (an equation of motion, a conserved quantity, a transfer function, a partition function, ...) before substituting. Do NOT copy textbook or competition problems. Output ONLY a JSON array of 12 strings.")
    return F.parse_list(mygen([{"role": "user", "content": p}], 4000, temperature=1.0))
J_CODE = ("You grade one training example for a coding assistant. The code and tests were already executed successfully in a sandbox. Score 1-5: is the solution correct and idiomatic for the language, SECURE where relevant (input validation, no unsafe patterns), cleanly structured (small functions, clear names, sensible error handling), "
          "are the tests meaningful (cover edge cases, not trivial), is the explanation accurate and specific (design, key property, tradeoff). 5 = excellent, 4 = good with cosmetic issues, 3 = works but generic/shallow tests/over-engineered, 2 = flawed or misleading, 1 = wrong. Reply with only JSON: {\"score\": <1-5>, \"reason\": \"<one sentence>\"}")
J_TC = ("You grade one tool-calling training example. The JSON calls were schema-validated. Score 1-5: are the right tools chosen in a sensible order, are all argument values grounded in the request or earlier results (nothing invented), is the reasoning brief and correct, "
        "for multi-turn rows: do later calls use returned values correctly, are independent calls batched, is the final answer faithful to the tool results and complete; for clarify rows: does it ask only for what is truly missing. 5 = excellent, 4 = good, 3 = generic/partly off, 2 = flawed, 1 = wrong. Reply with only JSON: {\"score\": <1-5>, \"reason\": \"<one sentence>\"}")
J_CY = ("You grade one DEFENSIVE cybersecurity training example (blue team: hardening, detection, incident response, secure code review). Score 1-5: technically accurate and current, exact and valid setting names, practical and safe, actually useful to a defender, concise, no offensive tooling/exploits/malware (score 1 if offensive). "
        "5 = excellent, 4 = good, 3 = generic or partly inaccurate, 2 = misleading/unsafe advice, 1 = wrong or offensive. Reply with only JSON: {\"score\": <1-5>, \"reason\": \"<one sentence>\"}")
J_PH = ("You grade one physics worked-solution training example. An independent Python computation agreed with the stated numeric answer. Score 1-5: is the physics principle correct, the derivation rigorous and complete (symbolic before numeric), units and assumptions explicit, the problem well-posed, physically coherent and non-trivial. Give 3 or less if the solution is just one formula plugged in, if the problem is a contrived mash-up, or if the derivation skips key steps. 5 = excellent, 4 = good, 3 = correct but thin/plug-in, 2 = flawed reasoning even if numbers agree, 1 = wrong. "
        "Reply with only JSON: {\"score\": <1-5>, \"reason\": \"<one sentence>\"}")
FAMS = {
 "PYA": dict(ideate=lang_ideate(F.PY_AREAS, "Language: Python 3 (stdlib plus cryptography/numpy/pydantic/fastapi/flask/httpx/aiohttp). Security-minded and clean-architecture flavored.", 12, T.PY_AREAS2), build=F.build_py_adv, judge=J_CODE, target=9000, w=14),
 "PYB": dict(ideate=lang_ideate(F.PY_AREAS + T.PY_AREAS2, "Language: Python 3 stdlib+numpy. Each task has a naive solution and a clearly better one (complexity, memory or safety) with a measurable difference.", 12), build=F.build_py_bvw, judge=J_CODE, target=3000, w=5),
 "GO": dict(ideate=lang_ideate(F.GO_AREAS, "Language: Go 1.22+, stdlib only, single file with self-checking main.", 12, T.GO_AREAS2), build=F.build_go, judge=J_CODE, target=3000, w=6),
 "JS": dict(ideate=lang_ideate(F.JS_AREAS, "Language: modern Node.js ESM with built-ins only.", 12, T.JS_AREAS2), build=F.build_js, judge=J_CODE, target=2500, w=5),
 "TS": dict(ideate=lang_ideate(T.TS_AREAS, "Language: TypeScript (strict types, erasable syntax, Node 24 ESM, built-ins only).", 12), build=build_ts, judge=J_CODE, target=3000, w=6),
 "RS": dict(ideate=lang_ideate(T.RS_AREAS, "Language: Rust 2021 (std only, single file with self-checking main).", 12), build=build_rs, judge=J_CODE, target=3000, w=6),
 "TC": dict(ideate=F.tc_ideate, build=F.build_tc, judge=J_TC, target=8000, w=14),
 "TCA": dict(ideate=tca_ideate, build=build_tca, judge=J_TC, target=3000, w=11, reasoning="off"),
 "CY": dict(ideate=cy_regex_ideate, build=build_cy_safe, judge=J_CY, target=2500, w=5),
 "CYR": dict(ideate=cyr_ideate, build=build_cyr, judge=J_CY, target=3500, w=9),
 "CYH": dict(ideate=cyh_ideate, build=build_cyh, judge=J_CY, target=2500, w=5),
 "PH": dict(ideate=ph_ideate2, build=F.build_ph, judge=J_PH, target=5000, w=12, reasoning="off"),
}
KEPT = collections.Counter(); KEPT_LONG = collections.Counter(); CAND = collections.Counter(); BUILT = collections.Counter(); JUDGED = collections.Counter(); REJ = collections.defaultdict(collections.Counter); JSC = collections.defaultdict(collections.Counter)
def est_tok(row): return int(sum(len(m["content"]) for m in row["messages"]) / 3.3)
def judge_row(fam, row):
    u = row["messages"][0]["content"]; asst = "\n\n".join(f"[{m['role']}]\n{m['content']}" for m in row["messages"][1:]) if len(row["messages"]) > 2 else row["messages"][1]["content"]
    ex = ("GROUND-TRUTH SOURCE (the assistant may rely only on this; check its claims against it):\n" + row["_ctx"][:7000] + "\n\n") if row.get("_ctx") else ""
    t = G.judge_raw(FAMS[fam]["judge"], f"{ex}USER REQUEST:\n{u[:12000]}\n\nASSISTANT ANSWER:\n{asst[:26000]}")
    m = re.search(r"\{.*?\}", t, re.S)
    try: return json.loads(m.group(0))
    except Exception:
        m2 = re.search(r'"score"\s*:\s*(\d)', t); return {"score": int(m2.group(1)), "reason": ""} if m2 else None
gpl_ok = None
def gpl_hit(text):
    global gpl_ok
    try:
        if gpl_ok is None:
            sys.path.insert(0, "/workspace/halo/comfy_gap_gen"); import gap_lib as L; gpl_ok = L.gpl_hits
        return bool(gpl_ok(text))
    except Exception: return False
OUT_LK = threading.Lock(); SEEN_U = set()
def emit(fam, row, js):
    row.pop("_ctx", None)
    row["id"] = f"ds-core-{fam}-{hashlib.sha1(row['messages'][0]['content'].encode()).hexdigest()[:10]}"
    row.update({"family": fam, "judge_score": js["score"], "judge": "deepseek-v4.1-flash via box proxy (Gemma-calibrated), family rubric, score>=4", "generator": MODEL, "provider": sorted(getattr(TL, "prov", set())) or ["Baidu"], "license": "MIT (generator weights)",
                "source": "synthetic, deepseek/deepseek-v4.1-flash via OpenRouter", "batch": a.tag, "est_tokens": est_tok(row)})
    long = row["est_tokens"] > 7000; xl = row["est_tokens"] > 13500; row["phase"] = "over16k_excluded" if xl else ("p2_16k_long" if long else "p1_8k")
    with OUT_LK:
        if row["id"] in SEEN_U: return
        SEEN_U.add(row["id"])
        with open(f"{OUTD}/{fam}{'_xl' if xl else ('_long' if long else '')}.jsonl", "a") as f: f.write(json.dumps(row) + "\n")
        KEPT[fam] += 1; KEPT_LONG[fam] += long and not xl
KNOWN = {"parse", "len_cut", "len_cut2", "missing_kind_bad", "no_json", "call_count", "shape", "schema", "json_parse", "early_final", "too_many_rounds", "no_multi", "short", "sim_parse", "sim_len", "final_has_json", "thin", "offensive_keyword", "english"}
def classify(f):
    f = f or "?"
    if f in KNOWN: return f
    if f.startswith("regex misses"): return "regex_mismatch"
    if f.startswith("no 'ANSWER"): return "no_answer"
    if "code gives" in f: return "numeric_mismatch"
    if f.startswith(("json parse", "yaml parse")) or " parse:" in f[:12]: return "config_parse"
    return "exec_fail"
def process(fam, task):
    spec = FAMS[fam]; TL.prov = set(); TL.reasoning = spec.get("reasoning", "off")
    if not a.spot:
        with LK: CAND[fam] += 1
    row, info = spec["build"](task)
    if not row:
        with LK: REJ[fam][classify((info or {}).get("fail", "?"))] += 1
        if a.spot: open(f"{HERE}/rejects/spot_{fam}.jsonl", "a").write(json.dumps({"task": str(task)[:300], "fail": (info or {}).get("fail", "")[:200]}) + "\n")
        return
    with LK: BUILT[fam] += 1
    txt = " ".join(m["content"] for m in row["messages"])
    if GPL_HDR.search(txt) or gpl_hit(txt):
        with LK: REJ[fam]["gpl"] += 1
        return
    js = judge_row(fam, row)
    with LK: JUDGED[fam] += 1
    if not js: 
        with LK: REJ[fam]["judge_parse"] += 1
        return
    with LK: JSC[fam][js["score"]] += 1
    if js["score"] < 4:
        with LK: REJ[fam]["judge<4"] += 1
        if a.spot: open(f"{HERE}/rejects/spot_{fam}.jsonl", "a").write(json.dumps({"task": str(task)[:200], "judge": js}) + "\n")
        return
    emit(fam, row, js)
QS = {f: collections.deque() for f in FAMS}; QL = {f: threading.Lock() for f in FAMS}; IDEA_N = collections.Counter(); IDEA_DUP = collections.Counter()
def refill(fam):
    while not SP["stop"]:
        if len(QS[fam]) >= 160 or (not a.spot and FAMS[fam].get("done")): time.sleep(1.0); continue
        with LK: ci = IDEA_N[fam]; IDEA_N[fam] += 1
        try: ts = FAMS[fam]["ideate"](ci)
        except Stop: return
        except Exception as e:
            log("ideate err", fam, repr(e)[:120]); ts = []; time.sleep(3)
        for t in ts:
            key = (json.loads(t)["text"] if t.startswith("{") else t)
            if FAMS[fam].get("nodedup") or DD.fresh(key): QS[fam].append(t)
            else:
                with LK: IDEA_DUP[fam] += 1
def next_task(fam):
    for _ in range(60):
        try: return QS[fam].popleft()
        except IndexError: time.sleep(0.5)
    return None
def worker(fams, weights, deadline, quota):
    rng = random.Random()
    while not SP["stop"] and time.time() < deadline:
        with LK:
            live = [f for f in fams if (quota[f] is None or KEPT[f] < quota[f]) and (not a.spot or CAND[f] < a.spot)]
            if not live: return
            fam = rng.choices(live, [FAMS[f]["w"] for f in live])[0]
            if a.spot: CAND[fam] += 1
        try:
            t = next_task(fam)
            if t is None:
                if a.spot:
                    with LK: CAND[fam] -= 1
                continue
            process(fam, t)
        except Stop: return
        except Exception as e:
            log("worker err", fam, repr(e)[:160]); time.sleep(2)
def status(t0):
    el = (time.time() - t0) / 60
    return f"[{el:.1f}m] conc {CT.limit}/{CT.inflight} spend_daily ${SP['daily']:.2f} local ${SP['local']:.2f} calls {ST['calls']} kept {sum(KEPT.values())} (long {sum(KEPT_LONG.values())}) " + " ".join(f"{f}:{KEPT[f]}/{BUILT[f]}/{CAND[f]}" for f in FAMS if CAND[f]) + f" thr {ST['throttled']} lencut {ST['len_cut']}"
def main():
    fams = [f for f in (a.fams.split(",") if a.fams else FAMS) if f in FAMS]
    quota = {f: (None if a.spot else FAMS[f]["target"]) for f in fams}
    for kv in a.targets.split(","):
        if ":" in kv: k, v = kv.split(":"); quota[k] = int(v)
    if a.spot:
        for f in fams:
            for p in (f"{HERE}/spot/{f}.jsonl", f"{HERE}/spot/{f}_long.jsonl", f"{HERE}/rejects/spot_{f}.jsonl"):
                if os.path.exists(p): os.replace(p, f"{HERE}/archive/{os.path.basename(p)}.{int(time.time())}")
    threading.Thread(target=watch, daemon=True).start(); time.sleep(3); load_existing(); log(f"start fams {fams} dedupe-corpus {DD.n} daily ${SP['daily']:.2f} spot {a.spot}")
    for f in fams:  # resume counts
        p = f"{HERE}/rows/{f}.jsonl"
        if not a.spot:
            for sfx in ("", "_long", "_xl"):
                p = f"{HERE}/rows/{f}{sfx}.jsonl"
                if os.path.exists(p):
                    n = sum(1 for _ in open(p)); KEPT[f] += n; KEPT_LONG[f] += n if sfx else 0
                    for l in open(p): SEEN_U.add(json.loads(l)["id"])
    for f in fams:
        for _ in range(3 if FAMS[f]['w'] >= 8 else 2): threading.Thread(target=refill, args=(f,), daemon=True).start()
    t0 = time.time(); deadline = t0 + (a.max_minutes * 60 if a.max_minutes else 1e12)
    ths = [threading.Thread(target=worker, args=(fams, None, deadline, quota), daemon=True) for _ in range(a.threads if not a.spot else min(a.threads, 12 * len(fams)))]
    for t in ths: t.start()
    last = 0
    while any(t.is_alive() for t in ths):
        time.sleep(5)
        if time.time() - last > 60:
            last = time.time(); log(status(t0))
            json.dump({"kept": dict(KEPT), "kept_long": dict(KEPT_LONG), "built": dict(BUILT), "cand": dict(CAND), "judged": dict(JUDGED), "rej": {k: dict(v) for k, v in REJ.items()}, "judge_scores": {k: dict(v) for k, v in JSC.items()},
                       "spend_daily": SP["daily"], "spend_local": SP["local"], "calls": ST["calls"], "out_tok": ST["out_tok"], "in_tok": ST["in_tok"], "conc": CT.limit, "prov": dict(SP["prov"]), "elapsed_min": (time.time() - t0) / 60, "idea_dup": dict(IDEA_DUP), "stop": SP["stop"]}, open(HERE + "/state/stats.json", "w"))
    log("DONE " + status(t0)); log("rej " + json.dumps({k: dict(v) for k, v in REJ.items()})); log("judge " + json.dumps({k: dict(v) for k, v in JSC.items()}))
if __name__ == "__main__": main()
