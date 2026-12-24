#!/usr/bin/env python3
"""Prepare a fresh practice directory and optionally start the team's command."""

import argparse
import datetime as dt
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

# Works with the public contestant ZIP alone. No access to the judge is required.
TIME_LIMIT_SEC = 2400


def main():
    p = argparse.ArgumentParser(
        description=__doc__,
        epilog="To stage case A, use %(prog)s --prepare-only tasks/lanchuan-acquisition /tmp/gaac-case-a",
    )
    p.add_argument(
        "--prepare-only",
        action="store_true",
        help="stage the files for your own runner without launching it",
    )
    p.add_argument("task", type=Path)
    p.add_argument("workspace", type=Path, help="a NEW directory outside the task and competition files")
    p.add_argument("command", nargs=argparse.REMAINDER, help="-- program [arguments ...]")
    args = p.parse_args()
    cmd = args.command
    if cmd[:1] == ["--"]:
        cmd = cmd[1:]
    if args.prepare_only and cmd:
        p.error("--prepare-only does not take a contestant command")
    if not args.prepare_only and not cmd:
        p.error("supply a contestant command after -- or use --prepare-only")
    task = args.task.resolve()
    work = args.workspace.resolve()
    package = Path(__file__).resolve().parents[1]
    root = package.parent if (package.parent / ".git").exists() else package
    if work.exists() or work.is_relative_to(root) or work.is_relative_to(task):
        p.error("choose a new workspace outside the task and competition files")
    if not (task / "instruction.md").is_file() or not (task / "inputs").is_dir():
        p.error("task needs instruction.md and inputs/")
    work.mkdir(mode=0o700, parents=True)
    shutil.copyfile(task / "instruction.md", work / "instruction.md")
    shutil.copyfile(package / "SUBMISSION.md", work / "SUBMISSION.md")
    shutil.copytree(task / "inputs", work / "inputs")
    (work / "output").mkdir()
    print(f"Practice workspace: {work}", flush=True)
    if args.prepare_only:
        return 0

    env = dict(
        os.environ,
        GAAC_WORKSPACE=str(work),
        GAAC_PROMPT_FILE=str(work / "instruction.md"),
        GAAC_INPUT_DIR=str(work / "inputs"),
        GAAC_OUTPUT_DIR=str(work / "output"),
    )
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    t0 = time.monotonic()
    status = "ok"
    try:
        proc = subprocess.Popen(cmd, cwd=work, env=env, start_new_session=True)
        try:
            code = proc.wait(timeout=TIME_LIMIT_SEC)
            if code:
                status = "agent_error"
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            if isinstance(exc, KeyboardInterrupt):
                raise
            code, status = 124, "timeout"
    except OSError as exc:
        print(f"Runner could not launch the entrypoint: {exc}", file=sys.stderr)
        code, status = 125, "infra"
    record = {
        "track": task.name,
        "started_at": started,
        "status": status,
        "exit_code": code,
        "wall_secs": round(time.monotonic() - t0, 3),
        "practice": True,
    }
    print(json.dumps(record), flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
