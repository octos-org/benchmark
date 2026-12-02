#!/usr/bin/env bash
# Workflow A/B on Frontier-CS problems on the 2-CPU colima host, with one binary: arm B with workflow scripts on, arm A off.
# usage: [NMAX=2] [BIN=path] [EXTRA="harbor args"] lbwf_fcs.sh <tag> <attempts per arm> <task>...
# Both arms start at once, each in its own screen session (lbwff-<tag>-a, lbwff-<tag>-b). A trial's task container
# asks for 2 CPUs and 4 GB and its judge shares the colima VM's 10 CPUs and 20 GB, so the default cap is 2 per arm.
set -euo pipefail
cd ~/hlb-local
TAG=$1; K=$2; shift 2; BIN=${BIN:-$HOME/hlb-local/bin-wf/octos}; NMAX=${NMAX:-2}; EXTRA=${EXTRA:-}
INC=""; for t in "$@"; do INC="$INC -i $t"; done
NC=$(( K * $# )); [ $NC -gt $NMAX ] && NC=$NMAX
STAMP=$(date -u +%Y%m%d-%H%M)
for ARM in a b; do
  JOB=lbwf-$TAG-$ARM-$STAMP; echo $JOB > capture/lbwf-$TAG-$ARM.job
  SW=$([ $ARM = b ] && echo 1 || echo 0)
  screen -S lbwff-$TAG-$ARM -X quit >/dev/null 2>&1 || true
  screen -dmS lbwff-$TAG-$ARM bash -c "OCTOS_HLB_WORKFLOW=$SW OCTOS_LINUX_BIN=$BIN JOB=$JOB N=$NC EFFORT=low ./run-frontiercs.sh$INC -k $K $EXTRA > capture/$JOB.log 2>&1"
  echo "$ARM: $JOB (switch=$SW, bin $BIN sha256 $(shasum -a 256 $BIN | cut -c1-12), $NC at once, tasks:$INC $EXTRA)"
done
