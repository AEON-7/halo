"""Snapshot manifest for ds_core_gen rows: counts, token stats, id uniqueness, 13-gram decon vs eval copies, sha256. Writes MANIFEST.json (read-only on rows)."""
import json, glob, os, hashlib, collections, subprocess, sys
H = "/workspace/halo/ds_core_gen"; man = {"files": {}, "families": {}}; ids = collections.Counter(); users = collections.Counter()
for p in sorted(glob.glob(H + "/rows/*.jsonl")):
    n = 0; tok = 0; mx = 0; sc = collections.Counter(); sub = collections.Counter(); h = hashlib.sha256()
    for l in open(p, "rb"):
        h.update(l); r = json.loads(l); n += 1; tok += r["est_tokens"]; mx = max(mx, r["est_tokens"]); sc[r["judge_score"]] += 1; sub[r["subdomain"]] += 1; ids[r["id"]] += 1; users[hashlib.sha1(r["messages"][0]["content"].encode()).hexdigest()] += 1
    fam = os.path.basename(p)[:-6]
    man["files"][os.path.basename(p)] = {"rows": n, "est_tokens_total": tok, "est_tokens_max": mx, "sha256": h.hexdigest(), "bytes": os.path.getsize(p), "judge_scores": dict(sc), "subdomains": dict(sub)}
man["total_rows"] = sum(v["rows"] for v in man["files"].values()); man["dup_ids"] = sum(1 for v in ids.values() if v > 1); man["dup_user_prompts"] = sum(1 for v in users.values() if v > 1)
out = subprocess.run([sys.executable, H + "/decon.py"] + sorted(glob.glob(H + "/rows/*.jsonl")), capture_output=True, text=True).stdout.strip().splitlines()[-1]
man["decon_13gram"] = json.loads(out); man["time"] = __import__("time").strftime("%Y-%m-%d %H:%M:%S %Z")
json.dump(man, open(H + "/MANIFEST.json", "w"), indent=1); print(json.dumps({k: man[k] for k in ("total_rows", "dup_ids", "dup_user_prompts", "decon_13gram")}))
