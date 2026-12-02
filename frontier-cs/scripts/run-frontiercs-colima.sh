#!/usr/bin/env bash
# Octos on Frontier-CS algorithmic (Harbor dataset yanagiorigami/frontier-cs, 172 tasks, downloaded 2026-11-29 to
# frontiercs-ds/frontier-cs and localized by capture/fcs_localize.py into frontiercs-ds/fcs-local) on an Apple-silicon
# Mac host: colima VM with Rosetta, task containers linux/amd64, the judge native linux/arm64
# (fcs-judge:local, built from Frontier-CS 61bfa6dd with npm pinned to 10 for its Node 20).
# AGENT=oracle runs the reference solutions instead of Octos.
set -euo pipefail
cd ~/hlb-local
export PATH=$HOME/.local/bin:$PATH
export DOCKER_HOST=unix://$HOME/.colima/default/docker.sock
export FRONTIER_CS_ALGORITHMIC_PATH=$HOME/fcs/Frontier-CS/algorithmic
DEEPSEEK_API_KEY="$(cat .deepseek.key)"; export DEEPSEEK_API_KEY
export PYTHONPATH=$HOME/hlb-local/agents OCTOS_LINUX_BIN=${OCTOS_LINUX_BIN:-$HOME/hlb-local/bin-wf/octos}
EFFORT=${EFFORT:-low}; N=${N:-2}; JOB=${JOB:-octos-fcs-$EFFORT-$(date +%Y%m%d-%H%M)}
AGENT=${AGENT:-octos_harbor:OctosAgent}
exec caffeinate -i .venv/bin/harbor run -p frontiercs-ds/fcs-local -a "$AGENT" -m deepseek/deepseek-flash \
  --effort "$EFFORT" -n "$N" -o jobs --job-name "$JOB" -y -q "$@"
