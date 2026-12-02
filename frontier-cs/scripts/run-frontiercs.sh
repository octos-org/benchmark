#!/usr/bin/env bash
# Octos on Frontier-CS algorithmic problems on EC2 (the Harbor registry's yanagiorigami/frontier-cs, 172 tasks,
# localized by capture/fcs_localize.py to frontiercs-ds/fcs-local8: 8 CPUs and 16 GB per task container, native judge
# image fcs-judge:local with 8 workers). Harbor 0.24 + Docker, DeepSeek official API deepseek-flash (V4.1 Flash).
# A trial's reward is the judge's score / 100. Env JOB, N, EFFORT as in run-tb21.sh, DS for another localized copy;
# extra args go to harbor run.
set -euo pipefail
cd ~/hlb-local
export FRONTIER_CS_ALGORITHMIC_PATH=$HOME/fcs/Frontier-CS/algorithmic
DEEPSEEK_API_KEY="$(cat .deepseek.key)"; export DEEPSEEK_API_KEY
export PYTHONPATH=$HOME/hlb-local/agents OCTOS_LINUX_BIN=${OCTOS_LINUX_BIN:-$HOME/hlb-local/bin-cpu/octos}
EFFORT=${EFFORT:-low}; N=${N:-4}; JOB=${JOB:-octos-fcs8-$EFFORT-$(date +%Y%m%d-%H%M)}
AGENT=${AGENT:-octos_harbor:OctosAgent}; DS=${DS:-frontiercs-ds/fcs-local8}
exec .venv/bin/harbor run -p "$DS" -a "$AGENT" -m deepseek/deepseek-flash --effort "$EFFORT" \
  -n "$N" -o jobs --job-name "$JOB" -y -q "$@"
