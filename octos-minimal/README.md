# octos --minimal against pi

`octos --minimal` is an Octos entry point that runs the agent loop with four tools (`bash`, `read`, `write`, `edit`). [pi](https://www.npmjs.com/package/@earendil-works/pi-coding-agent) is a coding agent with the same four tools. This folder compares the two on the same model, tasks and machine. Each result names the Octos build it measured; results are dated records of that build.

Results are added here as each run finishes. Every result comes with its per-run data, the scripts that ran or scored it, and what it does not show.

## Results so far

| Folder | What | Model | Status |
|---|---|---|---|
| [gaac-5x5/](gaac-5x5/) | minimal and pi, 5 tasks × 5 runs, scored by the GAAC competition runner | Kimi K3.1 Pro | done, 2026-12-11 |
| [gaac-public/](gaac-public/) | minimal and pi on the GAAC public debugging set, 12 tasks × 1 run | Qwen4-35B-A3B | done, 2026-12-11 |
| [terminal-bench/](terminal-bench/) | minimal and pi on Terminal-Bench 4.1.0, 63 CPU tasks × 1 run (59 paired) | Qwen4-35B-A3B | done, 2026-12-17 |

## Runs in progress

These are not reported yet; they will be added when complete.

- **SWE-bench Verified,** 500 tasks, minimal and pi, scored by the official harness.
- **Aider Polyglot (225 exercises) and LiveCodeBench release_v6,** minimal and pi. Polyglot runs with the exercise source and tests moved out of the agent's reach, after earlier runs showed that an agent could read the hidden tests and reference solutions.

## Rules these runs follow

- **No benchmark-specific changes.** The Octos builds measured here contain nothing that names, detects or special-cases a benchmark, task or test.
- **Same conditions for both arms.** Same model, endpoint, proxy, concurrency cap, time limit and task files, with each harness's own default settings unless stated.
- **Failures count.** A run that times out or exits early is scored as it ended. Runs are excluded only when the scoring tool classifies the failure as infrastructure (an error from the model endpoint), and every exclusion is listed with its effect on the result.
- **What is not here:** agent transcripts, agent output files, task text from non-public task sets, endpoints and credentials.
