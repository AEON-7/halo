#!/bin/bash
cd ~/halo_fin
echo "=== code_adv exec verify (codeverify image) ==="
python3 code_exec_finalize.py code_adv_candidates.jsonl code_adv_exec.jsonl codeverify:latest
echo "=== judge code_adv ==="
python3 judge_quality.py code_adv_exec.jsonl code_adv_final.jsonl 4
echo "=== openscad render+trimesh verify ==="
python3 openscad_verify.py openscad_candidates.jsonl openscad_ver.jsonl
echo "=== judge openscad ==="
python3 judge_quality.py openscad_ver.jsonl openscad_final.jsonl 4
echo "=== judge spice (ngspice-verified) ==="
python3 judge_quality.py spice_candidates.jsonl spice_final.jsonl 4
echo "=== judge law_business2 ==="
python3 judge_quality.py law_business2_candidates.jsonl law_business2_final.jsonl 4
echo "=== combine + judge law_tax v2 (singles + pairs) ==="
cat law_tax_singles_v2.jsonl law_tax_pairs_v1.jsonl > law_tax_v2_all.jsonl
python3 judge_quality.py law_tax_v2_all.jsonl law_tax_v2_final.jsonl 4
echo FINALIZE2_DONE
