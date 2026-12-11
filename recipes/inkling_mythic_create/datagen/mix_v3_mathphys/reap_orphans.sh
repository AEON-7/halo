#!/bin/sh
# Kill orphaned sandbox sims: "venv/bin/python sim.py" whose parent is PID 1 (its timeout wrapper was SIGKILLed by
# subprocess.run's own timeout, which fires first in run_sim.py). Live sims always have their timeout wrapper as parent.
while true; do
  ps -eo pid=,ppid=,args= | awk '$2==1 && $3 ~ /mix_v3_mathphys\/venv\/bin\/python$/ && $4=="sim.py" && NF==4 {print $1}' | while read p; do
    kill -9 "$p" 2>/dev/null && echo "$(date '+%F %T') reaped $p"
  done
  sleep 20
done
