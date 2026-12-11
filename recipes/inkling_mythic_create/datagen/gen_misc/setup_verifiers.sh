#!/bin/bash
echo "=== docker --network none sanity ==="
docker run --rm --network none python:3.12-slim python -c "print(42*2)"
echo "=== bg pulls started ==="
nohup bash -c '
docker pull kicad/kicad:9.0 > ~/pull_kicad.log 2>&1
docker pull openscad/openscad:latest > ~/pull_openscad.log 2>&1
docker pull hepoluca/ngspice:latest > ~/pull_ngspice.log 2>&1
echo ALL_PULLS_DONE >> ~/pull_status.log
' > /dev/null 2>&1 &
echo "pulls_pid $!"
