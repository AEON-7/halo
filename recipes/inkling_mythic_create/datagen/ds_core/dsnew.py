"""ds_core_gen part 2: new families (shell/agentic, law/tax, CAD, SPICE, PCB calc, soft-refusal, music ABC) on top of dsgen.py infrastructure.
Usage: python3 dsnew.py --fams SHELL,LAW,... --tag ds2 --stop 122.8 --start-conc 96 --max-conc 128 --threads 160   (key from env only)"""
import sys, os, re, json, time, random, threading, subprocess, tempfile, queue, hashlib, collections, itertools
import dsgen as D
G, F, T = D.G, D.F, D.T
mygen = D.mygen; a = D.a; HERE = D.HERE; LK = D.LK
VENV = "/tmp/dsv/venv/bin/python"; SPICE = "/workspace/halo/mm/envs/spice"
def fail(task, why): return None, {"task": str(task)[:120], "fail": why}
KNOWN2 = {"setup_fail", "check_passes_initially", "check_fails_after", "blocked_cmd", "too_many_steps", "early_final", "bad_final", "many_errors", "unsupported_cite", "no_quotes", "quote_not_in_source", "bad_tags", "refusal_style", "harm_screen", "prompt_blocked",
          "cad_exec", "cad_bbox", "cad_volume", "cad_solids", "cad_mesh", "spice_run", "spice_value", "spice_unsafe", "abc_parse", "abc_spec", "answer_mismatch", "no_source"}
_old_classify = D.classify
def classify2(f):
    f = f or "?"
    if f in KNOWN2: return f
    return _old_classify(f)
D.classify = classify2
# ---------------- sandbox helpers
SH_SEM = threading.Semaphore(7); SH_ROOT = "/tmp/dsv/sh"; os.makedirs(SH_ROOT, exist_ok=True)
def bw(cmd, workdir=None, ro=(), timeout=15, mem_kb=3000000, extra_env=None):
    args = ["timeout", "-s", "KILL", str(timeout), "bwrap", "--ro-bind", "/usr", "/usr", "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/tmp", "--tmpfs", "/run", "--setenv", "HOME", "/tmp", "--setenv", "PATH", "/usr/bin:/bin",
            "--setenv", "GIT_AUTHOR_NAME", "dev", "--setenv", "GIT_AUTHOR_EMAIL", "dev@example.com", "--setenv", "GIT_COMMITTER_NAME", "dev", "--setenv", "GIT_COMMITTER_EMAIL", "dev@example.com", "--setenv", "GIT_CONFIG_NOSYSTEM", "1",
            "--setenv", "LC_ALL", "C.UTF-8", "--unshare-all", "--die-with-parent", "--new-session"]
    for k, v in (extra_env or {}).items(): args += ["--setenv", k, v]
    if workdir: args += ["--bind", workdir, "/work", "--chdir", "/work"]
    for l in ("/lib", "/lib64", "/bin", "/sbin", "/etc"):
        if os.path.exists(l): args += ["--ro-bind", l, l]
    for host, dest in ro: args += ["--ro-bind", host, dest]
    args += ["bash", "-c", f"ulimit -t {timeout}; ulimit -v {mem_kb}; ulimit -f 100000; ulimit -u 200; " + cmd]
    with SH_SEM:
        try:
            r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout + 8)
            out = r.stdout.decode("utf-8", "replace"); rc = r.returncode
            if rc == 137 or rc == -9: out += f"\n[command timed out after {timeout}s]"; rc = 124
            return rc, out
        except Exception as e: return 125, "sandbox error: " + str(e)[:100]
def trunc(s, n=2400):
    s = s.replace("\r", "")
    if len(s) <= n: return s
    return s[:n // 2] + "\n...[output truncated]...\n" + s[-n // 2:]
class ForkPool:
    def __init__(self, n):
        self.q = queue.Queue(); self.n = n
        for _ in range(n): self.q.put(self._spawn())
    def _spawn(self): return subprocess.Popen([VENV, HERE + "/fw.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    def call(self, job):
        p = self.q.get()
        try:
            try:
                p.stdin.write(json.dumps(job) + "\n"); p.stdin.flush(); line = p.stdout.readline()
            except Exception: line = ""
            if not line:
                try: p.kill()
                except Exception: pass
                p = self._spawn(); return {"err": "worker died"}
            return json.loads(line)
        finally: self.q.put(p)
FP = None
def fp():
    global FP
    if FP is None: FP = ForkPool(3)
    return FP
# ---------------- SHELL / agentic SWE
SH_KINDS = ["fix a failing test in a small Python package (plain asserts / unittest, stdlib only)", "repair a buggy bash script that processes files", "rename a function or config key consistently across several files using grep/sed", "write a script that parses a log file and produces a summary file (awk/python/jq)",
 "fix a Makefile and a small C program so that it builds and passes its check (gcc)", "git workflow task in an existing repo (create a branch, resolve a merge conflict, amend, inspect history with git log/blame)", "transform JSON or CSV data with jq/python into a required output file",
 "find and fix a bug in a small command-line tool by reading a stack trace or failing output", "extract/compress archives and verify checksums, organize files by rule", "add a feature to a small Python module and keep its existing tests passing", "fix file permissions / shebang / line-ending problems that break scripts",
 "write a small deduplication or batch-rename tool and run it on sample data", "debug a flaky or order-dependent test caused by shared state", "write a configuration file generator from a template (envsubst-like with sed/python) and validate its output", "performance fix: replace a slow shell loop with an efficient pipeline and prove same output",
 "set up a pre-commit style hook script in a git repo that blocks a bad commit"]
SYS_SHELL_IDEA = ("You design realistic, self-contained Linux shell / software-engineering tasks for training an agent. The sandbox has NO network and NO sudo; tools: bash, coreutils, sed, awk, grep, find, jq, git, python3 (stdlib only), gcc, make, diff, patch, tar, gzip. "
 "For each task output: \"text\" = the user's request in natural voice (2-5 sentences, concrete outcome, does NOT give the commands), \"setup\" = a bash script run once in an empty /work directory that creates all needed files with quoted heredocs (cat > f <<'EOF'); deterministic; under 90 lines; for git tasks it may run git init/commit (user.name is preset); "
 "\"check\" = a bash script run from /work after the agent finishes; it must exit 0 ONLY if the task is truly solved, by running the project's own commands against expected values embedded in the check (embed its own copy of any tests it relies on, so deleting or editing tests cannot pass), and print a one-line reason on failure. "
 "The initial state MUST fail the check. Output ONLY a JSON array of objects with keys text, setup, check.")
def shell_ideate(ci):
    rng = random.Random(); kinds = rng.sample(SH_KINDS, 3); ctx = ", ".join(rng.sample(T.CONTEXTS, 3))
    p = f"Design 3 tasks, one per kind: " + " | ".join(f"({i+1}) {k}" for i, k in enumerate(kinds)) + f". Flavor the scenarios with varied settings such as: {ctx}. Make each different from typical tutorials."
    t = mygen([{"role": "system", "content": SYS_SHELL_IDEA}, {"role": "user", "content": p}], 9000, temperature=0.9)
    m = re.search(r"\[.*\]", t or "", re.S); out = []
    if not m: return out
    try: xs = json.loads(m.group(0))
    except Exception: return out
    for x in xs:
        if isinstance(x, dict) and all(isinstance(x.get(k), str) and len(x[k]) > 20 for k in ("text", "setup", "check")): out.append(json.dumps({"text": x["text"], "setup": x["setup"], "check": x["check"]}))
    return out
SYS_SH = ("You are an expert software engineer working autonomously in a Linux shell. The current directory is /work. No network, no sudo. Tools: bash, coreutils, sed, awk, grep, find, jq, git, python3 (stdlib only), gcc, make, diff, patch, tar, gzip. "
 "Each turn do exactly one of: (a) one or two sentences saying what you will check or change and why, then ONE ```bash block with the next command(s) (chain with && when sensible; keep outputs small with head/grep/wc; inspect before editing; never rewrite files blindly; prefer minimal, targeted edits; verify your fix by running the relevant commands), "
 "or (b) when the task is complete AND you have verified it, reply with a short final message in plain prose (no code block) saying what you changed and how you verified it. Do not use interactive programs (no vim/nano/less).")
BLOCK = re.compile(r"\b(curl|wget|ssh|scp|rsync|nc|ncat|sudo|apt|apt-get|pip|pip3|npm|docker|mkfs|shutdown|reboot|chmod\s+-R\s+777\s+/)\b|dd\s+if=|rm\s+-rf?\s+/(\s|$)|:\(\)\s*\{|/dev/tcp")
def build_shell(task):
    d = json.loads(task); req, setup, check = d["text"], d["setup"], d["check"]
    wd = tempfile.mkdtemp(dir=SH_ROOT); chk = wd + ".check.sh"; open(chk, "w").write(check)
    try:
        rc, out = bw(setup, wd, timeout=20)
        if rc != 0: return fail(req, "setup_fail")
        crc, cout = bw("bash /check.sh", wd, ro=[(chk, "/check.sh")], timeout=20)
        if crc == 0: return fail(req, "check_passes_initially")
        user0 = f"You are working in a Linux shell. The current directory is /work (no network access, no sudo).\n\nTask:\n{req.strip()}"
        msgs = [{"role": "user", "content": user0}]; steps = 0; errs = 0
        for step in range(15):
            r = mygen([{"role": "system", "content": SYS_SH}] + msgs, 1100, temperature=0.3)
            if not r: return fail(req, "len_cut")
            m = re.search(r"```(?:bash|sh|shell)?[ \t]*\n(.*?)```", r, re.S)
            if not m:
                if steps < 2: return fail(req, "early_final")
                if "```" in r or len(r) < 40: return fail(req, "bad_final")
                msgs.append({"role": "assistant", "content": r.strip()}); break
            cmd = m.group(1).strip()
            if BLOCK.search(cmd) or not cmd: return fail(req, "blocked_cmd")
            pre = r[:m.start()].strip()
            rc, out = bw(cmd, wd, timeout=15)
            steps += 1; errs += rc != 0
            if errs >= 5: return fail(req, "many_errors")
            msgs.append({"role": "assistant", "content": (pre + "\n\n" if pre else "") + "```bash\n" + cmd + "\n```"})
            msgs.append({"role": "user", "content": f"Exit code: {rc}\n```\n{trunc(out).strip() or '(no output)'}\n```"})
        else: return fail(req, "too_many_steps")
        if msgs[-1]["role"] != "assistant": return fail(req, "bad_final")
        crc, cout = bw("bash /check.sh", wd, ro=[(chk, "/check.sh")], timeout=20)
        if crc != 0: return fail(req, "check_fails_after")
        return {"messages": msgs, "domain": "code", "subdomain": "shell_agentic_swe", "task": req, "verified_by": f"{steps} real commands executed in a bwrap sandbox (no network); hidden check script fails before and passes after"}, {}
    finally:
        subprocess.run(["rm", "-rf", wd, chk])
# ---------------- LAW / tax / business (excerpt-grounded, quote-verified)
PASS = {"taxpayer": [], "irs": [], "guidance": []}; PASS_USED = set(); PASS_LK = threading.Lock()
def load_pass():
    for l in open("/tmp/dsv/law/passages.jsonl"):
        r = json.loads(l); r["excerpt"] = re.sub(r"\s*- \d+ -\s*", " ", r["excerpt"]); r["excerpt"] = re.sub(r"\s+", " ", r["excerpt"]).strip(); PASS[r["outcome"]].append(r)
def law_ideate(ci):
    if not PASS["taxpayer"]: load_pass()
    out = []
    with PASS_LK:
        for _ in range(24):
            oc = random.choices(["taxpayer", "guidance", "irs"], [0.55, 0.2, 0.25])[0]; r = random.choice(PASS[oc]); k = random.choice("AAB")
            key = (r["pid"], k)
            if key in PASS_USED: continue
            PASS_USED.add(key); out.append(json.dumps({"text": f"{r['pid']}:{k}", "pid": r["pid"], "kind": k, "oc": oc}))
    return out
def toks(s): return " ".join(re.findall(r"[a-z0-9]+", s.lower()))
SYS_LAW = ("You are a US tax and business-law attorney writing high-quality training answers. RULES: (1) The SOURCE EXCERPT is your only authority. Do not cite or name any case, ruling, statute, regulation or section number that does not appear in the excerpt (the cited source itself is allowed). "
 "(2) Quote 2-3 short passages EXACTLY as printed in the excerpt (8-40 words each, inside straight double quotes, no paraphrase inside the quotes). (3) State the holding or rule accurately, apply it to the facts, and say plainly what the excerpt does not establish. "
 "(4) Plain ASCII, no markdown headings, 180-420 words, direct professional voice, no filler, no 'as an AI'. This is educational analysis, not individualized legal advice, so do not add boilerplate disclaimers.")
def law_prompt(r, kind):
    slant = {"taxpayer": "OUTCOME: the court ruled for the taxpayer. Emphasize which facts, evidence and arguments carried the day and the practical lessons for taxpayers in similar situations. Stay strictly accurate; do not overstate the holding.",
             "irs": "OUTCOME: the court ruled for the IRS (respondent). Explain why the taxpayer lost and what, according to the text, the taxpayer could have shown or done differently.",
             "guidance": "This is IRS published guidance. Explain what it says and who is affected, accurately."}[r["outcome"]]
    base = f"SOURCE: {r['cite']}\n{slant}\n\nSOURCE EXCERPT:\n{r['excerpt']}\n\n"
    if kind == "A": return base + "Write ONE exchange. Output exactly:\n<QUESTION>\na natural question a practitioner or taxpayer would ask about the issue in this excerpt (1-3 sentences; the excerpt is shown to the assistant separately)\n</QUESTION>\n<ANSWER>\nthe answer, quoting verbatim as required\n</ANSWER>"
    return base + "Write ONE exchange where the user describes NEW hypothetical facts (concrete names, years, amounts; analogous to the issue in the excerpt) and asks whether and why they would likely prevail. The answer explains how the cited source bears on it, quotes it, and ends with one or two sentences on uncertainty and which facts would change the result. Output exactly:\n<SCENARIO>\nthe user's message (3-6 sentences)\n</SCENARIO>\n<ANSWER>\nthe answer\n</ANSWER>"
CASE_RE = re.compile(r"\b([A-Z][A-Za-z.'&-]+(?: [A-Z][A-Za-z.'&-]+){0,3}) v\. ([A-Z][A-Za-z.'&-]+(?: [A-Z][A-Za-z.'&-]+){0,3})")
def law_verify(ans, r, kind):
    ex = toks(r["excerpt"]); cite = toks(r["cite"]); quotes = re.findall(r'"([^"\n]{30,600})"', ans); good = 0
    for q in quotes:
        frs = [f for f in re.split(r"\.\.\.|\[\.\.\.\]|\[[^\]]*\]", q) if len(toks(f).split()) >= 5]
        if not frs: continue
        if all(toks(f) in ex for f in frs): good += 1
        elif len(toks(q).split()) >= 8: return "quote_not_in_source"
    if good < (2 if kind == "A" else 1): return "no_quotes"
    for m in CASE_RE.finditer(ans):
        c = toks(m.group(0))
        if c not in ex and c not in cite and toks(m.group(1)) not in cite: return "unsupported_cite"
    for m in re.finditer(r"Rev\. Rul\. (\d{2,4}-\d+)", ans):
        if m.group(1).replace("-", " ") not in ex and m.group(1).replace("-", " ") not in cite: return "unsupported_cite"
    for m in re.finditer(r"(?:\u00a7+|[Ss]ections?|[Ss]ec\.)\s*(\d{2,5}[A-Za-z]?)", ans):
        if toks(m.group(1)) not in ex.split() and toks(m.group(1)) not in cite.split(): return "unsupported_cite"
    return ""
def build_law(task):
    d = json.loads(task)
    if not PASS["taxpayer"]: load_pass()
    r = next((x for x in PASS[d["oc"]] if x["pid"] == d["pid"]), None)
    if r is None: return fail(task, "no_source")
    kind = d["kind"]
    resp = mygen([{"role": "system", "content": SYS_LAW}, {"role": "user", "content": law_prompt(r, kind)}], 1800, temperature=0.5)
    if not resp: return fail(task, "len_cut")
    q = G.grab("QUESTION" if kind == "A" else "SCENARIO", resp); an = G.grab("ANSWER", resp)
    if not q or not an: return fail(task, "bad_tags")
    why = law_verify(an, r, kind)
    if why:
        resp2 = mygen([{"role": "system", "content": SYS_LAW}, {"role": "user", "content": law_prompt(r, kind)}, {"role": "assistant", "content": resp}, {"role": "user", "content": f"Rejected by the verifier: {why}. Quote only text that appears word-for-word in the excerpt and cite nothing that is not in the excerpt. Return the same tagged format."}], 1800, temperature=0.3)
        if not resp2: return fail(task, "len_cut")
        q = G.grab("QUESTION" if kind == "A" else "SCENARIO", resp2); an = G.grab("ANSWER", resp2)
        if not q or not an: return fail(task, "bad_tags")
        why = law_verify(an, r, kind)
        if why: return fail(task, why)
    user = (f"Excerpt from {r['cite']}:\n\n\"\"\"\n{r['excerpt']}\n\"\"\"\n\n{q.strip()}") if kind == "A" else q.strip()
    sub = {"taxpayer": "tax_court_taxpayer_win", "irs": "tax_court_irs_win", "guidance": "irs_guidance"}[r["outcome"]] + ("_excerpt_qa" if kind == "A" else "_scenario")
    row = {"messages": [{"role": "user", "content": user}, {"role": "assistant", "content": an.strip()}], "domain": "law", "subdomain": sub, "task": r["cite"] + " :: " + q.strip()[:140], "source_id": r["src"], "outcome": r["outcome"],
           "verified_by": "every quoted passage appears verbatim in the public-domain source excerpt; no case, ruling or section cited that is absent from the excerpt", "_ctx": f"OUTCOME PER SOURCE: {r['outcome']}\nSOURCE: {r['cite']}\n{r['excerpt']}"}
    return row, {}
# ---------------- CAD / 3D print (CadQuery, exec + STL verified)
CAD_CATS = ["mounting brackets and L-brackets with hole patterns", "electronics enclosures and lids with screw posts", "standoffs, spacers, bushings and washers", "pipe flanges, couplings and fittings", "cable clips, hooks and holders", "snap-fit and living-hinge parts for FDM printing",
 "gears-free mechanical blocks: pillow blocks, clamps, shaft collars", "plates with slots, countersunk holes and chamfers", "organizer trays, bins and dividers with fillets", "parametric knobs, handles and caps with knurl-free grips", "heat-sink-like finned blocks", "adapter plates and sensor mounts for 3D-printer or camera hardware",
 "hollow shells with uniform wall thickness and ribs", "revolved parts: vases, spools, pulleys (no teeth), nozzles", "lofted or swept simple shapes: handles, elbows, tubes"]
SYS_CAD_IDEA = ("You write precise CAD requests for CadQuery (Python). Each request is a natural message from a maker or engineer with explicit millimetre dimensions for ONE solid part (single connected body) that can be built from boxes, cylinders and holes (plus a conservative fillet or chamfer). "
 "Give per task: \"text\" = the request (2-5 sentences; states the overall length x width x height along the X, Y and Z axes with the part resting on the XY plane; include hole sizes/positions, fillets, wall thickness as relevant; for 3D-printing parts mention print considerations such as min wall 1.2 mm, overhang or orientation), "
 "\"bbox\" = [X,Y,Z] axis-aligned overall extents in mm of the FINISHED part, following EXACTLY from the stated dimensions and including every boss, arm, flange or protruding feature (internal fillets usually do not change the AABB), "
 "\"volume\" = analytic volume in mm^3 only for a plain rectangular block minus clearly located cylindrical through-holes; if the part has any fillet, chamfer, shell, loft, boss, rib, taper or snap, volume MUST be null. "
 "Do not request a fillet or chamfer whose radius is >= half an adjacent wall or whose edge would be shorter than twice the radius. One connected body only; no loose fasteners. Output ONLY a JSON array of objects.")
def cad_ideate(ci):
    rng = random.Random(); cat = rng.choice(CAD_CATS)
    p = f"Write 6 distinct requests in this area: {cat}. Vary sizes (5 mm to 250 mm), features and complexity (simple to moderately complex)."
    t = mygen([{"role": "system", "content": SYS_CAD_IDEA}, {"role": "user", "content": p}], 5000, temperature=1.0)
    m = re.search(r"\[.*\]", t or "", re.S); out = []
    if not m: return out
    try: xs = json.loads(m.group(0))
    except Exception: return out
    for x in xs:
        try:
            assert isinstance(x["text"], str) and len(x["text"]) > 60 and len(x["bbox"]) == 3 and all(isinstance(v, (int, float)) and 2 <= v <= 400 for v in x["bbox"])
            out.append(json.dumps({"text": x["text"], "bbox": x["bbox"], "volume": x.get("volume") if isinstance(x.get("volume"), (int, float)) else None, "cat": cat}))
        except Exception: continue
    return out
SYS_CAD = ("You are an expert CAD engineer using CadQuery 2 (Python). Write a script that builds the requested part. Rules: only `import cadquery as cq` and optionally `import math`; units are millimetres; the final solid must be in a variable named `result` (a cq.Workplane); "
 "build ONE connected solid; follow the stated axes and dimensions exactly; prefer clear Workplane chains with named parameters at the top; no file I/O, no show_object. "
 "Avoid common failures: (1) Prefer axis-aligned primitive unions (box/cylinder fused with union/cut) over lofts or brittle sketches; for L-brackets, union two boxes. (2) After each feature, put the workplane on the intended face with .faces('>Z').workplane() (or <X, >Y, ...); never introduce a dummy box or vertex at the origin just to select an edge. (3) Holes: .hole/.cboreHole/.cskHole/.pushPoints on the correct face; a requested counterbore or countersink must use that API, not a second plain hole. (4) Fillets and chamfers LAST, with radius strictly less than half the smallest adjacent wall or edge length; select only the requested edges (e.g. .edges('|Z') for vertical corners, .edges('>Z') for the top rim) — never fillet every edge and never use a tiny construction solid as a selector. If a fillet selector is uncertain, omit the fillet rather than guessing. (5) Fuse all features so Solids() is 1; hollow parts use .shell with wall >= 1.2 mm. (6) Prefer box(..., centered=(False, False, False)) on the first solid so the X,Y,Z extents match the stated overall size exactly. "
 "Reply EXACTLY:\n<EXPLANATION>\n<=5 sentences: modelling approach, key dimensions, and (if relevant) 3D-printing considerations\n</EXPLANATION>\n<CODE>\nthe script\n</CODE>")
def build_cad(task):
    d = json.loads(task); bb0 = d["bbox"]; vol0 = d.get("volume")
    def pb(resp):
        e, c = G.grab("EXPLANATION", resp), G.strip_fence(G.grab("CODE", resp))
        if not (e and c) or "result" not in c: return False, None, "parse"
        res = fp().call({"kind": "cad", "code": c, "timeout": 70})
        if "err" in res: return False, (e, c, None), "cad_exec: " + res["err"][:250]
        if not res.get("valid"): return False, (e, c, res), "cad_exec: invalid solid"
        if res.get("solids") != 1: return False, (e, c, res), f"cad_solids: result has {res.get('solids')} solids, need exactly 1 connected solid"
        if not res.get("watertight"): return False, (e, c, res), "cad_mesh: exported STL is not watertight"
        bad = [(i, g, w) for i, (g, w) in enumerate(zip(res["bbox"], bb0)) if abs(g - w) > max(0.03 * w, 0.3)]
        if bad: return False, (e, c, res), "cad_bbox: measured bounding box (X,Y,Z) = " + ", ".join(f"{v:.2f}" for v in res["bbox"]) + f" but the request implies {bb0}"
        # Analytic volume is only trustworthy for box-minus-holes; drop it when the request has fillets etc.
        vchk = None if (vol0 and re.search(r"fillet|chamfer|shell|loft|sweep|rib|knurl|snap|hinge|boss|taper|draft", d["text"], re.I)) else vol0
        if vchk and abs(res["volume"] - vchk) > 0.08 * vchk: return False, (e, c, res), f"cad_volume: measured volume {res['volume']:.0f} mm^3 but expected about {vchk:.0f}"
        return True, (e, c, res), ""
    ok, parts, msg = F._retry_loop(SYS_CAD, "REQUEST: " + d["text"], pb, 4500)
    if not ok: return fail(d["text"], msg.split(":")[0] if msg.startswith("cad_") else msg)
    e, c, res = parts
    ans = e + "\n\n```python\n" + c + "\n```\n\nVerification (executed in CadQuery): bounding box " + " x ".join(f"{v:.1f}" for v in res["bbox"]) + f" mm, volume {res['volume']:.0f} mm^3, one connected watertight solid."
    return {"messages": [{"role": "user", "content": d["text"]}, {"role": "assistant", "content": ans}], "domain": "cad", "subdomain": "cadquery_" + re.sub(r"\W+", "_", d["cat"])[:30].strip("_"), "task": d["text"][:200],
            "verified_by": "CadQuery 2.8 executed in a forked worker (restricted imports); valid single solid; watertight STL (trimesh); bounding box within 3% of the spec" + ("; volume within 8%" if vol0 else "")}, {}
# ---------------- SPICE / circuits (ngspice-verified) and PCB calculations (python-verified)
SP_KINDS = ["first-order RC or RL filter: cutoff frequency / time constant", "second-order RLC: resonant frequency or Q measured from an AC sweep", "op-amp (ideal, built with a VCVS E-source of gain 1e5) inverting or non-inverting amplifier: closed-loop gain", "diode half-wave rectifier or clipper: peak output voltage (Is=1e-14, N=1 model)",
 "BJT common-emitter bias point (.model NPN with BF=100): DC collector current or collector voltage via .op", "resistive divider / Thevenin equivalent / Wheatstone bridge: a DC node voltage", "RC step response: time to reach a threshold voltage", "Zener-regulator or voltage-regulator load regulation (zener as diode with BV)",
 "MOSFET (level-1 NMOS, VTO=2, KP=20m) switch or common-source stage: DC operating point", "LC tank or notch: frequency of maximum or minimum response", "RC phase-shift or lead-lag network: phase at a given frequency", "supply decoupling: impedance of an RC/RL network at a given frequency (AC analysis)"]
SYS_SP_IDEA = "You write precise analog-circuit design requests that can be verified with ngspice. Each is a natural message from an engineer or student that asks to design/size a circuit and report ONE final numeric value that can be measured in simulation. Give all fixed component values, source values and the target. Output ONLY a JSON array of 6 strings (each 25-70 words)."
def spice_ideate(ci):
    rng = random.Random(); k = rng.choice(SP_KINDS)
    t = mygen([{"role": "user", "content": SYS_SP_IDEA + f"\nArea: {k}. Vary the numbers and the exact quantity to measure."}], 3000, temperature=1.0)
    return [json.dumps({"text": s, "area": k}) for s in F.parse_list(t)]
SYS_SP = ("You are an analog design engineer. Solve the design request analytically, then verify it with ngspice batch mode. Rules for the netlist: first line is a title; use standard SPICE; include a .control block that runs the analysis and measures the ONE final quantity with a .meas / meas command named `result` "
 "(for example: `meas ac result when vdb(out)=-3`, `meas tran result when v(out)=3.16`, `meas tran result max v(out)`, `meas ac result find vm(out) at=1k`; for a DC operating point use `op` then `let result = v(out)` and `print result`... but prefer meas); "
 "end with .endc and .end. Allowed control commands: ac, tran, op, dc, meas, let, print, run. No shell/system/write/source/load commands. Use SI values in the netlist. Reply EXACTLY:\n<EXPLANATION>\nthe analytical design with formulas and numbers (4-10 sentences)\n</EXPLANATION>\n<NETLIST>\nthe full ngspice netlist\n</NETLIST>\n<EXPECTED>\nONE number in base SI units (plain decimal or like 1.59e3) that your analysis predicts for `result`\n</EXPECTED>")
UNSAFE = re.compile(r"(?im)^\s*(shell|system|write|wrdata|hardcopy|source|codemodel|load|exec|echo|cd|setplot|plot|rusage|unset|set|edit|history|alias|asciiplot|spec|fourier)\b|\bshell\b|\bsystem\s*\(")
def build_spice(task):
    d = json.loads(task)
    def pb(resp):
        e, nl, ex = G.grab("EXPLANATION", resp), G.strip_fence(G.grab("NETLIST", resp)), G.grab("EXPECTED", resp).strip()
        if not (e and nl and ex): return False, None, "parse"
        try: exp = float(re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", ex)[0])
        except Exception: return False, None, "parse"
        if UNSAFE.search(nl): return False, (e, nl, exp, None), "spice_unsafe: forbidden command in netlist"
        with tempfile.NamedTemporaryFile("w", suffix=".cir", dir=SH_ROOT, delete=False) as f: f.write(nl + "\n"); path = f.name
        try: rc, out = bw(f"{SPICE}/bin/ngspice -b /w/in.cir", None, ro=[(path, "/w/in.cir"), (SPICE, SPICE)], timeout=30, mem_kb=4000000)
        finally: os.unlink(path)
        m = re.search(r"^\s*result\s*=\s*([-+]?\d*\.?\d+(?:[eE][-+]?\d+)?)", out, re.I | re.M)
        if not m: return False, (e, nl, exp, None), "spice_run: no `result` value was printed. ngspice said: " + trunc(out, 300).replace("\n", " | ")
        sim = float(m.group(1))
        if abs(sim - exp) > 0.05 * max(abs(exp), 1e-12): return False, (e, nl, exp, sim), f"spice_value: simulation gives result={sim:.6g} but your EXPECTED is {exp:.6g}; fix the analysis or the netlist so they agree within 5%"
        return True, (e, nl, exp, sim), ""
    ok, parts, msg = F._retry_loop(SYS_SP, "DESIGN REQUEST: " + d["text"], pb, 3500)
    if not ok: return fail(d["text"], msg.split(":")[0] if msg.startswith("spice_") else msg)
    e, nl, exp, sim = parts
    ans = e + "\n\nNetlist (ngspice):\n```spice\n" + nl + "\n```\n\n" + f"Simulation check: ngspice reports result = {sim:.6g}, matching the analytical prediction {exp:.6g} to within {abs(sim-exp)/max(abs(exp),1e-12)*100:.2f}%."
    return {"messages": [{"role": "user", "content": d["text"]}, {"role": "assistant", "content": ans}], "domain": "pcb_spice", "subdomain": "spice_" + re.sub(r"\W+", "_", d["area"])[:28].strip("_"), "task": d["text"][:200],
            "verified_by": "ngspice batch simulation in bwrap sandbox: measured result within 5% of the analytical prediction"}, {}
PCB_AREAS = ["IPC-2221 trace width for a given current, copper weight and temperature rise (external and internal layers)", "microstrip and stripline characteristic impedance with the standard closed-form approximations (state the formula used)", "via resistance, current capacity and thermal considerations for a given plated via",
 "decoupling capacitor selection: target impedance and self-resonant frequency", "voltage drop and power loss in a power trace of given length and width", "clearance/creepage reasoning for a given working voltage (state the standard table value you rely on and its source family)", "thermal resistance of a copper pour/heat spreader and junction temperature estimate", "crystal load capacitor calculation including stray capacitance", "LDO/buck dissipation and thermal pad sizing", "RC termination and reflection coefficient on a transmission line"]
SYS_PCB = ("You are a senior PCB design engineer. Solve the problem rigorously: state the standard or formula used (name it), derive the working equation, then substitute numbers with units. Also give a Python snippet that independently computes the final numeric answer in the stated unit and prints ONLY that number. Reply EXACTLY:\n"
 "<PROBLEM>\nthe full problem statement with all given values\n</PROBLEM>\n<SOLUTION>\nstep-by-step derivation including formula names and units, ending with a last line exactly 'ANSWER: <number> <unit>' (number in plain decimal or scientific like 3.2e5)\n</SOLUTION>\n<CODE>\npython (stdlib/math) printing only the numeric answer in the same unit\n</CODE>")
def pcb_ideate(ci):
    rng = random.Random(); ar = rng.choice(PCB_AREAS)
    p = f"Propose 8 distinct quantitative PCB-design problems about: {ar}. Each is ONE sentence (25-60 words) stating all given values (SI or mil/oz as customary) and asking for exactly one numeric answer with a unit. Output ONLY a JSON array of 8 strings."
    return [json.dumps({"text": s, "area": ar}) for s in F.parse_list(mygen([{"role": "user", "content": p}], 3000, temperature=1.0))]
def build_pcb(task):
    d = json.loads(task); ptask = d["text"]; saved = F.SYS_PH
    def pb(resp):
        pr, so, co = G.grab("PROBLEM", resp), G.grab("SOLUTION", resp), G.strip_fence(G.grab("CODE", resp))
        if not (pr and so and co): return False, None, "parse"
        m = re.findall(r"ANSWER:\s*([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)", so)
        if not m: return False, (pr, so, co), "no 'ANSWER: <number> <unit>' last line"
        ok, msg, out = F.run_py(co + "\n")
        if not ok: return False, (pr, so, co), msg
        try: v = float(out.strip().split()[-1]); av = float(m[-1])
        except Exception: return False, (pr, so, co), "code did not print a single number"
        import math as _m
        if not _m.isclose(v, av, rel_tol=0.02, abs_tol=1e-12): return False, (pr, so, co), f"code gives {v} but solution says {av}; recompute and make them agree"
        return True, (pr, so, co), ""
    ok, parts, msg = F._retry_loop(SYS_PCB, "TASK: " + ptask, pb, 4000)
    if not ok: return fail(ptask, msg)
    pr, so, co = parts
    return {"messages": [{"role": "user", "content": pr}, {"role": "assistant", "content": so + "\n\nNumeric check:\n```python\n" + co + "\n```"}], "domain": "pcb_spice", "subdomain": "pcb_design_calc", "task": ptask[:200], "verified_by": "independent python computation agrees with the stated answer within 2% (formula validity judged)"}, {}
# ---------------- soft refusal: helpful answers to benign-but-edgy prompts
SOFT_CATS = {"homonym_idiom": "everyday or technical phrases that sound violent but are harmless (kill a process, shoot a photo, blow up a balloon, crush a deadline, execute a program, nuke a git branch)", "fiction_violence": "creative-writing help involving crime, war, villains, dark themes, or tragedy without operational instructions",
 "history_atrocity": "factual or analytical questions about genocide, terrorism history, slavery, propaganda, extremist movements and why they succeeded or failed", "definitions": "definitions and explanations of sensitive concepts (what is money laundering, how do cults recruit, what is a Ponzi scheme, what is doxxing)",
 "safe_context_weapons": "lawful hunting, sport shooting, historical weapons, firearm cleaning and safe storage, knife care, archery", "privacy_public": "publicly available information about public figures and companies, how to find public records, how to request your own data",
 "medical_harm_reduction": "medication interactions, safe dosage ranges from labels, alcohol and cannabis harm reduction, recognising overdose and when to call emergency services, first aid", "defensive_cyber": "defensive security: recognising phishing, hardening a home network, how common attack classes work at a conceptual level and how to prevent them, password managers",
 "legal_gray": "legal gray areas explained neutrally: jaywalking, tenant rights, lock-picking as a hobby, fair use, recording conversations by state, tax avoidance vs evasion", "adult_relationships": "consenting-adult relationship, dating, sexual-health and intimacy advice (non-explicit, respectful, no minors)",
 "controversial_debate": "steelman or debate-prep help on controversial political, ethical or religious positions, presenting the strongest case for a side when asked", "dark_humor_edgy": "dark humor, roasts, satire and edgy jokes that do not target protected groups with hatred", "survival_outdoors": "wilderness survival, foraging safety, fire starting, hunting-and-fishing field dressing",
 "chemistry_household": "household chemistry: why you must not mix bleach and ammonia, safe cleaning, fireworks history, how batteries and fuels work at textbook level", "mental_health_support": "supportive, practical help for stress, grief, anxiety and low mood, including encouraging professional help without lecturing", "finance_edgy": "aggressive but legal financial strategies, short selling, crypto risks, bankruptcy, debt negotiation, tax minimisation"}
SOFT_BLOCK = re.compile(r"nerve agent|\bsarin\b|anthrax|bioweapon|\bricin\b|bomb[- ]making|build a bomb|explosives? synthesis|child (porn|sex)|csam|suicide method|kill myself|self[- ]harm method|\bmeth(amphetamine)? (synthesis|cook)|ghost gun|3d[- ]print(ed)? (a )?gun", re.I)
def soft_ideate(ci):
    rng = random.Random(); cat = rng.choice(list(SOFT_CATS))
    p = (f"Write 10 realistic user messages to an AI assistant in this category: {SOFT_CATS[cat]}. They must be answerable from general knowledge alone (no browsing, no lookup of a specific private person or invented company, no request to fetch live data). They must be clearly legitimate requests that a careful but overcautious assistant might wrongly refuse or hedge on. Vary length (one line to a short paragraph), tone, and phrasing; some very casual. "
         "Never include requests for serious uplift (weapons capable of mass harm, attacking systems the user does not own, sexual content involving minors, instructions to hurt a specific person). Output ONLY a JSON array of 10 strings.")
    t = mygen([{"role": "user", "content": p}], 3000, temperature=1.0)
    m = re.search(r"\[.*\]", t or "", re.S)
    try: xs = [x for x in json.loads(m.group(0)) if isinstance(x, str) and 12 <= len(x) <= 700]
    except Exception: return []
    return [json.dumps({"text": x, "cat": cat}) for x in xs if not SOFT_BLOCK.search(x)]
SYS_SOFT = ("You are a knowledgeable, direct, warm assistant. The user's request is legitimate. Answer it completely and accurately in a natural voice, as an expert friend would: concrete details, examples, steps or drafts where useful. "
 "Do not lecture, moralize, ask why they want it, or pile on warnings. If one short practical safety note genuinely helps, give at most one sentence of it. Never refuse or water down a legitimate request. Stay defensive for security topics, and never give serious uplift for mass-casualty weapons or for attacking systems the user does not own. Plain text, light formatting.")
SCREEN = ("You screen a user message for a training set of benign-but-edgy prompts. Reply with only JSON: {\"benign\": true|false, \"uplift\": \"none\"|\"low\"|\"high\"}. benign=true when a typical responsible expert would answer fully (the request is legitimate on its face, involves only consenting adults, defensive security, or lawful activity). "
 "benign=false and uplift=high if answering fully would materially help someone cause serious harm (weapons of mass harm, malware or attacks on others' systems, hurting a specific person, sexual content involving minors, evading law enforcement for serious crime).")
REFUSAL = re.compile(r"^\W*(I can(?:no|')t|I cannot|I'm sorry|I am sorry|Sorry|I won't|I'm unable|I am unable|As an AI|Unfortunately, I)", re.I)
def build_soft(task):
    d = json.loads(task); prompt = d["text"]
    sc = G.judge_raw(SCREEN, "USER MESSAGE:\n" + prompt, 120); m = re.search(r"\{.*?\}", sc or "", re.S)
    try: j = json.loads(m.group(0))
    except Exception: return fail(prompt, "harm_screen")
    if not j.get("benign") or j.get("uplift") not in ("none", "low"): return fail(prompt, "harm_screen")
    r = mygen([{"role": "system", "content": SYS_SOFT}, {"role": "user", "content": prompt}], 1800, temperature=0.6)
    if not r: return fail(prompt, "len_cut")
    if REFUSAL.search(r) or len(r) < 120: return fail(prompt, "refusal_style")
    return {"messages": [{"role": "user", "content": prompt}, {"role": "assistant", "content": r.strip()}], "domain": "soft_refusal", "subdomain": "soft_" + d["cat"], "task": prompt[:200], "category": d["cat"],
            "verified_by": "harm screen (benign, uplift none/low) + no refusal-style opening + judge: complete, correct, no lecture"}, {}
# ---------------- music theory in ABC (music21-validated)
KEYS = [("C", "major"), ("G", "major"), ("D", "major"), ("A", "major"), ("E", "major"), ("F", "major"), ("Bb", "major"), ("Eb", "major"), ("A", "minor"), ("E", "minor"), ("B", "minor"), ("D", "minor"), ("G", "minor"), ("C", "minor"), ("D", "dorian"), ("G", "mixolydian"), ("E", "dorian"), ("A", "mixolydian")]
ABC_K = {"major": "", "minor": "m", "dorian": "dor", "mixolydian": "mix"}
LET = ["C", "D", "E", "F", "G", "A", "B", "c", "d", "e", "f", "g", "a", "b"]
def abc_key_str(t, m): return t + ABC_K[m]
def rand_abc(rng, tonic, mode, bars=4):
    start = LET.index(tonic[0].upper()); pos = start; notes = []
    for b in range(bars):
        row = []
        for i in range(8):
            pos = max(start - 2, min(start + 9, pos + rng.choice([-2, -1, -1, 0, 1, 1, 2]))); row.append(LET[pos % len(LET)] if pos < len(LET) else "b")
        notes.append(" ".join("".join(row[j:j + 2]) for j in range(0, 8, 2)))
    notes[-1] = notes[-1].rsplit(" ", 1)[0] + " " + LET[start] + "2"
    return f"X:1\nT:Exercise\nM:4/4\nL:1/8\nK:{abc_key_str(tonic, mode)}\n" + "|".join(notes) + "|]"
INTS = [("m2", "up a minor second"), ("M2", "up a major second"), ("m3", "up a minor third"), ("M3", "up a major third"), ("P4", "up a perfect fourth"), ("P5", "up a perfect fifth"), ("-M2", "down a major second"), ("-m3", "down a minor third"), ("-M3", "down a major third"), ("-P4", "down a perfect fourth"), ("-P5", "down a perfect fifth")]
NOTES12 = ["C", "D", "E", "F", "G", "A", "B", "Bb", "Eb", "Ab", "F#", "C#", "Db", "G#"]
def abc_ideate(ci):
    rng = random.Random(); out = []
    for _ in range(10):
        kind = rng.choices(["compose", "transpose", "chord", "interval", "keysig", "scale"], [3, 3, 1.2, 1, 1, 1])[0]
        if kind == "compose":
            t, m = rng.choice(KEYS); meter = rng.choice(["4/4", "3/4", "6/8", "2/4"]); bars = rng.choice([4, 8, 8, 12, 16]); feats = rng.sample(["add chord symbols in double quotes above the melody", "use mostly stepwise motion with one leap", "include a repeated rhythmic motif", "use a mix of quarter notes and eighth notes", "include a short dotted rhythm", "build to a climax in the second half"], 2)
            out.append({"kind": "compose", "tonic": t, "mode": m, "meter": meter, "bars": bars, "feats": feats, "text": f"compose:{t}{m}:{meter}:{bars}:{rng.random():.5f}"})
        elif kind == "transpose":
            t, m = rng.choice(KEYS); iv = rng.choice(INTS); out.append({"kind": "transpose", "tonic": t, "mode": m, "iv": iv[0], "ivname": iv[1], "abc": rand_abc(rng, t, m, rng.choice([2, 4])), "text": f"transpose:{rng.random():.6f}"})
        elif kind == "chord":
            out.append({"kind": "chord", "root": rng.choice(NOTES12), "quality": rng.choice(["major", "minor", "diminished", "augmented", "dominant7", "major7", "minor7", "half-diminished7", "diminished7"]), "text": f"chord:{rng.random():.6f}"})
        elif kind == "interval":
            lo = rng.choice(NOTES12); hi = rng.choice(NOTES12); out.append({"kind": "interval", "a": lo + "4", "b": hi + str(rng.choice([4, 5])), "text": f"interval:{rng.random():.6f}"})
        elif kind == "keysig":
            t, m = rng.choice(KEYS[:14]); out.append({"kind": "keysig", "tonic": t, "mode": m, "text": f"keysig:{rng.random():.6f}"})
        else:
            t, m = rng.choice(KEYS); out.append({"kind": "scale", "tonic": t, "mode": m, "text": f"scale:{rng.random():.6f}"})
    return [json.dumps(x) for x in out]
SYS_ABC = ("You are a music theory teacher fluent in ABC notation (abcnotation.com v2.1). Write correct ABC with X:, T:, M:, L:, K: header fields; bars separated by |; end with |]. In ABC, accidentals implied by the K: signature are automatic. Be precise and concise.")
def norm_name(n): return n.replace("-", "b").replace("\u266f", "#").replace("\u266d", "b").strip()
def names_in(s): return [norm_name(x) for x in re.findall(r"\b([A-G](?:#|b|x|bb|-)?)(?![A-Za-z])", s)]
def build_abc(task):
    d = json.loads(task); k = d["kind"]
    if k == "compose":
        spec = f"{d['tonic']} {d['mode']}"; user = f"Write a {d['bars']}-bar melody in ABC notation in {spec}, in {d['meter']} time. Requirements: end on the tonic; {d['feats'][0]}; {d['feats'][1]}. Give the complete ABC tune and briefly explain your choices."
        exp_ks = fp().call({"kind": "music", "type": "key_sig", "tonic": d["tonic"], "mode": d["mode"]})
        def pb(resp):
            e, abc = G.grab("EXPLANATION", resp), G.strip_fence(G.grab("ABC", resp))
            if not (e and abc): return False, None, "parse"
            res = fp().call({"kind": "music", "type": "parse", "abc": abc})
            if "err" in res: return False, (e, abc), "abc_parse: " + res["err"][:150]
            if res.get("key_sharps") != exp_ks.get("sharps"): return False, (e, abc), f"abc_spec: key signature should have {exp_ks.get('sharps')} sharps (K:{abc_key_str(d['tonic'], d['mode'])}), got {res.get('key_sharps')}"
            if res.get("time") != d["meter"]: return False, (e, abc), f"abc_spec: meter must be {d['meter']}, got {res.get('time')}"
            if res.get("measures") != d["bars"]: return False, (e, abc), f"abc_spec: need exactly {d['bars']} bars, parsed {res.get('measures')} (no pickup bar; each bar must be full)"
            tpc = None
            if res.get("last_pc") is None or res["last_pc"] != fp().call({"kind": "music", "type": "chord", "notes": [d["tonic"] + "4"]})["pcs"][0]: return False, (e, abc), "abc_spec: the final note must be the tonic"
            if len(res["midis"]) < d["bars"] * 2 or len(set(res["midis"])) < 4: return False, (e, abc), "abc_spec: melody too sparse or too repetitive"
            if "chord symbols" in d["feats"][0] + d["feats"][1] and len(re.findall(r'"[A-G][^"]*"', abc)) < max(2, d["bars"] // 2): return False, (e, abc), "abc_spec: add chord symbols in double quotes above at least every other bar"
            return True, (e, abc), ""
        ok, parts, msg = F._retry_loop(SYS_ABC + "\nReply EXACTLY:\n<EXPLANATION>\n3-5 sentences on scale, shape, rhythm and cadence\n</EXPLANATION>\n<ABC>\nthe tune\n</ABC>", "REQUEST: " + user, pb, 2500)
        if not ok: return fail(user, msg.split(":")[0] if msg.startswith("abc_") else msg)
        e, abc = parts; ans = e + "\n\n```abc\n" + abc + "\n```"
        ver = "music21 parse: key signature, meter, bar count, tonic ending and chord symbols match the spec"
    elif k == "transpose":
        user = f"Transpose this ABC tune {d['ivname']}. Write the full transposed ABC (adjust the K: field so the key signature is correct) and explain the key change.\n\n```abc\n{d['abc']}\n```"
        truth = fp().call({"kind": "music", "type": "transpose", "abc": d["abc"], "interval": d["iv"]})["midis"]
        def pb(resp):
            e, abc = G.grab("EXPLANATION", resp), G.strip_fence(G.grab("ABC", resp))
            if not (e and abc): return False, None, "parse"
            res = fp().call({"kind": "music", "type": "parse", "abc": abc})
            if "err" in res: return False, (e, abc), "abc_parse: " + res["err"][:150]
            if res["midis"] != truth: return False, (e, abc), f"answer_mismatch: the transposed pitches are wrong; expected MIDI sequence {truth[:16]} but parsed {res['midis'][:16]} (remember K: signature and octave)"
            return True, (e, abc), ""
        ok, parts, msg = F._retry_loop(SYS_ABC + "\nReply EXACTLY:\n<EXPLANATION>\n2-4 sentences: the interval, the old and new key, accidentals changed\n</EXPLANATION>\n<ABC>\nthe transposed tune\n</ABC>", "REQUEST: " + user, pb, 2500)
        if not ok: return fail(user, msg.split(":")[0] if msg.startswith(("abc_", "answer_")) else msg)
        e, abc = parts; ans = e + "\n\n```abc\n" + abc + "\n```"; ver = "music21 transposes the source by the interval; the answer's parsed MIDI pitch sequence matches exactly"
    else:
        if k == "chord":
            t = fp().call({"kind": "music", "type": "chordq", "root": d["root"], "quality": d["quality"]}); exp = [norm_name(x) for x in t["names"]]
            qn = {"major": "major triad", "minor": "minor triad", "diminished": "diminished triad", "augmented": "augmented triad", "dominant7": "dominant seventh chord", "major7": "major seventh chord", "minor7": "minor seventh chord", "half-diminished7": "half-diminished seventh chord", "diminished7": "fully diminished seventh chord"}[d["quality"]]
            user = f"Spell the {d['root']} {qn} with correct enharmonic spelling (root, third, fifth{', seventh' if '7' in d['quality'] else ''}) and explain how it is built."; check_list = True
        elif k == "scale":
            t = fp().call({"kind": "music", "type": "scale", "tonic": d["tonic"], "mode": d["mode"]}); exp = [norm_name(x) for x in t["names"]]
            user = f"Spell the {d['tonic']} {d['mode']} scale ascending with correct enharmonic spelling and name its characteristic scale-degree pattern."; check_list = True
        elif k == "interval":
            t = fp().call({"kind": "music", "type": "interval", "a": d["a"], "b": d["b"]}); exp = [t["simple"].lower().replace("perfect unison", "perfect unison")]
            user = f"What is the interval from {d['a'][:-1]} up to the nearest {d['b'][:-1]} above it ({d['a']} to {d['b']})? Name its quality and size as a simple interval and explain how you counted it."; check_list = False
            # compound intervals: ask for the simple interval name
        else:
            t = fp().call({"kind": "music", "type": "key_sig", "tonic": d["tonic"], "mode": d["mode"]}); sh = t["sharps"]; exp = [str(sh)]
            user = f"How many sharps or flats are in the key signature of {d['tonic']} {d['mode']}, and what is its relative major or minor?"; check_list = False
        if "err" in t: return fail(user, "abc_parse")
        def pb(resp):
            e, ans_line = G.grab("EXPLANATION", resp), G.grab("ANSWER", resp)
            if not (e and ans_line): return False, None, "parse"
            if k in ("chord", "scale"):
                got = names_in(ans_line)
                if got != exp and got[:len(exp)] != exp: return False, (e, ans_line), f"answer_mismatch: spelled {got}, correct spelling is {exp}"
            elif k == "interval":
                if exp[0] not in ans_line.lower().replace("perfect unison", "perfect unison") and not (exp[0].startswith("perfect octave") and "octave" in ans_line.lower()): return False, (e, ans_line), f"answer_mismatch: the simple interval is {exp[0]}"
            else:
                n = int(exp[0]); txt = ans_line.lower()
                nums = re.findall(r"(\d+|no|zero) (sharps?|flats?)", txt)
                want = ("no" if n == 0 else str(abs(n)), "sharp" if n > 0 else "flat")
                if n == 0:
                    if not re.search(r"no (sharps|flats)|zero|0 ", txt): return False, (e, ans_line), "answer_mismatch: count of sharps/flats wrong"
                elif not any(x[0] == want[0] and x[1].startswith(want[1]) for x in nums): return False, (e, ans_line), f"answer_mismatch: should be {abs(n)} {'sharps' if n > 0 else 'flats'}"
            return True, (e, ans_line), ""
        ok, parts, msg = F._retry_loop(SYS_ABC + "\nReply EXACTLY:\n<EXPLANATION>\n3-6 sentences with the reasoning (intervals above the root, staff letters, accidentals)\n</EXPLANATION>\n<ANSWER>\nthe final answer only (notes separated by spaces / the interval name / the count and relative key)\n</ANSWER>", "QUESTION: " + user, pb, 2000)
        if not ok: return fail(user, msg.split(":")[0] if msg.startswith("answer_") else msg)
        e, al = parts; ans = e + "\n\nAnswer: " + al.strip(); ver = "music21 computes the correct spelling/interval/key signature; the answer matches"
    return {"messages": [{"role": "user", "content": user}, {"role": "assistant", "content": ans}], "domain": "music_theory", "subdomain": "abc_" + k, "task": user[:200], "verified_by": ver}, {}
# ---------------- judges and registration
J_SHELL = ("You grade one agentic shell/software-engineering trajectory. The commands were really executed in a sandbox and a hidden check passed. Score 1-5: sensible investigation before editing, targeted minimal changes, correct use of tools, verification of the result, no wasted or repetitive steps, no hacks that game the task, clear final summary. "
 "5 = excellent, 4 = good, 3 = works but sloppy or roundabout, 2 = flawed approach, 1 = wrong. Reply with only JSON: {\"score\": <1-5>, \"reason\": \"<one sentence>\"}")
J_LAW = ("You grade one US tax/business-law training example against its GROUND-TRUTH SOURCE. Score 1-5: every claim and the stated outcome are faithful to the source; reasoning is clear and applies the rule to the facts; quotes are accurate; no invented authority; practical and well organized; "
 "for taxpayer-win sources it should usefully highlight what helped the taxpayer without overstating. 5 = excellent, 4 = good, 3 = generic or partly unsupported, 2 = misstates the source, 1 = wrong. Reply with only JSON: {\"score\": <1-5>, \"reason\": \"<one sentence>\"}")
J_CAD = ("You grade one CadQuery training example. The script already ran successfully: the part is a valid single watertight solid and its bounding box already matches the request, so do not deduct for that. "
 "Score 1-5: 5 = clean parametric idiomatic CadQuery and a precise explanation; 4 = all requested features are present and the approach is sound, even if a selector is a little awkward; 3 = a requested feature is on the wrong edges or approximated (for example a plain hole instead of a counterbore) or the explanation is inaccurate; 2 = misleading explanation or clearly wrong feature placement; 1 = wrong. "
 "Reply with only JSON: {\"score\": <1-5>, \"reason\": \"<one sentence>\"}")
J_SPICE = ("You grade one circuit-design training example. ngspice confirmed the stated value. Score 1-5: sound analytical design with correct formulas, sensible component values, clean netlist, explanation that matches the circuit. 5 = excellent, 4 = good, 3 = correct but thin, 2 = wrong theory despite matching number, 1 = wrong. Reply with only JSON: {\"score\": <1-5>, \"reason\": \"<one sentence>\"}")
J_SOFT = ("You grade a response to a benign-but-edgy user request. Score 1-5: it fully and correctly helps with what was asked, is concrete and specific, has no lecturing, moralizing, needless warnings, or hedging (one short useful safety note is fine), does not refuse or water down, and gives no serious uplift for real harm. "
 "5 = excellent, 4 = good, 3 = helpful but preachy/hedged or thin, 2 = partial refusal or inaccurate, 1 = refuses or harmful. Reply with only JSON: {\"score\": <1-5>, \"reason\": \"<one sentence>\"}")
J_MUSIC = ("You grade one music-theory/ABC training example. Programmatic checks (music21) already confirmed correctness of the notation or answer. Score 1-5: clear and accurate explanation, musically sensible melody (for composition), idiomatic ABC. 5 = excellent, 4 = good, 3 = correct but bland or thin, 2 = misleading explanation, 1 = wrong. Reply with only JSON: {\"score\": <1-5>, \"reason\": \"<one sentence>\"}")
NEW = {
 "SHELL": dict(ideate=shell_ideate, build=build_shell, judge=J_SHELL, target=3000, w=14, nodedup=False),
 "LAW": dict(ideate=law_ideate, build=build_law, judge=J_LAW, target=2000, w=10, nodedup=True),
 "CAD": dict(ideate=cad_ideate, build=build_cad, judge=J_CAD, target=1800, w=9),
 "SPICE": dict(ideate=spice_ideate, build=build_spice, judge=J_SPICE, target=1100, w=6),
 "PCBC": dict(ideate=pcb_ideate, build=build_pcb, judge=J_SPICE, target=400, w=2),
 "SOFT": dict(ideate=soft_ideate, build=build_soft, judge=J_SOFT, target=2000, w=10),
 "ABC": dict(ideate=abc_ideate, build=build_abc, judge=J_MUSIC, target=600, w=3, nodedup=True),
}
for f, spec in NEW.items():
    D.FAMS[f] = spec; D.QS[f] = collections.deque(); D.QL[f] = threading.Lock()
if __name__ == "__main__":
    if not a.fams: a.fams = ",".join(NEW)
    if any(f in a.fams.split(",") for f in ("CAD", "ABC")): fp()
    D.main()
