#!/usr/bin/env bash
# Neutral GAAC-Multimodal-OASP coding-agent adapter for Octos (tested with octos 2.1.0).
# Usage: run_octos_next.sh <workspace_dir> <prompt_file> <model> <base_url>
set -euo pipefail

WORKSPACE="${1:?usage: run_octos_next.sh <workspace_dir> <prompt_file> <model> <base_url>}"
PROMPT_FILE="${2:?missing prompt_file}"
MODEL="${3:?missing model}"
BASE_URL="${4:?missing base_url}"
OCTOS_BIN="${OCTOS_BIN:-octos}"
DATA_DIR="${OCTOS_DATA_DIR:-$WORKSPACE/.octos-home}"
PROMPT="$(cat "$PROMPT_FILE")"

mkdir -p "$DATA_DIR"
cat > "$DATA_DIR/config.json" <<'EOF'
{"tool_policy": {"deny": ["group:web", "group:research", "deep_search", "site_crawl"]}}
EOF

unset HTTP_PROXY HTTPS_PROXY http_proxy https_proxy ALL_PROXY all_proxy || true
export NO_COLOR=1
export CUSTOM_API_KEY="${CUSTOM_API_KEY:-gaac-local}"
export OPENAI_API_KEY="${OPENAI_API_KEY:-gaac-local}"

"$OCTOS_BIN" chat \
  --data-dir "$DATA_DIR" \
  --provider custom \
  --api-type openai \
  --base-url "$BASE_URL" \
  --model "$MODEL" \
  --effort "${OCTOS_EFFORT:-low}" \
  --max-iterations "${MAX_ITERATIONS:-12}" \
  --dangerously-bypass-approvals-and-sandbox \
  --json \
  --cwd "$WORKSPACE" \
  --message "$PROMPT"
