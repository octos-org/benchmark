# Harness setup

How Octos and Claude Code were run under [Harbor](https://github.com/harbor-framework/harbor) 0.24.

## Octos adapter: `octos_harbor.py`

A Harbor installed agent that runs Octos headless: `octos chat --message ... --json`, with no step cap.

- **How to use it:** put the file's folder on `PYTHONPATH` and pass `-a octos_harbor:OctosAgent -m deepseek/deepseek-flash --effort low` to `harbor run`. The `run-*.sh` scripts do this, with the adapter in `~/hlb-local/agents/`.
- **Setup:**
  - Harbor makes sure `ca-certificates` is installed, which runs apt in images that lack it.
  - The adapter uploads the Octos binary given by `OCTOS_LINUX_BIN`.
- **Run:**
  - The task instruction is passed as the message.
  - Octos's data folder is `/logs/agent/octos-home`, so the session log and context ledger come back with the trial.
  - On the agent time limit, the adapter kills Octos and its tool processes before the verifier starts.
- **Recorded in `result.json`:**
  - token counts summed from Octos's per-call log lines, and model calls (`llm_calls`);
  - Octos's exit code;
  - the first 12 hex digits of the binary's SHA-256 (`octos_bin_sha`), because builds of different commits can print the same `--version`;
  - whether the workflow tool and the web tools were on.
- **Cost:** the `cost_usd` the adapter writes uses Octos's own price table, which prices cache reads at 0.1× input. The CSVs in this repository recompute cost from the token counts instead.

Environment variables, all read on the run host:

| Variable | Effect |
|---|---|
| `DEEPSEEK_API_KEY` | the model key, passed into the container for the run only |
| `OCTOS_LINUX_BIN` | the Octos binary to upload (default `bin/octos`) |
| `OCTOS_HLB_NO_WEB=1` | denies Octos's web and research tools through a tool policy in its config |
| `OCTOS_HLB_WORKFLOW=1` | uploads the Relax JIT bundle (`OCTOS_JIT_BUNDLE`) and turns the experimental `workflow_script` tool on |
| `OCTOS_HLB_APT_MIRROR=<url>` | points an Ubuntu image's apt at a mirror before setup, for archive outages |
| `OCTOS_APPEND_ONLY_AUDIT=1` | Octos logs a warning when a request rewrites history it already sent; for measuring prompt-cache breaks, with no change to requests |

## Building Octos for the task images

Terminal-Bench images run several Linux distributions, so Octos is built for x86_64 against glibc 2.31 (Debian bullseye), with `--no-default-features --features api,impersonate`.

- **`build-octos-linux.sh`:** builds an Octos worktree in an emulated amd64 container on a Mac. `SRC` is the worktree and `OUT` is the output folder. It is slow.
- **`build-x.sh <name>`:** the same build natively on the run host, from `~/hlb-local/src-<name>` (with the commit hash in `.bench-commit`) to `~/hlb-local/bin-<name>/octos`. It runs at low priority with a CPU cap, so it can share the host with a running benchmark.
  - It touches every source file first, because all trees share one cargo target directory. Without that, cargo can reuse another tree's compiled code; see trap 6 in the [top-level README](../README.md#measurement-traps-we-hit).
- **Check before running:** search each binary for a string unique to its change, and compare `octos_bin_sha` across arms afterwards.

## Claude Code: `run-cc.sh`

- **How it runs:** Harbor's own `claude-code` agent, pointed at DeepSeek's Anthropic-compatible API (`ANTHROPIC_BASE_URL=https://api.deepseek.com/anthropic`), as DeepSeek's Claude Code guide describes.
- **Model:** every model slot (Opus, Sonnet, Haiku, subagents) is `deepseek-flash`, at low effort like the Octos runs. The main model is `deepseek-flash[1m]`, with auto-compaction at 786,432 tokens.
- **Versions:** the runs here used Claude Code 2.1.332 (`--ak version=2.1.332`).
- **Web blocked:** add `--ak disable_web_search=true`. Claude Code's WebSearch runs on DeepSeek's servers, so a container network block does not stop it.

## Host: `setup.sh`

- **What it installs:** Harbor 0.24 into `~/hlb-local/.venv` with uv, Terminal-Bench 2.1 at commit `d49e28f`, and the task images of the 87 scored tasks.
- **The API key:** the run scripts read it from `~/hlb-local/.deepseek.key` (mode 600) and never print it.
- **The host used here:** an x86_64 Linux machine with 72 vCPUs, running Docker.
