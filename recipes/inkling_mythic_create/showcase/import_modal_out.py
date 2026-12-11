#!/usr/bin/env python3
"""import_modal_out.py [MODAL_OUT_DIR]   (default: ./modal_out)
Seeds results/<tag>/<id>/s<seed>/response.json (+ request.json) from the raw Modal H200 generations
modal_out/{ours,stock}.json, so the showcase can be re-executed, verified, rendered and ranked WITHOUT a GPU:
    python import_modal_out.py
    python run_side_by_side.py --tag stock --results results
    python run_side_by_side.py --tag ours  --results results
    python build_contrast_gallery.py --results results --out gallery
run_side_by_side.py reuses an existing response.json instead of calling an endpoint, so nothing is regenerated.
The raw files are not stored in git (multi-MB); get them from the HF eval repo (see MEDIA_FOR_HF in the staging folder)
and check them against modal_out/SHA256SUMS first. Existing response.json files are never overwritten."""
import hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "modal_out")
items = {json.loads(l)["id"]: json.loads(l) for l in open(os.path.join(HERE, "prompts.jsonl"))}
pins = {}
sp = os.path.join(HERE, "modal_out", "SHA256SUMS")
if os.path.exists(sp):
    for l in open(sp):
        h, f = l.split(); pins[f] = h
for tag in ("stock", "ours"):
    p = os.path.join(src, f"{tag}.json")
    h = hashlib.sha256(open(p, "rb").read()).hexdigest()
    if f"{tag}.json" in pins and pins[f"{tag}.json"] != h:
        sys.exit(f"SHA256 mismatch for {p}: {h} != pinned {pins[f'{tag}.json']}")
    d = json.load(open(p)); n = w = 0
    for r in d["results"]:
        if r.get("kind") != "showcase": continue
        it = items[r["id"]]; dd = os.path.join(HERE, "results", tag, r["id"], f"s{r['seed']}"); os.makedirs(dd, exist_ok=True)
        rp = os.path.join(dd, "response.json")
        if os.path.exists(rp): continue
        rec = {k: r[k] for k in ("raw", "finish", "ctoks", "seconds", "attempts") if k in r}
        json.dump(rec, open(rp, "w"), indent=1)
        body = dict(model="Inkling-2-Mini", messages=[{"role": "user", "content": it["prompt"]}], max_tokens=12288, temperature=0.6, top_p=0.95,
                    seed=r["seed"], skip_special_tokens=False, chat_template_kwargs={"reasoning_effort": 0.9})
        json.dump(dict(url="modal-h200-vllm-v0.35.0", body=body), open(os.path.join(dd, "request.json"), "w"), indent=1)
        w += 1; n += 1
    print(f"{tag}: sha256 {h[:16]} ok, {w} showcase responses written ({sum(1 for r in d['results'] if r.get('kind') == 'showcase')} in file)")
