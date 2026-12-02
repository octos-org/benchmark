#!/usr/bin/env bash
# LB-WORKFLOW-01 A/B on one binary: arm B with workflow scripts on, arm A with them off.
# usage: lbwf_ab.sh <tag> <attempts per arm>    (both arms start at once, each in its own tmux session)
set -euo pipefail
cd ~/hlb-local
TAG=$1; K=${2:-3}; BIN=$HOME/hlb-local/bin-wf/octos
STAMP=$(date +%Y%m%d-%H%M)
for ARM in a b; do
  JOB=lb-workflow-01-$TAG-$ARM-$STAMP; echo $JOB > capture/lb-workflow-01-$TAG-$ARM.job
  SW=$([ $ARM = b ] && echo 1 || echo 0)
  tmux kill-session -t lbwf-$ARM 2>/dev/null || true
  tmux new-session -d -s lbwf-$ARM "OCTOS_HLB_WORKFLOW=$SW OCTOS_LINUX_BIN=$BIN JOB=$JOB N=$K EFFORT=low ./run-tb21.sh -i overfull-hbox -k $K > capture/$JOB.log 2>&1"
  echo "$ARM: $JOB (switch=$SW, bin sha256 $(sha256sum $BIN | cut -c1-12))"
done
