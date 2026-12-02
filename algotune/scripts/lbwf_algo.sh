#!/usr/bin/env bash
# Workflow A/B on AlgoTune tasks with one binary: arm B with workflow scripts on, arm A with them off.
# usage: [NMAX=4] [BIN=path] lbwf_algo.sh <tag> <attempts per arm> <task>...
# Both arms start at once, each in its own tmux session (lbwfa-<tag>-a, lbwfa-<tag>-b). An AlgoTune trial asks for
# 8 CPUs and its verifier times the solver, so the default cap of 4 per arm keeps both arms to 64 of the host's 72 CPUs.
set -euo pipefail
cd ~/hlb-local
TAG=$1; K=$2; shift 2; BIN=${BIN:-$HOME/hlb-local/bin-wf/octos}; NMAX=${NMAX:-4}
INC=""; for t in "$@"; do INC="$INC -i $t"; done
NC=$(( K * $# )); [ $NC -gt $NMAX ] && NC=$NMAX
STAMP=$(date +%Y%m%d-%H%M)
for ARM in a b; do
  JOB=lbwf-$TAG-$ARM-$STAMP; echo $JOB > capture/lbwf-$TAG-$ARM.job
  SW=$([ $ARM = b ] && echo 1 || echo 0)
  tmux kill-session -t lbwfa-$TAG-$ARM 2>/dev/null || true
  tmux new-session -d -s lbwfa-$TAG-$ARM "OCTOS_HLB_WORKFLOW=$SW OCTOS_LINUX_BIN=$BIN JOB=$JOB N=$NC EFFORT=low ./run-algotune.sh$INC -k $K > capture/$JOB.log 2>&1"
  echo "$ARM: $JOB (switch=$SW, bin $BIN sha256 $(sha256sum $BIN | cut -c1-12), $NC at once, tasks:$INC)"
done
