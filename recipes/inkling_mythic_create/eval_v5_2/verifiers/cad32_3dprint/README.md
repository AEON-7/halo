Local-only CAD32 test: 32 novel 3D-printable CadQuery parts, Ours vs Stock, seeds 601/602, effort 0.9, cap 8192.
parts_def.py (prompts + gold + probes) -> prompts.jsonl, gold/; decon.py -> DECON.json (0 shared 8/13-grams vs 64,676 Data-v4 rows);
cad_lib.py + run_cad32.py = pre-committed verifier (PRECOMMIT_SHA256, hashed before Modal launch); results_gold (32/32 PASS), results_neg (12/12 mutants FAIL);
modal_cad32.py -> cad32_{ours,stock}.json + SHA256SUMS; import_modal_out.py -> results/; table.py -> CAD32_TABLE.md / cad32_table.json; build_cards.py -> cards/.
Note: after scoring, table.py relabelled 3 stock trials from "no-code-block" to "8k-cap-cut-mid-answer" (finish=length); this is a label only, verdicts unchanged.
