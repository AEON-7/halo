#!/bin/bash
# run_selftest.sh SUFFIX : scores both fixture files with the frozen scorer into selftest/results (eval v7 FINAL, B1-B5)
set -e
cd /workspace/halo/eval_v7_final_b1b5
PWPY=/workspace/halo/final_pack/pathfinder_5cat/pwvenv/bin/python
S=$1
$PWPY src/score.py --raw selftest/fixtures_valid.jsonl --tag valid$S --rdir selftest/results --procs-html 5
$PWPY src/score.py --raw selftest/fixtures_broken.jsonl --tag broken$S --rdir selftest/results --procs-html 5
python3 selftest/check_selftest.py $S
