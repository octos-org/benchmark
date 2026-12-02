#!/usr/bin/env bash
# Offline rerun of the same-model harness comparison (2026-11-30). In the first round both harnesses fetched contest
# editorials and accepted code (Frontier-CS) or other runs' solutions (AlgoTune) from the web, so here:
#   - the agent phase reaches only api.deepseek.com (Harbor [agent] network_mode = "allowlist", datasets *-offline
#     made by capture/mk_offline.py; setup and the verifier keep the public network; the Frontier-CS judge keeps its
#     own address through `networks: [default]`);
#   - Octos runs without its web tools (OCTOS_HLB_NO_WEB=1, a tool_policy deny list), Claude Code without
#     WebSearch/WebFetch (--ak disable_web_search=true; its WebSearch runs inside DeepSeek's API, so the network
#     allowlist alone would not stop it), pinned to the version of the first round (2.1.332).
# Arms: octos A (workflow tool off), octos B (on), Claude Code; one Octos binary (bin-cpu, 12c63d736).
# Order: wait for the first round's Claude Code sessions (cc-fcs8, cc-algo20) to end; Frontier-CS, the three arms at
# once, 3 trials each (9 x 8 CPUs = the host's 72); then AlgoTune the same way. Same tasks, k=2, effort low, limits as
# the first round (Frontier-CS 30 min, AlgoTune the task's own). Job names go to capture/off-<bench>.jobs.
set -euo pipefail
cd ~/hlb-local
CCV=2.1.332
while tmux ls 2>/dev/null | grep -q -E '^cc-(fcs8|algo20):'; do sleep 60; done
wait_for() { while tmux ls 2>/dev/null | grep -q -E "^($1):"; do sleep 60; done; }

FCS=""; for t in frontier-cs-5 frontier-cs-158 frontier-cs-113 frontier-cs-54 frontier-cs-11 frontier-cs-151 frontier-cs-120 frontier-cs-68 frontier-cs-243 frontier-cs-6 frontier-cs-25 frontier-cs-175 frontier-cs-50 frontier-cs-14 frontier-cs-85 frontier-cs-145 frontier-cs-187 frontier-cs-183 frontier-cs-27 frontier-cs-249; do FCS="$FCS -i $t"; done
ST=$(date -u +%Y%m%d-%H%M); A=off-fcs8-a-$ST; B=off-fcs8-b-$ST; C=off-fcs8-cc-$ST; echo "$A $B $C" > capture/off-fcs8.jobs
FX="-k 2 --agent-timeout-multiplier 0.16666667"
tmux new-session -d -s off-fcs8-a "OCTOS_HLB_NO_WEB=1 OCTOS_HLB_WORKFLOW=0 JOB=$A N=3 EFFORT=low DS=frontiercs-ds/fcs-local8-offline ./run-frontiercs.sh$FCS $FX > capture/$A.log 2>&1"
tmux new-session -d -s off-fcs8-b "OCTOS_HLB_NO_WEB=1 OCTOS_HLB_WORKFLOW=1 JOB=$B N=3 EFFORT=low DS=frontiercs-ds/fcs-local8-offline ./run-frontiercs.sh$FCS $FX > capture/$B.log 2>&1"
tmux new-session -d -s off-fcs8-cc "DS=frontiercs-ds/fcs-local8-offline JOB=$C N=3 ./run-cc.sh$FCS $FX --ak disable_web_search=true --ak version=$CCV > capture/$C.log 2>&1"
echo "$(date -u) started $A $B $C"
wait_for 'off-fcs8-(a|b|cc)'

ALGO=""; for t in $(sed -n 2p algotune-ds/pick20.txt); do ALGO="$ALGO -i $t"; done
ST=$(date -u +%Y%m%d-%H%M); A=off-algo20-a-$ST; B=off-algo20-b-$ST; C=off-algo20-cc-$ST; echo "$A $B $C" > capture/off-algo20.jobs
export OCTOS_LINUX_BIN=$HOME/hlb-local/bin-cpu/octos
tmux new-session -d -s off-algo20-a "OCTOS_HLB_NO_WEB=1 OCTOS_HLB_WORKFLOW=0 OCTOS_LINUX_BIN=$OCTOS_LINUX_BIN JOB=$A N=3 EFFORT=low DS=algotune-ds/algotune-offline ./run-algotune.sh$ALGO -k 2 > capture/$A.log 2>&1"
tmux new-session -d -s off-algo20-b "OCTOS_HLB_NO_WEB=1 OCTOS_HLB_WORKFLOW=1 OCTOS_LINUX_BIN=$OCTOS_LINUX_BIN JOB=$B N=3 EFFORT=low DS=algotune-ds/algotune-offline ./run-algotune.sh$ALGO -k 2 > capture/$B.log 2>&1"
tmux new-session -d -s off-algo20-cc "DS=algotune-ds/algotune-offline JOB=$C N=3 ./run-cc.sh$ALGO -k 2 --ak disable_web_search=true --ak version=$CCV > capture/$C.log 2>&1"
echo "$(date -u) started $A $B $C"
wait_for 'off-algo20-(a|b|cc)'
echo "$(date -u) offline round done"
