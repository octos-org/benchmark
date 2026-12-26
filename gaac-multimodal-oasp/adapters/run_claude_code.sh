#!/usr/bin/env bash
# Neutral GAAC-Multimodal-OASP coding-agent adapter for Claude Code.
# Usage: run_claude_code.sh <workspace_dir> <prompt_file> <model> <base_url>
set -euo pipefail

WORKSPACE="${1:?usage: run_claude_code.sh <workspace_dir> <prompt_file> <model> <base_url>}"
PROMPT_FILE="${2:?missing prompt_file}"
MODEL="${3:?missing model}"
BASE_URL="${4:?missing base_url}"
PROMPT="$(cat "$PROMPT_FILE")"

export ANTHROPIC_BASE_URL="${ANTHROPIC_BASE_URL:-$BASE_URL}"
export ANTHROPIC_API_KEY="${ANTHROPIC_API_KEY:-gaac-local}"

(
  cd "$WORKSPACE"
  claude -p "$PROMPT" \
    --model "$MODEL" \
    --permission-mode bypassPermissions \
    --output-format json
)
