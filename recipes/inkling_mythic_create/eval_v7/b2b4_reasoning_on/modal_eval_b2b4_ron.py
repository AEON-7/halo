"""modal_eval_v7.py -- FROZEN 3-seed B1-B5 FINAL official HALO benchmark (owner-approved: "Go ahead and run the clean fresh 190-prompt x 3-seed B1-B5 final eval").
Stock vs v5.2 in ONE Modal app run (imc-v5_2-eval-v7-b2b4-ron). Derived verbatim from eval_v6_b1b6/modal_eval_v6.py (itself from discovery_sweep_300 /
mythic_eval_v5_2): same image vLLM v0.35.0, same serve flags (--max-model-len 20480 / --max-num-seqs 256 / prefix caching), same request path, same
in-container shard SHA256 verification (v5.2 = merged if_final_v5_2 shard bf3af029..., the weights behind live HF revisions db35e6f0 / 6af0d616;
Stock = thinkingmachines/Inkling-2-Mini shard 65e60f51...). Changed only: app name, jobs file (190 prompts x seeds 2001-2003), volume tmp dir, outfmt.
  IMC_AEON_YES=1 modal run modal_eval_v7.py --confirm RUN --plan v5_2:4,stock:4
Generation only on Modal H200; ALL scoring is local on the box with the frozen verifiers (FROZEN_MANIFEST.json). Zero CAD dependencies."""
import os, subprocess, time, json, hashlib, threading, urllib.request, concurrent.futures as cf, modal
HERE = os.path.dirname(os.path.abspath(__file__))
JOBS_LOCAL = os.environ.get("EVAL_JOBS", os.path.join(HERE, "jobs", "eval_v7_b2b4_ron_jobs.jsonl"))
img = (modal.Image.from_registry("vllm/vllm-openai:v0.35.0-x86_64", add_python="3.12").entrypoint([])
       .env({"HF_HUB_OFFLINE": "1", "PYTHONUNBUFFERED": "1"})
       .add_local_file("/workspace/halo/post_sft/common/build_model_dir.py", "/post/build_model_dir.py", copy=True)
       .add_local_file(JOBS_LOCAL, "/post/jobs.jsonl", copy=True))
app = modal.App("imc-v5_2-eval-v7-b2b4-ron")
vol = modal.Volume.from_name("halo-runs", version=2)
PORT = 18150; URL = f"http://127.0.0.1:{PORT}"
MODELS = {
    "v5_2": dict(merged="/mnt/halo/merged/if_final_v5_2", shard="/mnt/halo/merged/if_final_v5_2/model-00001-of-00013.safetensors",
               sha="bf3af0290e9d9f7dd341d579bee5cf437c00acb0bf21b831343843cf9aacbbe9"),
    "v5_1": dict(merged="/mnt/halo/merged/if_final_v5_1", shard="/mnt/halo/merged/if_final_v5_1/model-00001-of-00013.safetensors",
               sha="5d69e9dd534a0f2711b5c397f82ecca7a9ba68adadf15b266c567523e5051310"),
    "v5": dict(merged="/mnt/halo/merged/if_final_v5", shard="/mnt/halo/merged/if_final_v5/model-00001-of-00013.safetensors",
               sha="53acb1f2210cfd036915ea88ed7000995eeb064ef538fdbc0e2941e6839dccd8"),
    "v4": dict(merged="/mnt/halo/merged/if_final_v4_smpo", shard="/mnt/halo/merged/if_final_v4_smpo/model-00001-of-00013.safetensors",
               sha="455f61f2dbda1d74ae248366109cd54212985c76eec2b1d448ce5d2adb269d35"),
    "stock": dict(merged=None, shard="/mnt/halo/models/Inkling-2-Mini/model-00001-of-00001.safetensors",
                  sha="65e60f51aa1284d4fb022584908c315270334d991828bb774af60584523539d1"),
}

def _vpy():
    return next(c for c in ["/usr/bin/python3", "/opt/venv/bin/python3", "/usr/local/bin/python3"]
                if os.path.exists(c) and subprocess.run([c, "-c", "import vllm"], capture_output=True).returncode == 0)

def _sha(path, out):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(16 << 20)
            if not b: break
            h.update(b)
    out["sha"] = h.hexdigest()

def _serve(model_dir):
    vpy = _vpy(); log = open("/tmp/vllm.log", "w")
    p = subprocess.Popen([vpy, "-m", "vllm.entrypoints.openai.api_server", "--model", model_dir, "--served-model-name", "Inkling-2-Mini",
                          "--host", "127.0.0.1", "--port", str(PORT), "--tensor-parallel-size", "1", "--language-model-only",
                          "--max-model-len", "20480", "--max-num-seqs", "256", "--gpu-memory-utilization", "0.90",
                          "--enable-prefix-caching", "--limit-mm-per-prompt", '{"image":0}'], stdout=log, stderr=subprocess.STDOUT)
    for _ in range(240):
        if p.poll() is not None: raise RuntimeError("vllm died:\n" + open("/tmp/vllm.log").read()[-3000:])
        try: urllib.request.urlopen(URL + "/v1/models", timeout=3); return p
        except Exception: time.sleep(10)
    p.terminate(); raise RuntimeError("vllm not up:\n" + open("/tmp/vllm.log").read()[-3000:])

def _call(body, tries=3):
    err = ""; t0 = time.time()
    for a in range(tries):
        try:
            r = urllib.request.Request(URL + "/v1/chat/completions", data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            j = json.loads(urllib.request.urlopen(r, timeout=3000).read())
            ch = j["choices"][0]
            return dict(raw=ch["message"].get("content") or "", finish=ch.get("finish_reason"), ctoks=j["usage"]["completion_tokens"],
                        ptoks=j["usage"]["prompt_tokens"], seconds=round(time.time() - t0, 1), attempts=a + 1)
        except Exception as e:
            err = f"{type(e).__name__}: {e}"; time.sleep(5)
    return dict(raw="", finish="error", ctoks=0, ptoks=0, seconds=round(time.time() - t0, 1), error=err[:300])

@app.function(image=img, gpu="H200", volumes={"/mnt/halo": vol}, cpu=8, memory=98304, timeout=5400)
def gen(model: str, shard: int, job_ids: list):
    t0 = time.time(); spec = MODELS[model]; vpy = _vpy(); sh = {}
    th = threading.Thread(target=_sha, args=(spec["shard"], sh)); th.start()
    if spec["merged"]:
        env = dict(os.environ, MERGED=spec["merged"], STOCK="/mnt/halo/models/Inkling-2-Mini", OUT="/tmp/model")
        b = subprocess.run([vpy, "/post/build_model_dir.py"], check=True, env=env, capture_output=True, text=True)
        mdir = "/tmp/model"; yield {"type": "build", "model": model, "shard": shard, "build_stdout": b.stdout[-600:], "build_s": round(time.time() - t0)}
    else: mdir = "/mnt/halo/models/Inkling-2-Mini"
    th.join()
    ok = sh.get("sha") == spec["sha"]
    yield {"type": "sha", "model": model, "shard": shard, "sha": sh.get("sha"), "expected": spec["sha"], "match": ok}
    if not ok: raise RuntimeError(f"SHA MISMATCH for {model}: {sh.get('sha')}")
    p = _serve(mdir); t_up = time.time()
    yield {"type": "up", "model": model, "shard": shard, "up_s": round(t_up - t0)}
    want = set(job_ids)
    jobs = [j for j in map(json.loads, open("/post/jobs.jsonl")) if j["job_id"] in want]
    jobs.sort(key=lambda j: -j["body"]["max_tokens"])
    buf = []; lock = threading.Lock(); done = [0]
    def one(j):
        r = _call(j["body"]); r.update(job_id=j["job_id"], bench=j["bench"], id=j["id"], seed=j["seed"], key=j["key"], model=model, shard=shard)
        with lock: buf.append(r); done[0] += 1
        return 0
    os.makedirs("/mnt/halo/tmp/v5_2_eval_v7_b2b4_ron", exist_ok=True)
    try:
        with cf.ThreadPoolExecutor(224) as ex:
            futs = [ex.submit(one, j) for j in jobs]
            last = time.time()
            while True:
                fin = all(f.done() for f in futs)
                if fin or len(buf) >= 60 or time.time() - last > 45:
                    with lock: out, buf[:] = list(buf), []
                    if out:
                        with open(f"/mnt/halo/tmp/v5_2_eval_v7_b2b4_ron/{model}_shard{shard}.jsonl", "a") as f:
                            for r in out: f.write(json.dumps(r) + "\n")
                        yield {"type": "rows", "model": model, "shard": shard, "rows": out, "done": done[0], "n": len(jobs), "t": round(time.time() - t_up)}
                    last = time.time()
                if fin: break
                time.sleep(2)
    finally:
        p.terminate()
        try: vol.commit()
        except Exception: pass
    yield {"type": "end", "model": model, "shard": shard, "wall_s": round(time.time() - t0), "gen_s": round(time.time() - t_up), "n": len(jobs)}

@app.local_entrypoint()
def main(confirm: str = "", jobs: str = "jobs/eval_v7_b2b4_ron_jobs.jsonl", plan: str = "v5_2:4,stock:4", outfmt: str = "raw/b2b4_ron_{model}_raw.jsonl"):
    if not os.environ.get("IMC_AEON_YES"): raise SystemExit("REFUSED: IMC_AEON_YES not set.")
    if confirm != "RUN": raise SystemExit("REFUSED: --confirm must be RUN")
    jp = os.path.join(HERE, jobs); assert os.path.abspath(jp) == os.path.abspath(JOBS_LOCAL), (jp, JOBS_LOCAL)
    alljobs = [json.loads(l) for l in open(jp)]
    t0 = time.time(); lock = threading.Lock(); fos = {}; metap = open(os.path.join(HERE, "modal_eval_meta.jsonl"), "a"); cnt = {}
    tasks = []
    for part in plan.split(","):
        m, n = part.split(":"); n = int(n)
        outp = os.path.join(HERE, outfmt.format(model=m))
        have = set()
        if os.path.exists(outp):
            for l in open(outp):
                try: r = json.loads(l)
                except Exception: continue
                if r.get("finish") != "error": have.add(r["job_id"])
        todo = [j for j in alljobs if j["job_id"] not in have]
        todo.sort(key=lambda j: -j["body"]["max_tokens"])
        print(f"[{m}] {len(have)} already saved, {len(todo)} to run over {n} shard(s) -> {outp}", flush=True)
        fos[m] = open(outp, "a"); cnt[m] = 0
        for s in range(n):
            ids = [j["job_id"] for j in todo[s::n]]
            if ids: tasks.append((m, s, ids))
    def consume(t):
        m, s, ids = t
        for msg in gen.remote_gen(m, s, ids):
            with lock:
                if msg["type"] == "rows":
                    fo = fos[m]
                    for r in msg["rows"]: fo.write(json.dumps(r, ensure_ascii=False) + "\n")
                    fo.flush(); os.fsync(fo.fileno()); cnt[m] += len(msg["rows"])
                    print(f"[{m}/{s}] {msg['done']}/{msg['n']} t={msg['t']}s saved={cnt[m]} wall={time.time()-t0:.0f}s", flush=True)
                    msg = {k: v for k, v in msg.items() if k != "rows"}
                else: print(f"[{m}/{s}] {json.dumps(msg)[:700]}", flush=True)
                metap.write(json.dumps(msg) + "\n"); metap.flush()
    with cf.ThreadPoolExecutor(len(tasks)) as ex: list(ex.map(consume, tasks))
    for m, fo in fos.items():
        fo.close(); outp = os.path.join(HERE, outfmt.format(model=m))
        h = hashlib.sha256(open(outp, "rb").read()).hexdigest()
        open(outp + ".sha256", "w").write(f"{h}  {os.path.basename(outp)}\n")
        print("SAVED", outp, cnt[m], "sha256", h, flush=True)
    print("local_wall_s", round(time.time() - t0), flush=True)
