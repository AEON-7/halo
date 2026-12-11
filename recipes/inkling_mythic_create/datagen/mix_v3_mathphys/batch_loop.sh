#!/bin/sh
# Re-assemble deliverables every 90 min so a usable batch always exists even if the session is interrupted.
cd /workspace/halo/mix_v3_mathphys
while true; do
  echo "[$(date)] assemble start" >> logs/batch_loop.log
  timeout 2400 venv/bin/python gen/assemble.py > logs/assemble_last.log 2>&1 && cp final/BUILD_REPORT.json "logs/BUILD_REPORT.$(date +%m%d_%H%M).json"
  echo "[$(date)] assemble done rc=$?" >> logs/batch_loop.log
  if ! pgrep -f "gen/run_(sim|math|phys).py" >/dev/null; then echo "[$(date)] all workers finished; final assemble done" >> logs/batch_loop.log; break; fi
  sleep 5400
done
