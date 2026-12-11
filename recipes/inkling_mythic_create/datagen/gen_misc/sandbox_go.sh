#!/usr/bin/env bash
# Compile+run a single-file Go program offline in a sandbox (no net, tmpfs scratch).
set -u
PROG="$1"
GOROOT_DIR=/workspace/halo/mm/envs/tools/go
GO=/workspace/halo/mm/envs/tools/bin/go
args=(--ro-bind /usr /usr --proc /proc --dev /dev --tmpfs /tmp --tmpfs /run
      --ro-bind /workspace/halo/mm/envs/tools /workspace/halo/mm/envs/tools
      --ro-bind "$PROG" /w/main.go
      --setenv HOME /tmp --setenv PATH /workspace/halo/mm/envs/tools/bin:/usr/bin:/bin
      --setenv GOCACHE /tmp/gocache --setenv GOPATH /tmp/go --setenv GO111MODULE off
      --setenv GOPROXY off --setenv GOFLAGS -mod=mod --setenv CGO_ENABLED 0
      --chdir /w --unshare-all --die-with-parent --new-session)
for l in /lib /lib64 /bin /sbin /etc; do [ -e "$l" ] && args+=(--ro-bind "$l" "$l"); done
exec timeout 60 bwrap "${args[@]}" bash -c 'ulimit -t 40; exec '"$GO"' run /w/main.go'
