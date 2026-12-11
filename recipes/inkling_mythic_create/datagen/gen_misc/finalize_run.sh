#!/bin/bash
cd ~/halo_fin
echo "=== code exec verify ==="
python3 code_exec_finalize.py code_candidates.jsonl code_execpass.jsonl
echo "=== judge code ==="
python3 judge_quality.py code_execpass.jsonl code_final.jsonl 4
echo "=== judge law_business ==="
python3 judge_quality.py law_business_candidates.jsonl law_business_final.jsonl 4
echo "=== judge cyber ==="
python3 judge_quality.py cyber_candidates.jsonl cyber_final.jsonl 4
echo FINALIZE_DONE
