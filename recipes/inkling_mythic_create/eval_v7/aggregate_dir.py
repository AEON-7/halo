#!/usr/bin/env python3
"""aggregate_dir.py [OUT]: run the FROZEN src/aggregate.py on OUT/results/scores_stock.jsonl + scores_v5_2.jsonl and write OUT/summary.json.
With no argument it re-aggregates the measured scores shipped in results/ into summary.rerun.json (identical to summary.json)."""
import os, sys, shutil, tempfile, subprocess
H = os.path.dirname(os.path.abspath(__file__)); res = os.path.join(os.path.abspath(sys.argv[1]), "results") if len(sys.argv) > 1 else os.path.join(H, "results")
t = tempfile.mkdtemp(); os.symlink(os.path.join(H, "src"), os.path.join(t, "src")); os.symlink(os.path.join(H, "prompts_190.jsonl"), os.path.join(t, "prompts_190.jsonl")); os.symlink(res, os.path.join(t, "results"))
subprocess.run([sys.executable, os.path.join(t, "src", "aggregate.py")], check=True)
dst = os.path.join(os.path.dirname(res), "summary.json") if len(sys.argv) > 1 else os.path.join(H, "summary.rerun.json")
shutil.move(os.path.join(t, "summary.json"), dst); shutil.rmtree(t); print("summary ->", dst)
