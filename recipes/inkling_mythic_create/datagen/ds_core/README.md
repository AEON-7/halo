# ds_core_gen (HALO Inkling-Mythic-Create): DeepSeek V4.1 Flash core-family generator
Generator: deepseek/deepseek-v4.1-flash via OpenRouter (Baidu, fallback Wafer), MIT. Judge: box proxy 127.0.0.1:18087 (DeepSeek, Gemma-calibrated), family rubrics, keep score>=4.
Run:   OPENROUTER_API_KEY in env -> `nohup python3 dsgen.py --start-conc 96 --max-conc 128 --threads 220 --stop 72.8 --tag ds1 > logs/mainN.log 2>&1 &` (resumable: counts and dedupe reload from rows/)
Stop:  `touch STOP` (graceful) or `pkill -TERM -f "dsgen.py --start-conc"`. Auto-stops at usage_daily >= $72.8, disk free < 1.5 GB, or per-family target.
Status: tail logs/main*.log ; state/stats.json ; `python3 finalize.py` -> MANIFEST.json (counts, sha256, 13-gram decon vs PHYBench public questions, dup checks).
Rows: rows/<FAM>.jsonl = fits the 8k phase-1 window (est tokens<=7000); rows/<FAM>_long.jsonl = 7000-13500 est tokens (phase-2 16k); rows/<FAM>_xl.jsonl = >13500 est tokens (excluded from 16k, truncate or drop).
Families: PYA python advanced+secure, PYB naive-vs-best, GO, JS, TS (node type-stripping), RS (rustc), TC tool-call JSON (single/multi/clarify), TCA agentic multi-turn tool use with simulated results (long),
 CY detection regex (defensive), CYR vulnerable-code review+fix (tests fail on vuln, pass on fix), CYH hardening / IR runbooks / detection rules (defensive), PH physics derivations with independent numeric check.
Row tags: generator, provider, family, subdomain, judge_score, est_tokens, phase, verified_by, license, batch.
Dedupe: task shingles vs GB10 chunk tasks and own tasks (>=40% 4-gram overlap = dup); exact prompt-hash id dedupe. Sandboxes: bwrap/ulimit (py, go, rust), node --permission (js, ts).
