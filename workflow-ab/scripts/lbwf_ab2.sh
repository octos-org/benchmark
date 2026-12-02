#!/usr/bin/env bash
# Workflow A/B on several TB2.1 tasks with one binary: arm B with workflow scripts on, arm A with them off.
# usage: lbwf_ab2.sh <tag> <attempts per arm> <task>...   (both arms start at once, each in its own tmux session)
set -euo pipefail
cd ~/hlb-local
TAG=$1; K=$2; shift 2; BIN=$HOME/hlb-local/bin-wf/octos
INC=""; for t in "$@"; do INC="$INC -i $t"; done
NC=$(( K * $# )); [ $NC -gt 16 ] && NC=16
STAMP=$(date +%Y%m%d-%H%M)
for ARM in a b; do
  JOB=lbwf-$TAG-$ARM-$STAMP; echo $JOB > capture/lbwf-$TAG-$ARM.job
  SW=$([ $ARM = b ] && echo 1 || echo 0)
  tmux kill-session -t lbwf2-$ARM 2>/dev/null || true
  tmux new-session -d -s lbwf2-$ARM "OCTOS_HLB_WORKFLOW=$SW OCTOS_LINUX_BIN=$BIN JOB=$JOB N=$NC EFFORT=low ./run-tb21.sh$INC -k $K > capture/$JOB.log 2>&1"
  echo "$ARM: $JOB (switch=$SW, bin sha256 $(sha256sum $BIN | cut -c1-12), $NC at once, tasks:$INC)"
done
