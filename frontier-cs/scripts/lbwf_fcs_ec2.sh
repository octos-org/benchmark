#!/usr/bin/env bash
# Workflow A/B on Frontier-CS problems on EC2 with one binary: arm B with workflow scripts on, arm A with them off.
# usage: [NMAX=4] [BIN=path] [EXTRA="harbor args"] lbwf_fcs_ec2.sh <tag> <attempts per arm> <task>...
# Both arms start at once, each in its own tmux session (lbwff8-<tag>-a, lbwff8-<tag>-b). A trial's task container
# gets 8 CPUs (frontiercs-ds/fcs-local8), so the default cap of 4 per arm keeps both arms' containers to 64 of the
# host's 72 CPUs; each trial's judge runs only while the verifier scores the answer.
set -euo pipefail
cd ~/hlb-local
TAG=$1; K=$2; shift 2; BIN=${BIN:-$HOME/hlb-local/bin-cpu/octos}; NMAX=${NMAX:-4}; EXTRA=${EXTRA:-}
INC=""; for t in "$@"; do INC="$INC -i $t"; done
NC=$(( K * $# )); [ $NC -gt $NMAX ] && NC=$NMAX
STAMP=$(date -u +%Y%m%d-%H%M)
for ARM in a b; do
  JOB=lbwf-$TAG-$ARM-$STAMP; echo $JOB > capture/lbwf-$TAG-$ARM.job
  SW=$([ $ARM = b ] && echo 1 || echo 0)
  tmux kill-session -t lbwff8-$TAG-$ARM 2>/dev/null || true
  tmux new-session -d -s lbwff8-$TAG-$ARM "OCTOS_HLB_WORKFLOW=$SW OCTOS_LINUX_BIN=$BIN JOB=$JOB N=$NC EFFORT=low ./run-frontiercs.sh$INC -k $K $EXTRA > capture/$JOB.log 2>&1"
  echo "$ARM: $JOB (switch=$SW, bin $BIN sha256 $(sha256sum $BIN | cut -c1-12), $NC at once, tasks:$INC $EXTRA)"
done
