#!/usr/bin/env bash
# Octos on AlgoTune (the Harbor registry's `algotune`, 154 tasks, downloaded 2026-11-29 to algotune-ds/algotune), Harbor
# 0.24 + Docker, DeepSeek official API deepseek-flash (V4.1 Flash). A trial's reward is its speedup over the reference
# solver (the verifier writes 1.0 when the solver is slower or invalid). Env JOB, N, EFFORT as in run-tb21.sh; extra
# args go to harbor run. Each task asks for 8 CPUs and its verifier times the solver, so keep N small.
set -euo pipefail
cd ~/hlb-local
DEEPSEEK_API_KEY="$(cat .deepseek.key)"; export DEEPSEEK_API_KEY
export PYTHONPATH=$HOME/hlb-local/agents OCTOS_LINUX_BIN=${OCTOS_LINUX_BIN:-$HOME/hlb-local/bin/octos}
EFFORT=${EFFORT:-low}; N=${N:-4}; JOB=${JOB:-octos-algotune-$EFFORT-$(date +%Y%m%d-%H%M)}
exec .venv/bin/harbor run -p "${DS:-algotune-ds/algotune}" -a octos_harbor:OctosAgent -m deepseek/deepseek-flash --effort "$EFFORT" \
  -n "$N" -o jobs --job-name "$JOB" -y -q "$@"
