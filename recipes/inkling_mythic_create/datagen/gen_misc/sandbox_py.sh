#!/usr/bin/env bash
# Run a Python program in an isolated sandbox: no network, read-only system, tmpfs scratch, rlimits.
# usage: sandbox_py.sh /abs/path/prog.py
set -u
PROG="$1"
VENV=/workspace/halo/gen/venv_exec
args=(--ro-bind /usr /usr --proc /proc --dev /dev --tmpfs /tmp --tmpfs /run
      --ro-bind "$VENV" "$VENV" --ro-bind "$PROG" /w/prog.py
      --setenv HOME /tmp --setenv PATH /usr/bin:/bin --chdir /w
      --unshare-all --die-with-parent --new-session)
for l in /lib /lib64 /bin /sbin /etc; do
  [ -e "$l" ] && args+=(--ro-bind "$l" "$l")
done
exec timeout 45 bwrap "${args[@]}" bash -c 'ulimit -v 2000000; ulimit -t 25; ulimit -f 200000; exec '"$VENV"'/bin/python -I /w/prog.py'
