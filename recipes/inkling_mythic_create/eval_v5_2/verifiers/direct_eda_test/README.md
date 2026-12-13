# Direct-mode (reasoning_effort=none) CAD / PCB / SPICE test, local-only
- Modal H200 x2 (ours, stock), 10 prompts x seeds 401-405, T 0.6, top_p 0.95, max_tokens 4096, `chat_template_kwargs.reasoning_effort=0.0` (renders as "Thinking effort level: 0", identical to "none" and to the Data-v4 training rows).
- Raw: `direct_eda_ours.json`, `direct_eda_stock.json` (`SHA256SUMS`). Scoring: `import_modal_out.py` then `venv_showcase/bin/python run_side_by_side.py --tag {ours,stock} --seeds 401,402,403,404,405 --workers 4`; per-run records under `results/`.
- Verifier sanity: gold scripts pass 9/9 (`results_gold/`; `cad_bracket` has no gold script).
- Tables: `DIRECT_TABLE.md` (per prompt), `DIRECT_VS_HIGH.md` (direct vs effort 0.9). Cards: `cards/D1_tf_pulley_s401.png`, `cards/D2_tf_pulley_s405.png` (`build_direct_cards.py`).
