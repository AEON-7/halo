"""Verify merged/if_final_v4 on the halo-runs volume and upload it to a PRIVATE HF repo (round-trip verified).

CPU only. Uses the Modal secret `halo-hf` (HF_TOKEN). Never prints the token. Repo is created PRIVATE and never flipped.
  modal run modal_upload_v4.py --step verify
  modal run modal_upload_v4.py --step upload --repo AEON-7/Inkling-Mythic-Create
"""
import hashlib
import json
import os
import modal

SRC = os.environ.get("UPLOAD_SRC", "/mnt/halo/merged/if_final_v4")
HERE = os.path.dirname(os.path.abspath(__file__))
image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install("huggingface_hub>=0.25.0", "safetensors>=0.4.0")
    .add_local_file(os.path.join(HERE, "MODEL_CARD.md"), "/root/MODEL_CARD.md", copy=True)
)
app = modal.App("imc-if-upload")
vol = modal.Volume.from_name("halo-runs", create_if_missing=False, version=2)
secret = modal.Secret.from_name("halo-hf")


def _sha(path, buf=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(buf), b""):
            h.update(b)
    return h.hexdigest()


@app.function(image=image, volumes={"/mnt/halo": vol}, cpu=4, memory=16384, timeout=3600)
def verify():
    files = sorted(f for f in os.listdir(SRC) if os.path.isfile(os.path.join(SRC, f)))
    idx = json.load(open(os.path.join(SRC, "model.safetensors.index.json")))
    shards = sorted(set(idx["weight_map"].values()))
    sizes = {f: os.path.getsize(os.path.join(SRC, f)) for f in files}
    shard_total = sum(sizes[s] for s in shards)
    need = ["config.json", "generation_config.json", "tokenizer.json", "tokenizer_config.json",
            "chat_template.jinja", "hf_quant_config.json", "model.safetensors.index.json"]
    shas = {f: _sha(os.path.join(SRC, f)) for f in files}
    report = {
        "files": files,
        "num_shards_present": sum(1 for f in files if f.startswith("model-") and f.endswith(".safetensors")),
        "num_shards_in_index": len(shards),
        "all_index_shards_present": all(s in files for s in shards),
        "index_total_size": idx["metadata"]["total_size"],
        "sum_shard_bytes": shard_total,
        "size_matches_index": idx["metadata"]["total_size"] == shard_total,
        "missing_required": [f for f in need if f not in files],
        "num_tensors": len(idx["weight_map"]),
        "sha256": shas,
        "sizes": sizes,
    }
    return report


@app.function(image=image, volumes={"/mnt/halo": vol}, secrets=[secret], cpu=4, memory=16384, timeout=4 * 3600)
def upload(repo: str, src: str = "", tag_sft: bool = False):
    global SRC
    if src:
        SRC = src
    from huggingface_hub import HfApi, hf_hub_download
    api = HfApi(token=os.environ["HF_TOKEN"])
    # local shas first (authoritative)
    local_files = sorted(f for f in os.listdir(SRC) if os.path.isfile(os.path.join(SRC, f)))
    local_sha = {f: _sha(os.path.join(SRC, f)) for f in local_files}
    # create PRIVATE repo (idempotent)
    api.create_repo(repo_id=repo, repo_type="model", private=True, exist_ok=True)
    sft_sha = None
    if tag_sft:  # preserve the current main (SFT merge) as branch + tag before overwriting main
        sft_sha = api.repo_info(repo_id=repo, repo_type="model").sha
        api.create_branch(repo_id=repo, branch="sft-v4", revision=sft_sha, exist_ok=True)
        api.create_tag(repo_id=repo, tag="sft-v4", revision=sft_sha, exist_ok=True)
    info = api.repo_info(repo_id=repo, repo_type="model")
    created_private = bool(info.private)
    # upload everything except the stock merge README (we publish our own model card as README.md)
    api.upload_folder(repo_id=repo, repo_type="model", folder_path=SRC,
                      ignore_patterns=["README.md", ".cache*", "original_adapter_config*"],
                      commit_message="merge " + os.path.basename(SRC))
    api.upload_file(path_or_fileobj="/root/MODEL_CARD.md", path_in_repo="README.md", repo_id=repo,
                    repo_type="model", commit_message="Add Apache-2.0 model card")
    # round-trip: download each uploaded file and compare sha to the local volume copy
    uploaded = [f for f in local_files if f != "README.md"
                and not f.startswith("original_adapter_config") and not f.startswith(".cache")]
    mism = []
    for f in uploaded:
        p = hf_hub_download(repo_id=repo, repo_type="model", filename=f, token=os.environ["HF_TOKEN"])
        if _sha(p) != local_sha[f]:
            mism.append(f)
        os.remove(p)
    info2 = api.repo_info(repo_id=repo, repo_type="model")
    return {"repo": repo, "created_private": created_private, "still_private": bool(info2.private),
            "n_uploaded": len(uploaded), "sft_sha": sft_sha, "main_sha": info2.sha, "roundtrip_mismatches": mism,
            "url": "https://huggingface.co/" + repo}


@app.local_entrypoint()
def main(step: str = "verify", repo: str = "AEON-7/Inkling-Mythic-Create", src: str = "", tag_sft: bool = False):
    if step == "verify":
        print(json.dumps(verify.remote(), indent=1))
    elif step == "upload":
        print(json.dumps(upload.remote(repo, src, tag_sft), indent=1))
    else:
        raise SystemExit("--step verify|upload [--repo AEON-7/Inkling-Mythic-Create]")
