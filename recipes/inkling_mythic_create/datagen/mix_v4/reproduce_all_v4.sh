#!/usr/bin/env bash
# Reproduce the HALO final_v4 mix end to end (deterministic). Nothing is uploaded or published.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; MV4="$(cd "$HERE/.." && pwd)"
PY="${EVAL_PY:-$MV4/venv_eval/bin/python}"
echo "[1/5] C1 rewrite + SFT cuts (base_v2fixed/) -- already produced by gen/fix_v2.py"
[ -f "$MV4/base_v2fixed/FIX_REPORT.json" ] || python3 "$MV4/gen/fix_v2.py"
echo "[2/5] assemble v3 short (verified math/physics/sim) -> v3_short/"
[ -f "$MV4/v3_short/BUILD_REPORT.json" ] || (cd /workspace/halo/mix_v3_mathphys && "$PY" "$MV4/gen/assemble_v4.py")
echo "[3/5] rebuild fresh holdouts -> eval_v4/ (+ gold sanity)"
[ -f "$MV4/eval_v4/EVAL_MANIFEST.json" ] || "$PY" "$MV4/gen/build_holdouts_v4.py"
echo "[4/5] build final mix -> final_v4/"
python3 "$HERE/build_mix_v4.py"
echo "[5/5] decontaminate both ways + quote"
"$PY" "$HERE/decon_v4.py"
python3 "$HERE/estimate_v4.py"
echo done
