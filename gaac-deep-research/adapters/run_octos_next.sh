#!/usr/bin/env bash
# Neutral GAAC-DeepResearch adapter for Octos next (one contestant among many; passes ONLY instruction.md).
set -euo pipefail

TASK_DIR="${1:?usage: run_octos_next.sh <task_dir> <workspace_dir> <model> <base_url> [api_type]}"
WORKSPACE="${2:?missing workspace_dir}"
MODEL="${3:?missing model}"
BASE_URL="${4:?missing base_url}"
API_TYPE="${5:-oasp}"
OCTOS_BIN="${OCTOS_BIN:-octos}"
DATA_DIR="${OCTOS_DATA_DIR:-$HOME/.octos}"

rm -rf "$WORKSPACE"
mkdir -p "$WORKSPACE/output"
cp "$TASK_DIR/instruction.md" "$WORKSPACE/instruction.md"
PROMPT="$(cat "$TASK_DIR/instruction.md")"

START_TS="$(python3 -c 'import time; print(time.time())')"
"$OCTOS_BIN" \
  --data-dir "$DATA_DIR" \
  chat \
  -w "$WORKSPACE" \
  --api-type "$API_TYPE" \
  --base-url "$BASE_URL" \
  -m "$MODEL" \
  --max-output-tokens "${MAX_OUTPUT_TOKENS:-32768}" \
  --dangerously-bypass-approvals-and-sandbox \
  --json \
  -p "$PROMPT" > "$WORKSPACE/agent-stdout.json" 2> "$WORKSPACE/agent-stderr.log"
END_TS="$(python3 -c 'import time; print(time.time())')"
python3 -c "print(f'WALL_SECS={float($END_TS)-float($START_TS):.2f}')"
