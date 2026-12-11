import json
import os
STOCK = os.environ.get("STOCK", "/mnt/halo/models/Inkling-2-Mini")
MERGED = os.environ.get("MERGED", "/mnt/halo/merged/if31_final_v2")
OUT = os.environ.get("OUT", "/tmp/model")
def build_model_dir():
    from pathlib import Path
    import torch
    from safetensors import safe_open
    from safetensors.torch import save_file
    out = Path(OUT); out.mkdir(parents=True, exist_ok=True)
    for f in Path(STOCK).iterdir():
        if f.name.startswith(".") or f.name in ("model-00001-of-00001.safetensors", "mtp.safetensors.skip"):
            continue
        d = out / f.name
        if not d.exists():
            d.symlink_to(f)
    idx = json.load(open(MERGED + "/model.safetensors.index.json"))["weight_map"]
    ATT = ("wq_du", "wk_dv", "wv_dv", "wo_ud", "wr_du")
    keys = [k for k in idx if k.startswith("model.llm.layers.") and k.endswith(".weight") and k.split(".")[-2] in ATT and ".attn." in k]
    assert len(keys) == 24 * 5, len(keys)
    ov = {}
    by_shard = {}
    for k in keys:
        by_shard.setdefault(idx[k], []).append(k)
    for sh, ks in by_shard.items():
        with safe_open(MERGED + "/" + sh, "pt") as f:
            for k in ks:
                ov[k] = f.get_tensor(k)
    sd = {}; rep = 0; deltas = []
    with safe_open(STOCK + "/model-00001-of-00001.safetensors", "pt") as fs:
        meta = fs.metadata()
        for k in fs.keys():
            t = fs.get_tensor(k)
            if k in ov:
                assert ov[k].dtype == t.dtype and ov[k].shape == t.shape, (k, ov[k].dtype, t.dtype, ov[k].shape, t.shape)
                deltas.append(((ov[k].float() - t.float()).norm() / t.float().norm()).item())
                t = ov[k]; rep += 1
            sd[k] = t
    assert rep == len(ov) == 120, (rep, len(ov))
    save_file(sd, str(out / "model-00001-of-00001.safetensors"), metadata=meta)
    info = {"overlay_tensors": rep, "stock_tensors": len(sd), "rel_delta_norm_mean": sum(deltas) / len(deltas), "rel_delta_norm_max": max(deltas), "rel_delta_norm_min": min(deltas)}
    print("BUILD", json.dumps(info), flush=True)
    return info

if __name__ == "__main__":
    build_model_dir()
