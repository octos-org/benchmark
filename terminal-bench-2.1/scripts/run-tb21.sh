#!/usr/bin/env bash
# Octos integration build (bench/hlb-latest-20261122 @ 8e91902e0) on Terminal-Bench 2.1, Harbor 0.24 + Docker,
# DeepSeek official API deepseek-flash (V4.1 Flash). Same exclusions as the Harness Leaderboard. Extra args go to harbor run.
set -euo pipefail
cd ~/hlb-local
DEEPSEEK_API_KEY="$(cat .deepseek.key)"; export DEEPSEEK_API_KEY
export PYTHONPATH=$HOME/hlb-local/agents OCTOS_LINUX_BIN=${OCTOS_LINUX_BIN:-$HOME/hlb-local/bin/octos}
EFFORT=${EFFORT:-low}; N=${N:-16}; JOB=${JOB:-octos-tb21-$EFFORT-$(date +%Y%m%d-%H%M)}
exec .venv/bin/harbor run -p tb21/tasks -a octos_harbor:OctosAgent -m deepseek/deepseek-flash --effort "$EFFORT" \
  -n "$N" -o jobs --job-name "$JOB" -x qemu-startup -x qemu-alpine-ssh -y -q "$@"
