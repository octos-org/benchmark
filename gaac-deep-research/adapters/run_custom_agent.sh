#!/usr/bin/env bash
# Universal, agent-agnostic GAAC-DeepResearch contestant adapter.
# Runs ANY contestant agent CLI/container (Python/Rust/LangGraph/CrewAI/custom harness)
# inside a clean isolated workspace containing ONLY `instruction.md` and `output/`.
#
# Required env:
#   CONTESTANT_CMD  - shell command template executed inside $WORKSPACE.
#                     The task brief is available at `$WORKSPACE/instruction.md` and via `$GAAC_PROMPT_FILE`.
#                     The agent MUST write `output/report.md` and `output/report.html`.
# Optional env:
#   GAAC_SEARCH_URL - organizer-hosted unified SearXNG endpoint (e.g. http://<arena-host>:8088).
#                     Automatically mirrored to SEARXNG_URL (and vice versa) for contestant convenience.
#
# Example:
#   GAAC_SEARCH_URL='http://127.0.0.1:8088' \
#   CONTESTANT_CMD='python3 /path/to/my_agent.py --prompt-file "$GAAC_PROMPT_FILE" --out-dir output' \
#     ./gaac-deep-research/adapters/run_custom_agent.sh \
#       gaac-deep-research/tasks/asml-neways-deepdive /tmp/gaac-run-custom
set -euo pipefail

TASK_DIR="${1:?usage: run_custom_agent.sh <task_dir> <workspace_dir>}"
WORKSPACE="${2:?missing workspace_dir}"
: "${CONTESTANT_CMD:?set CONTESTANT_CMD to your contestant agent entrypoint}"

rm -rf "$WORKSPACE"
mkdir -p "$WORKSPACE/output"
cp "$TASK_DIR/instruction.md" "$WORKSPACE/instruction.md"
if [ -d "$TASK_DIR/inputs" ]; then
  cp -R "$TASK_DIR/inputs" "$WORKSPACE/inputs"
fi

export GAAC_WORKSPACE="$(cd "$WORKSPACE" && pwd)"
export GAAC_PROMPT_FILE="$GAAC_WORKSPACE/instruction.md"
export GAAC_OUTPUT_MD="$GAAC_WORKSPACE/output/report.md"
export GAAC_OUTPUT_HTML="$GAAC_WORKSPACE/output/report.html"

if [ -n "${GAAC_SEARCH_URL:-}" ] && [ -z "${SEARXNG_URL:-}" ]; then
  export SEARXNG_URL="$GAAC_SEARCH_URL"
elif [ -n "${SEARXNG_URL:-}" ] && [ -z "${GAAC_SEARCH_URL:-}" ]; then
  export GAAC_SEARCH_URL="$SEARXNG_URL"
fi

START_TS="$(python3 -c 'import time; print(time.time())')"
set +e
(
  cd "$GAAC_WORKSPACE"
  bash -lc "$CONTESTANT_CMD" \
    > "$GAAC_WORKSPACE/agent-stdout.log" \
    2> "$GAAC_WORKSPACE/agent-stderr.log"
)
EXIT_CODE=$?
set -e
END_TS="$(python3 -c 'import time; print(time.time())')"

python3 -c "print(f'EXIT_CODE=$EXIT_CODE WALL_SECS={float($END_TS)-float($START_TS):.2f}')"
exit "$EXIT_CODE"
