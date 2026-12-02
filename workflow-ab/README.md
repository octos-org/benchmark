# Workflow tool A/B

**Question:** does an Octos tool for running many jobs in parallel help on tasks that need many repeated trials?

**Answer:** not measurably. Over three Terminal-Bench rounds, three Frontier-CS rounds and two AlgoTune rounds, the arm with the tool was never significantly better or worse. The model chose the tool in a minority of trials.

## The tool

`workflow_script` is experimental and not merged into Octos.

- **What it runs:** the model writes a short Rust script, run by a JIT. The script starts batches of shell jobs, each in its own folder with its own files, waits for them, and reads their results. A whole parameter sweep becomes one tool call instead of dozens.
- **When it is offered:** the system prompt recommends it for sweeps and searches. A watcher adds a note when the model runs the same command again with different parameters, or polls with `sleep`.
- **Arms:** A runs Octos as usual. B is the same binary with the tool switched on (`OCTOS_HLB_WORKFLOW=1` in the adapter). A trial "takes over" when it calls the tool.

## Results on Terminal-Bench tasks

Same model and settings as [../terminal-bench-2.1/](../terminal-bench-2.1/): DeepSeek V4.1 Flash at low effort, each task's own container and time limit, and Octos build C as the base.

| Round | Tasks × trials per arm | Tool version | Passed, A | Passed, B | Calls, A → B | $ per trial, A → B | B trials using the tool |
|---|---|---|---|---|---|---|---|
| ab1–ab4, 2026-11-25 | overfull-hbox × 16 | four successive versions | 15/16 | 16/16 | 24.9 → 23.4 | 0.0130 → 0.0129 | 10/16 |
| m1, 2026-11-25 | 4 hard tasks × 4 | `cd2ec4dfb` | 11/16 | 8/15 | 82.7 → 58.5 | 0.098 → 0.080 | 2/15 |
| r25, 2026-11-29 | 5 tasks × 4 | `d45d175b4`, after 25 rounds of design review | 10/20 | 11/20 | 57.2 → 46.7 | 0.069 → 0.058 | 6/20 |

- **m1 tasks:** winning-avg-corewars, raman-fitting, video-processing and compile-compcert.
  - One B trial ended on a model-API error and is left out by the Terminal-Bench scoring rules. The original report counted it as a fail, 8/16.
  - Both takeovers were on corewars. One passed in 21 calls, against an average of 112 calls for A on that task. The other took over late, at call 86, and failed.
- **r25 tasks:** the m1 four plus overfull-hbox. A Ubuntu archive outage killed every trial on the two Ubuntu-based tasks before the agent started, 8 per arm. They were rerun through an apt mirror (`OCTOS_HLB_APT_MIRROR`) as the `lbwf-r25u-*` jobs and pooled. The mirror was unreliable too: compile-compcert timed out in 7 of its 8 rerun trials after only 16–47 model calls, so treat that task as void in this round. Without it, A passed 9/16 and B 11/16.
- **overfull-hbox:** it is solvable with about six word swaps. The tool's scripts ran exhaustive searches of 2,000–4,000 LaTeX compiles in a 2-CPU container, so taking over did not save time.
- **Sleep polls:** B almost never polled with `sleep`, against 36 polls in A's trials in r25. A takeover is one blocking call that returns when the batch is done.

## Results on Frontier-CS and AlgoTune

See [../frontier-cs/](../frontier-cs/) and [../algotune/](../algotune/). Paired by task, B minus A was never significant:

| Round | A | B | B trials using the tool |
|---|---|---|---|
| Frontier-CS, 2 CPUs | 38.4 | 40.1 | 7/40 |
| Frontier-CS, 8 CPUs, web allowed | 38.7 | 36.9 | 4/40 |
| Frontier-CS, 8 CPUs, web blocked | 37.3 | 41.0 | 6/40 |
| AlgoTune, web allowed | 1.75 | 1.89 | 0/26 |
| AlgoTune, web blocked | 2.00 | 1.97 | 3/40 |

## What we learned about the tool

- **CPU counts mislead the model.** In the 2-CPU Frontier-CS containers, `nproc` reported the VM's 10 CPUs. Both takeovers there asked for 10 jobs at a time, so each job got a fifth of a core, and time-limited searches timed out.
  - The fix makes the tool state how many CPUs its jobs get, and warn when the requested parallelism exceeds that.
  - With the fix, every 8-CPU takeover stayed within its quota.
- **First scripts often fail to load.** Early versions saw top-level code without `fn main`, and jobs that ran in the shared workspace instead of their own folder. Both were fixed in later versions.
- **Concurrency limit.** At 32 trials at a time, Docker ran out of network address pools; 3 B trials in m1 were lost this way and rerun as `lbwf-m1-b2-*`. Keep to about 28 at a time.

## Files

- **`scripts/`**
  - `lbwf_ab.sh`, `lbwf_ab2.sh`, `lbwf_ab3.sh`: launchers. Both arms start at once from one binary; `lbwf_ab3.sh` adds a per-arm cap and the apt mirror.
  - `build-wf.sh`: build from the tool's source tree.
  - `lbwf_multi.py`: per-task report.
  - `lbwf_report2.py`, `lbwf_summary.py`: per-trial facts, including when the first takeover happened.
  - `lbwf_takeover.py`, `lbwf_timeline.py`, `lbwf_wf_calls.py`: what each takeover did.
  - `lbwf_scan.py`: replays the watcher over old trials to see where its notes would have fired.
- **`reports/`:** the m1 and r25 reports.
- **`results/`:** one CSV per job. The `workflow_script_calls` column counts the tool's calls.
