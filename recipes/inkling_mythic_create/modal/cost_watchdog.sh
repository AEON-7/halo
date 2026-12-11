#!/bin/bash
# Box-side budget guard. Polls Modal metered cost; stops ALL running imc-* apps before the hard limit.
set -uo pipefail
MODAL=/workspace/halo/modal_gen/mvenv/bin/modal
STOP=${STOP:-138}
LOG=/workspace/halo/recipe_final/modal/watchdog.log
echo "WATCHDOG_START $(date '+%F %T %Z') stop=\$$STOP (all imc-* apps)" >> "$LOG"
while true; do
  M=$(timeout 60 $MODAL billing summary 2>/dev/null | awk '/Metered Cost:/{gsub(/[^0-9.]/,"",$3); print $3}')
  if [ -z "$M" ]; then echo "$(date '+%F %T') READ_FAIL" >> "$LOG"; sleep 240; continue; fi
  echo "$(date '+%F %T') metered=\$$M" >> "$LOG"
  if awk -v m="$M" -v s="$STOP" 'BEGIN{exit !(m+0>=s+0)}'; then
    echo "$(date '+%F %T') OVER_LIMIT metered=\$$M >= \$$STOP -> STOPPING all running imc-* apps" >> "$LOG"
    for A in $(timeout 60 $MODAL app list 2>/dev/null | awk '/imc-/ && /deployed|ephemeral|running/{print $1}'); do
      timeout 120 $MODAL app stop "$A" >> "$LOG" 2>&1; echo "stopped $A" >> "$LOG"
    done
    echo "$(date '+%F %T') STOP_ISSUED exit" >> "$LOG"; exit 0
  fi
  sleep 240
done
