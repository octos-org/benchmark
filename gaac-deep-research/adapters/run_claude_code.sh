#!/usr/bin/env bash
# Neutral GAAC-DeepResearch adapter for Claude Code (no vendor hints).
set -euo pipefail

TASK_DIR="${1:?usage: run_claude_code.sh <task_dir> <workspace_dir> <model>}"
WORKSPACE="${2:?missing workspace_dir}"
MODEL="${3:?missing model}"

rm -rf "$WORKSPACE"
mkdir -p "$WORKSPACE/output"
cp "$TASK_DIR/instruction.md" "$WORKSPACE/instruction.md"
PROMPT="$(cat "$TASK_DIR/instruction.md")"

START_TS="$(python3 -c 'import time; print(time.time())')"
(
  cd "$WORKSPACE"
  claude -p "$PROMPT" \
    --model "$MODEL" \
    --permission-mode bypassPermissions \
    --output-format json \
    > "$WORKSPACE/agent-stdout.json" 2> "$WORKSPACE/agent-stderr.log"
)
END_TS="$(python3 -c 'import time; print(time.time())')"
python3 -c "print(f'WALL_SECS={float($END_TS)-float($START_TS):.2f}')"
