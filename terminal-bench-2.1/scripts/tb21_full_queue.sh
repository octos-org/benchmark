#!/usr/bin/env bash
# Full TB2.1 round (2026-12-01): baseline M vs M + plan steps 2 and 3 (s23), every task x 3, both arms at once.
# M = main 731efce5f + #3345 + #3449's commit (bench/tb21-m-20261130 556137dc3); s23 = M + step 2 + step 3
# (bench/tb21-s23-20261201 142749180). Refuses to run unless m has neither change and s23 has both.
set -euo pipefail
cd ~/hlb-local
LOG=capture/tb21-full-20261201.log
echo "$(date -u) building s23" >> $LOG
JOBS=56 ./build-x.sh s23 > capture/build-s23.log 2>&1
echo "$(date -u) built s23 from $(cat src-s23/.bench-commit): $(sha256sum bin-s23/octos | cut -c1-12); m is $(sha256sum bin-m/octos | cut -c1-12)" >> $LOG
has() { grep -c -a -F "$2" "bin-$1/octos" || true; }
S2MARK="older images were dropped together"; S3MARK="Start with the simplest approach that could meet"
for n in m s23; do echo "$(date -u) markers $n: step2=$(has $n "$S2MARK") step3=$(has $n "$S3MARK")" >> $LOG; done
if [ "$(has m "$S2MARK")" != 0 ] || [ "$(has m "$S3MARK")" != 0 ] || [ "$(has s23 "$S2MARK")" = 0 ] || [ "$(has s23 "$S3MARK")" = 0 ]; then
  echo "$(date -u) ABORT: a binary does not carry the code its arm needs" >> $LOG; exit 1
fi
ST=$(date -u +%Y%m%d-%H%M)
echo "tb21-full-m-$ST tb21-full-s23-$ST" > capture/tb21-full-20261201.jobs
tmux new-session -d -s tb21-full-m "OCTOS_APPEND_ONLY_AUDIT=1 OCTOS_LINUX_BIN=$HOME/hlb-local/bin-m/octos JOB=tb21-full-m-$ST N=10 EFFORT=low ./run-tb21.sh -k 3 > capture/tb21-full-m-$ST.log 2>&1"
tmux new-session -d -s tb21-full-s23 "OCTOS_APPEND_ONLY_AUDIT=1 OCTOS_LINUX_BIN=$HOME/hlb-local/bin-s23/octos JOB=tb21-full-s23-$ST N=10 EFFORT=low ./run-tb21.sh -k 3 > capture/tb21-full-s23-$ST.log 2>&1"
echo "$(date -u) started tb21-full-m-$ST tb21-full-s23-$ST" >> $LOG
while tmux ls 2>/dev/null | grep -q -E '^tb21-full-(m|s23):'; do sleep 60; done
echo "$(date -u) full round done" >> $LOG
