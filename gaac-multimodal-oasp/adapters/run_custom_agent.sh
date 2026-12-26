#!/usr/bin/env bash
# Universal, agent-agnostic GAAC-Multimodal-OASP coding-agent adapter.
# Usage: CONTESTANT_CMD='...' run_custom_agent.sh <workspace_dir> <prompt_file> <model> <base_url>
set -euo pipefail

WORKSPACE="${1:?usage: run_custom_agent.sh <workspace_dir> <prompt_file> <model> <base_url>}"
PROMPT_FILE="${2:?missing prompt_file}"
MODEL="${3:?missing model}"
BASE_URL="${4:?missing base_url}"
: "${CONTESTANT_CMD:?set CONTESTANT_CMD to your coding-agent invocation}"

export GAAC_WORKSPACE="$(cd "$WORKSPACE" && pwd)"
export GAAC_PROMPT_FILE="$PROMPT_FILE"
export GAAC_MODEL="$MODEL"
export GAAC_BASE_URL="$BASE_URL"

(
  cd "$GAAC_WORKSPACE"
  bash -lc "$CONTESTANT_CMD"
)
