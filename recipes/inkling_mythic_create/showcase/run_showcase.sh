#!/bin/bash
# run_showcase.sh [all|stock|ours|gallery|smoke]   HALO v4 head-to-head showcase, fully reproducible.
#   all     : wait for the running GB10 eval (pipeline.log "pipeline done"), run stock on be-stock, swap gb10-02 to be-ours, run ours,
#             stop be-ours (release gb10-02 to MODEL FORGE), build the gallery.  Resumable: finished items are skipped on re-run.
#   stock / ours : run one side against the serve that is currently up on $URL (no swapping).
#   gallery : rebuild side-by-side PNG/MP4/GIF + SHOWCASE_INDEX.md + manifest.json from results/.
#   smoke   : local harness self-test with orchestrator-written reference scripts (tests/gold/), no GPU, writes smoke_results/ + smoke_gallery/.
# Env: URL (default http://gb10-02.taild83ae3.ts.net:18200), SEEDS (42,43,44), CONC (12), WORKERS (3), MAXTOK (12288), FORCE=1 skips the eval wait,
#      RELEASE=0 keeps be-ours running at the end.  Decode: temperature 0.6, top_p 0.95, reasoning_effort 0.9, seed per run (same as the v4 eval).
set -uo pipefail
cd "$(dirname "$0")"; H=$(pwd); PY=${SHOWCASE_PY:-$H/venv_showcase/bin/python}; [ -x "$PY" ] || PY=$(command -v python3)
URL=${URL:-http://gb10-02.taild83ae3.ts.net:18200}; SEEDS=${SEEDS:-42,43,44}; CONC=${CONC:-12}; WORKERS=${WORKERS:-3}; MAXTOK=${MAXTOK:-12288}
S=spark@gb10-02.taild83ae3.ts.net; EVAL_LOG=/workspace/halo/recipe_final/eval/ab/pipeline.log; LOG=$H/showcase.log
log() { echo "$(date '+%F %T %Z') $*" | tee -a "$LOG"; }
rs() { for i in 1 2 3 4 5 6; do ssh -o BatchMode=yes -o ConnectTimeout=15 $S "$@" && return 0; sleep 10; done; return 1; }
up() { curl -s -m 10 "$URL/v1/models" | grep -q Inkling; }
side() {  # side TAG
  up || { log "REFUSE: no Inkling serve answering on $URL"; return 3; }
  log "run $1 on $URL seeds=$SEEDS conc=$CONC"
  $PY run_side_by_side.py --url "$URL" --tag "$1" --seeds "$SEEDS" --conc "$CONC" --workers "$WORKERS" --max-tokens "$MAXTOK" --temperature 0.6 --top-p 0.95 --effort 0.9 2>&1 | tee -a "$H/run_$1.log" | tail -1
  log "done $1"
}
serve_id() {  # record which weights are being served (sha256 prefix of the single safetensors file mounted at /model)
  rs "docker inspect $1 --format '{{json .HostConfig.Binds}}'; src=\$(docker inspect $1 --format '{{range .HostConfig.Binds}}{{.}} {{end}}' | tr ' ' '\n' | grep ':/model:' | cut -d: -f1); sha256sum \$src/model-00001-of-00001.safetensors | cut -c1-64" >> "$H/serve_identity_$1.txt" 2>&1
  log "serve identity $1: $(tail -1 "$H/serve_identity_$1.txt")"
}
case "${1:-all}" in
  smoke)
    $PY run_side_by_side.py --tag ours --gold tests/gold/ours --seeds 42 --results smoke_results --workers "$WORKERS"
    $PY run_side_by_side.py --tag stock --gold tests/gold/stock --seeds 42 --results smoke_results --workers "$WORKERS"
    $PY build_contrast_gallery.py --results smoke_results --out smoke_gallery ;;
  stock) side stock ;;
  ours) side ours ;;
  gallery) $PY build_contrast_gallery.py --results results --out gallery ;;
  all)
    if [ -z "${FORCE:-}" ]; then
      log "waiting for the GB10 eval to finish (\"pipeline done\" after the stock stage in $EVAL_LOG)"
      until awk '/stock stage start/{s=1} s && /pipeline done/{f=1} END{exit !f}' "$EVAL_LOG"; do sleep 120; done
      log "GB10 eval finished"
    fi
    if ! [ -f results/stock/summary.json ] || [ -n "${RERUN_STOCK:-}" ] || [ "$(find results/stock -name record.json | wc -l)" -lt "$(( $(wc -l < prompts.jsonl) * $(echo $SEEDS | tr ',' '\n' | wc -l) ))" ]; then
      serve_id be-stock; side stock || exit 3
    fi
    log "swap gb10-02: stop be-stock, start be-ours"
    rs 'docker stop -t 30 be-stock' >> "$LOG" 2>&1; sleep 20
    avail=$(rs "awk '/MemAvailable/{print int(\$2/1048576)}' /proc/meminfo"); log "gb10-02 MemAvailable ${avail}GiB"
    [ "${avail:-0}" -lt 85 ] && { log "REFUSE start be-ours: MemAvailable ${avail} < 85 GiB"; exit 3; }
    rs 'docker start be-ours; [ -x ~/build_eval/wd_be-ours.sh ] && (nohup ~/build_eval/wd_be-ours.sh >/dev/null 2>&1 &); true' >> "$LOG" 2>&1
    for i in $(seq 1 90); do up && break; sleep 20; done
    up || { log "be-ours did not come up"; exit 3; }
    serve_id be-ours; side ours || exit 3
    if [ "${RELEASE:-1}" = 1 ]; then rs 'docker stop -t 30 be-ours' >> "$LOG" 2>&1; log "released gb10-02 (be-ours stopped) -> tell MODEL FORGE"; fi
    $PY build_contrast_gallery.py --results results --out gallery | tee -a "$LOG" | tail -3
    log "SHOWCASE DONE: gallery/SHOWCASE_INDEX.md" ;;
  *) echo "usage: $0 [all|stock|ours|gallery|smoke]"; exit 2 ;;
esac
