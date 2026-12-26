#!/usr/bin/env bash
# Neutral GAAC-Multimodal-OASP coding-agent adapter for OpenAI Codex CLI.
# Usage: run_codex.sh <workspace_dir> <prompt_file> <model> <base_url>
set -euo pipefail

WORKSPACE="${1:?usage: run_codex.sh <workspace_dir> <prompt_file> <model> <base_url>}"
PROMPT_FILE="${2:?missing prompt_file}"
MODEL="${3:?missing model}"
BASE_URL="${4:?missing base_url}"
PROMPT="$(cat "$PROMPT_FILE")"

export OPENAI_BASE_URL="${OPENAI_BASE_URL:-$BASE_URL}"
export OPENAI_API_KEY="${OPENAI_API_KEY:-gaac-local}"

codex exec \
  -C "$WORKSPACE" \
  -m "$MODEL" \
  --dangerously-bypass-approvals-and-sandbox \
  --json \
  "$PROMPT"
