"""modal_h200_gen.py -- HALO v4 head-to-head generation on Modal H200 (vLLM v0.35.0, same image/flags as ../modal/modal_check_v4.py).
  gen_ours : Inkling-Mythic-Create main (= /mnt/halo/merged/if_final_v4_smpo overlaid on stock attn tensors via build_model_dir.py)
             -> 30 showcase prompts x seeds 42,43,44 (temp .6 top_p .95 effort .9 max 12288)  +  437 eval_v4 holdouts (seed 1000, max 8192, effort .9)
  gen_stock: thinkingmachines/Inkling-2-Mini (/mnt/halo/models/Inkling-2-Mini) -> same 90 showcase runs.
Only generation happens on Modal; all code execution / verification / rendering is done locally on the box.
  modal run modal_h200_gen.py                 (results are also backed up on volume halo-runs:/tmp/showcase_v4_gen/)"""
import os, subprocess, time, json, hashlib, threading, urllib.request, concurrent.futures as cf, modal
HERE = os.path.dirname(os.path.abspath(__file__))
# eval_v4 holdouts: the staged recipe's eval/ folder next to this one (byte-identical to the files used in the run); override with EVAL_V4_DIR
EV = os.environ.get("EVAL_V4_DIR", os.path.join(HERE, "..", "eval"))
SETS = ["mol_rdkit_v4", "mol_dock_v4", "mol_kinetics_v4", "mol_render_v4", "mol_md_v4", "build_sim_v4", "code_x_v4"]
img = (modal.Image.from_registry("vllm/vllm-openai:v0.35.0-x86_64", add_python="3.12").entrypoint([])
       .env({"HF_HUB_OFFLINE": "1", "PYTHONUNBUFFERED": "1"})
       .add_local_file(os.path.join(HERE, "build_model_dir.py"), "/post/build_model_dir.py", copy=True)
       .add_local_file(os.path.join(HERE, "prompts.jsonl"), "/post/prompts.jsonl", copy=True))
for s in SETS: img = img.add_local_file(f"{EV}/{s}.jsonl", f"/post/eval/{s}.jsonl", copy=True)
app = modal.App("imc-showcase-h200")
vol = modal.Volume.from_name("halo-runs", version=2)
PORT = 18142; URL = f"http://127.0.0.1:{PORT}"

def _vpy():
    return next(c for c in ["/usr/bin/python3", "/opt/venv/bin/python3", "/usr/local/bin/python3"]
                if os.path.exists(c) and subprocess.run([c, "-c", "import vllm"], capture_output=True).returncode == 0)

def _sha(path, out, key):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(16 << 20)
            if not b: break
            h.update(b)
    out[key] = h.hexdigest()

def _serve(model_dir):
    vpy = _vpy(); log = open("/tmp/vllm.log", "w")
    p = subprocess.Popen([vpy, "-m", "vllm.entrypoints.openai.api_server", "--model", model_dir, "--served-model-name", "Inkling-2-Mini",
                          "--host", "127.0.0.1", "--port", str(PORT), "--tensor-parallel-size", "1", "--language-model-only",
                          "--max-model-len", "16384", "--max-num-seqs", "160", "--gpu-memory-utilization", "0.88",
                          "--limit-mm-per-prompt", '{"image":0}'], stdout=log, stderr=subprocess.STDOUT)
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
                        seconds=round(time.time() - t0, 1), attempts=a + 1)
        except Exception as e:
            err = f"{type(e).__name__}: {e}"; time.sleep(5)
    return dict(raw="", finish="error", ctoks=0, seconds=round(time.time() - t0, 1), error=err[:300])

def _body(prompt, seed, max_tokens):
    return dict(model="Inkling-2-Mini", messages=[{"role": "user", "content": prompt}], max_tokens=max_tokens, temperature=0.6, top_p=0.95,
                seed=seed, skip_special_tokens=False, chat_template_kwargs={"reasoning_effort": 0.9})

def _run(tag, with_eval):
    jobs = []
    items = [json.loads(l) for l in open("/post/prompts.jsonl")]
    for it in items:
        for s in (42, 43, 44):
            jobs.append(("showcase", dict(id=it["id"], seed=s), _body(it["prompt"], s, 12288)))
    if with_eval:
        for st in SETS:
            for l in open(f"/post/eval/{st}.jsonl"):
                if l.strip():
                    it = json.loads(l); jobs.append(("eval", dict(id=it["id"], set=st, family=it["family"], seed=1000), _body(it["prompt"], 1000, 8192)))
    print(f"[{tag}] {len(jobs)} jobs", flush=True)
    t0 = time.time(); done = [0]
    def one(j):
        kind, meta, body = j; r = _call(body); r.update(meta); r["kind"] = kind; done[0] += 1
        if done[0] % 25 == 0: print(f"[{tag}] {done[0]}/{len(jobs)} {time.time()-t0:.0f}s", flush=True)
        return r
    with cf.ThreadPoolExecutor(150) as ex: res = list(ex.map(one, jobs))
    print(f"[{tag}] gen done {time.time()-t0:.0f}s errors={sum(r['finish']=='error' for r in res)}", flush=True)
    return res

def _save(tag, payload):
    os.makedirs("/mnt/halo/tmp/showcase_v4_gen", exist_ok=True)
    json.dump(payload, open(f"/mnt/halo/tmp/showcase_v4_gen/{tag}.json", "w")); vol.commit()

@app.function(image=img, gpu="H200", volumes={"/mnt/halo": vol}, cpu=8, memory=98304, timeout=int(1.5 * 3600))
def gen_ours():
    t0 = time.time(); shas = {}
    vpy = _vpy()
    env = dict(os.environ, MERGED="/mnt/halo/merged/if_final_v4_smpo", STOCK="/mnt/halo/models/Inkling-2-Mini", OUT="/tmp/model")
    subprocess.run([vpy, "/post/build_model_dir.py"], check=True, env=env)
    th = threading.Thread(target=_sha, args=("/mnt/halo/merged/if_final_v4_smpo/model-00001-of-00013.safetensors", shas, "merged_shard1")); th.start()
    p = _serve("/tmp/model")
    try: res = _run("ours", True)
    finally: p.terminate()
    th.join()
    out = dict(tag="ours", shas=shas, wall=round(time.time() - t0), results=res); _save("ours", out); return out

@app.function(image=img, gpu="H200", volumes={"/mnt/halo": vol}, cpu=8, memory=98304, timeout=int(1.5 * 3600))
def gen_stock():
    t0 = time.time(); shas = {}
    th = threading.Thread(target=_sha, args=("/mnt/halo/models/Inkling-2-Mini/model-00001-of-00001.safetensors", shas, "stock_shard")); th.start()
    p = _serve("/mnt/halo/models/Inkling-2-Mini")
    try: res = _run("stock", False)
    finally: p.terminate()
    th.join()
    out = dict(tag="stock", shas=shas, wall=round(time.time() - t0), results=res); _save("stock", out); return out

@app.local_entrypoint()
def main():
    t0 = time.time()
    fo, fs = gen_ours.spawn(), gen_stock.spawn()
    for tag, f in (("stock", fs), ("ours", fo)):
        out = f.get()
        json.dump(out, open(os.path.join(HERE, "modal_out", f"{tag}.json"), "w"))
        print(tag, "saved", len(out["results"]), "wall", out["wall"], "shas", out["shas"], flush=True)
    print("TOTAL local wall", round(time.time() - t0), flush=True)
