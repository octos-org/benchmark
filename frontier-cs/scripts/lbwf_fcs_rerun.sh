#!/usr/bin/env bash
# Rerun the trials a Frontier-CS workflow A/B on the 2-CPU colima host lost, arm by arm: the tasks an arm lost two trials of run at k=2,
# then those it lost one of at k=1, one job after the other in one screen session per arm (lbwff-<tag>-<arm>), up to
# NMAX trials at once, so each arm runs as many trials at a time as the original run did.
# usage: [NMAX=3] [BIN=path] [EXTRA="harbor args"] lbwf_fcs_rerun.sh <tag> "<A k=2 tasks>" "<A k=1 tasks>" "<B k=2 tasks>" "<B k=1 tasks>"
# The job names go to capture/lbwf-<tag>-<arm>.job, comma-separated, as lbwf_fcs_report.py takes them.
set -euo pipefail
cd ~/hlb-local
TAG=$1; BIN=${BIN:-$HOME/hlb-local/bin-wf/octos}; NMAX=${NMAX:-3}; EXTRA=${EXTRA:-}
STAMP=$(date -u +%Y%m%d-%H%M)
inc() { local s="" t; for t in $1; do s="$s -i $t"; done; echo "$s"; }
for ARM in a b; do
  if [ $ARM = a ]; then T2=$2; T1=$3; else T2=$4; T1=$5; fi
  SW=$([ $ARM = b ] && echo 1 || echo 0)
  RUN="OCTOS_HLB_WORKFLOW=$SW OCTOS_LINUX_BIN=$BIN N=$NMAX EFFORT=low"
  CMD=""; JOBS=""
  if [ -n "$T2" ]; then
    J=lbwf-$TAG-$ARM-k2-$STAMP; JOBS=$J
    CMD="JOB=$J $RUN ./run-frontiercs.sh$(inc "$T2") -k 2 $EXTRA > capture/$J.log 2>&1; "
  fi
  if [ -n "$T1" ]; then
    J=lbwf-$TAG-$ARM-k1-$STAMP; JOBS=${JOBS:+$JOBS,}$J
    CMD="${CMD}JOB=$J $RUN ./run-frontiercs.sh$(inc "$T1") -k 1 $EXTRA > capture/$J.log 2>&1"
  fi
  echo "$JOBS" > capture/lbwf-$TAG-$ARM.job
  screen -S lbwff-$TAG-$ARM -X quit >/dev/null 2>&1 || true
  screen -dmS lbwff-$TAG-$ARM bash -c "$CMD"
  echo "$ARM: $JOBS (switch=$SW, bin $BIN sha256 $(shasum -a 256 "$BIN" | cut -c1-12), $NMAX at once)"
  echo "   k=2:$(inc "$T2")"
  echo "   k=1:$(inc "$T1")"
done
