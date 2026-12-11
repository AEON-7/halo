#!/usr/bin/env python3
"""eval_command v4: fresh holdouts (eval_v4/*_v4.jsonl) with stronger grading than v2 (exit-code only).
check types:
  last_float        exit 0 AND last stdout line parses as float within rtol/atol of check.value
  hidden_tests      model code + hidden asserts must exit 0
  exit_and_negative exit 0 AND last stdout float < 0 (docking score)
Usage:
  python eval_command_v4.py --tag gold
  python eval_command_v4.py --model-url http://127.0.0.1:8000/v1 --tag trained --seed 0
  python eval_command_v4.py --compare results/stock.seed0.summary.json results/trained.seed0.summary.json
Executor python: $EVAL_PY or mix_v4/venv_eval/bin/python (numpy scipy rdkit cadquery openmm vina meeko; ngspice on PATH).
"""
import argparse, json, os, re, subprocess, sys, tempfile, shutil, math
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
HERE = Path(__file__).resolve().parent
PY = os.environ.get("EVAL_PY", sys.executable)
SETS = ["mol_rdkit_v4", "mol_dock_v4", "mol_kinetics_v4", "mol_render_v4", "mol_md_v4", "build_sim_v4", "code_x_v4"]
FENCE = re.compile(r"```(?:python|py)?\n(.*?)```", re.S)
TO = {"MOL_DOCK": 300, "MOL_MD": 120, "PHYS_SIM": 120, "MICRO_GROWTH": 90, "CAD_X": 90, "PCB_X": 60}

def extract_code(text):
    ms = FENCE.findall(text or "")
    return ms[-1] if ms else ""

def last_float(so):
    for line in reversed((so or "").strip().splitlines()):
        line = line.strip()
        if line:
            try: return float(line)
            except ValueError: return None
    return None

def score(it, reply):
    code = extract_code(reply)
    if not code: return False, "", "no python block"
    chk = it["check"]
    if chk["type"] == "hidden_tests": code += "\n\n" + it["hidden_tests"]
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "sol.py"; p.write_text(code)
        try:
            r = subprocess.run([PY, str(p)], capture_output=True, text=True, timeout=TO.get(it["family"], 60), cwd=td,
                               env={**os.environ, "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"})
        except subprocess.TimeoutExpired:
            return False, "", "timeout"
    so, se = r.stdout or "", r.stderr or ""
    if r.returncode != 0: return False, so[-300:], se[-300:]
    v = last_float(so)
    if chk["type"] == "hidden_tests": return True, so[-200:], ""
    if v is None or not math.isfinite(v): return False, so[-300:], "last line not a number"
    if chk["type"] == "exit_and_negative": return v < 0, so[-200:], ""
    ok = abs(v - chk["value"]) <= max(chk.get("atol", 1e-9), chk.get("rtol", 0) * abs(chk["value"]))
    return ok, so[-200:], "" if ok else ("got %s want %s" % (v, chk["value"]))

def call_model(url, prompt, seed, max_tokens=4096):
    import urllib.request
    body = json.dumps({"model": "inkling", "messages": [{"role": "user", "content": prompt}],
                       "temperature": 0.6, "top_p": 0.95, "max_tokens": max_tokens, "seed": seed}).encode()
    req = urllib.request.Request(url.rstrip("/") + "/chat/completions", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        return json.loads(resp.read())["choices"][0]["message"]["content"]

def run_tag(url, tag, seed, out_dir, workers):
    shutil.copy(HERE / "assets" / "rec_1M17.pdbqt", "/tmp/v4_rec_1M17.pdbqt")
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    work = []
    for s in SETS:
        p = HERE / ("%s.jsonl" % s)
        if p.exists(): work += [(s, json.loads(l)) for l in open(p) if l.strip()]
    def one(x):
        s, it = x
        try:
            reply = it["gold"] if not url else call_model(url, it["prompt"], seed)
            ok, so, se = score(it, reply)
        except Exception as e:
            ok, so, se = False, "", str(e)[:300]
        return {"id": it["id"], "set": s, "family": it["family"], "pass": bool(ok),
                "stdout": so, "stderr": (se or "")[:300]}
    with ThreadPoolExecutor(workers) as ex:
        results = list(ex.map(one, work))
    by_set = {}
    for s in SETS:
        sub = [r for r in results if r["set"] == s]
        if not sub: continue
        by_set[s] = {"n": len(sub), "pass": sum(r["pass"] for r in sub),
                     "rate": round(sum(r["pass"] for r in sub) / len(sub), 4)}
        print("%s: %d/%d" % (s, by_set[s]["pass"], by_set[s]["n"]), flush=True)
    summary = {"tag": tag, "seed": seed, "by_set": by_set,
               "overall_pass": sum(r["pass"] for r in results), "overall_n": len(results),
               "overall_rate": round(sum(r["pass"] for r in results) / max(len(results), 1), 4)}
    with open(out_dir / ("%s.seed%d.jsonl" % (tag, seed)), "w") as f:
        for r in results: f.write(json.dumps(r) + "\n")
    json.dump(summary, open(out_dir / ("%s.seed%d.summary.json" % (tag, seed)), "w"), indent=2)
    print(json.dumps(summary, indent=2), flush=True)
    return summary

def compare(a, b):
    s = json.load(open(a)); t = json.load(open(b)); rows = []
    for k in sorted(set(s.get("by_set", {})) | set(t.get("by_set", {}))):
        sr = s["by_set"].get(k, {}).get("rate", 0); tr = t["by_set"].get(k, {}).get("rate", 0)
        rows.append({"set": k, "stock": sr, "trained": tr, "delta": round(tr - sr, 4)})
    out = {"stock_overall": s.get("overall_rate"), "trained_overall": t.get("overall_rate"),
           "delta": round(t.get("overall_rate", 0) - s.get("overall_rate", 0), 4), "by_set": rows}
    print(json.dumps(out, indent=2)); return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model-url", default="")
    ap.add_argument("--tag", default="gold")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=str(HERE / "results"))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--compare", nargs=2, metavar=("STOCK", "TRAINED"))
    args = ap.parse_args()
    if args.compare: compare(args.compare[0], args.compare[1]); return
    run_tag(args.model_url, args.tag, args.seed, args.out, args.workers)

if __name__ == "__main__":
    main()
