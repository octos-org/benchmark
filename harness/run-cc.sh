#!/usr/bin/env bash
# Claude Code (Harbor's claude-code agent) on DeepSeek V4.1 Flash through DeepSeek's Anthropic-compatible API, set up
# as DeepSeek's Claude Code guide (api-docs.deepseek.com, agent_integrations/claude_code) says, except the effort:
# EFFORT, low by default as in the Octos runs (DeepSeek maps output_config.effort low to its own low).
# usage: DS=<dataset path> [JOB=name] [N=trials at once] [EFFORT=low] run-cc.sh <harbor run args...>
set -euo pipefail
cd ~/hlb-local
export ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic
ANTHROPIC_AUTH_TOKEN="$(cat .deepseek.key)"; export ANTHROPIC_AUTH_TOKEN
export FRONTIER_CS_ALGORITHMIC_PATH=${FRONTIER_CS_ALGORITHMIC_PATH:-$HOME/fcs/Frontier-CS/algorithmic}
EFFORT=${EFFORT:-low}; N=${N:-4}; JOB=${JOB:-cc-$EFFORT-$(date -u +%Y%m%d-%H%M)}; DS=${DS:?set DS to a dataset path}
M='deepseek-flash[1m]'
exec .venv/bin/harbor run -p "$DS" -a claude-code -m "$M" --effort "$EFFORT" -n "$N" -o jobs --job-name "$JOB" -y -q \
  --ae "ANTHROPIC_DEFAULT_OPUS_MODEL=$M" --ae "ANTHROPIC_DEFAULT_SONNET_MODEL=$M" \
  --ae ANTHROPIC_DEFAULT_HAIKU_MODEL=deepseek-flash --ae CLAUDE_CODE_SUBAGENT_MODEL=deepseek-flash \
  --ae CLAUDE_CODE_AUTO_COMPACT_WINDOW=786432 --ae CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 "$@"
