# Terminal-Bench 2.1

A local replica of the [Harness Leaderboard](https://huggingface.co/spaces/joelniklaus/harness-leaderboard)'s Terminal-Bench 2.1 runs, used to place Octos among the board's harnesses and to test Octos changes.

## Setup

- **Tasks:** [harbor-framework/terminal-bench-2-1](https://github.com/harbor-framework/terminal-bench-2-1) at commit `d49e28f`. The 87 tasks the board scores are used, so `qemu-startup` and `qemu-alpine-ssh` are excluded.
- **Runner:** Harbor 0.24 with Docker. Each task keeps its own container limits (most have 1 CPU) and its own agent time limit.
- **Model:** DeepSeek V4.1 Flash (`deepseek-flash`) through DeepSeek's official API, at low effort, the board's low column.
- **Octos:** runs headless (`octos chat --json`) through [../harness/octos_harbor.py](../harness/octos_harbor.py), with no step cap. One binary built against glibc 2.31 runs in every task image.
- **Board:** Harness Leaderboard v0.1.10, which v0.1.11 left unchanged for this model. Its trials ran on deepinfra, novita and a self-hosted H100, not on DeepSeek's API, so cache hit rates differ. Compare total tokens and cost, not uncached tokens.

## Scoring

[scripts/analyze.py](scripts/analyze.py) applies the board's rules:

- **Which trials count:**
  - Each task counts its first 3 scored attempts by start time.
  - A trial lost to setup, the network or the model API before the agent could work is `infra`. It is left out and rerun as an extra job, then pooled with its original job.
  - Octos's own stops (`[needs_replan] ...`) are scored like any other trial.
- **What counts as a fail:**
  - A timeout without a reward.
  - A verifier timeout after the tests started: the agent's work hung its own grading.
  - Reaching the answer key, whatever the reward: fetching the task's tests or solution from tbench.ai, marginlab.ai, the Harbor hub, or a GitHub or Hugging Face copy of the task.
- **Cost:** recomputed at the board's price for this model: $0.20, $0.006 and $0.60 per million uncached input, cached input and output tokens.

## Runs

| Date (UTC) | Jobs (`results/<job>.csv`) | What ran | Passed |
|---|---|---|---|
| 2026-11-23 | `octos-tb21-low-a1-*` (+ `a1fix`) | build A: main plus in-flight branches, 1 attempt per task | 69/87 |
| 2026-11-23 | `octos-tb21-low-bk3-*` (+ `bk3fix`) | build B: the same base plus the bench fixes that became [#3369](https://github.com/octos-org/octos/pull/3369)–[#3371](https://github.com/octos-org/octos/pull/3371) and [#3345](https://github.com/octos-org/octos/pull/3345) | 190/261 (72.8%) |
| 2026-11-23 | `octos-tb21-low-ck3-*` (+ `ck3fix1..3`) | build C: B plus an idle-watchdog fix | 186/261 (71.3%) |
| 2026-11-30 | `tb21-{m,s2,s3}-20261130-2232` | targeted A/B, **void as an A/B**: all three binaries held the same code (see below) | — |
| 2026-12-01 | `tb21-{m,s2,s3}-20261201-0225` | targeted A/B of plan steps 2 and 3 | see below |
| 2026-12-01 | `tb21-full-m-*`, `tb21-full-s23-*` | full round: main against main + steps 2 and 3 | 183 vs 197 of 261 |
| 2026-12-01 | `tb21-recheck-{m,s23}-*` | recheck of the two tasks that fell, 6 more trials per arm | see below |

**Binaries**, as SHA-256 prefixes in the `octos_bin_sha` column:

| Build | SHA-256 prefix |
|---|---|
| build A | `9a77b79c0cb4` |
| build B | `281bd39f88ca` |
| build C | `1fc247f7cffb` |
| M: main `731efce5f` + #3345 + #3449 | `c9ef2baf60c1` |
| step 2 only | `5b593d0b333d` |
| step 3 only | `ed6fd28c2d32` |
| M + steps 2 and 3 | `7c180d93e5d8` |

### Plan steps 2 and 3

- **Step 2: images stay where they were first shown.**
  - Before: Octos kept pixels only for the latest batch of images and replaced every older image with "Pixels are NOT in this request; read it again". The model then re-read images in loops; one trial made 476 calls, 440 of them image re-reads. Each swap also rewrote an earlier message, the only thing that broke Octos's prompt cache.
  - After: an image stays on the tool result that first showed it, and a repeat read gets a pointer to that copy. Older images are dropped all at once only after more than 20 distinct images have arrived since the last drop.
  - Merged as [octos#3466](https://github.com/octos-org/octos/pull/3466).
- **Step 3: simplest approach first, plus a progress check.**
  - The system prompt gains: "Start with the simplest approach that could meet the requirements. Build elaborate tooling (search harnesses, parameter sweeps, custom frameworks) only after the direct route has failed. When a test or check reports defects, fix every reported defect before running it again."
  - Every 25 model calls, a short progress note is appended to the newest tool result. It gives calls and minutes so far, and asks the model to switch to the simplest approach if it is not converging, to fix every reported defect before checking again, and to stop once the requirements are met and verified. Appending it there keeps the prompt cache intact.
  - Merged as [octos#3662](https://github.com/octos-org/octos/pull/3662) on 2026-12-03, without its unit test. headless-terminal stays on watch (see below).

### Full round, 2026-12-01

Both arms ran side by side on the same host, 10 trials at a time each. All 522 trials were scored; none was lost to setup, errors or credit.

| Tasks | Trials per arm | Passed, M | Passed, M + steps 2 and 3 | Difference, points (95%) | Calls per trial | $ per trial | Cache breaks |
|---|---|---|---|---|---|---|---|
| All 87 | 261 | 183 (70.1%) | 197 (75.5%) | +5.4 (−1.1 to +11.9) | 28.8 → 25.9 | 0.0275 → 0.0233 | 250 → 3 |
| 14 that read images | 42 | 19 | 25 | +14.3 (0.0 to +31.0) | 51.6 → 43.6 | 0.0539 → 0.0371 | 249 → 2 |
| 73 that read none | 219 | 164 | 172 | +3.7 (−3.7 to +11.0) | 24.4 → 22.6 | 0.0224 → 0.0206 | 1 → 1 |
| 20 medium that read none | 60 | 34 | 43 | +15.0 (−1.7 to +31.7) | 30.5 → 27.9 | 0.0331 → 0.0302 | 0 → 0 |

- **Statistics:** intervals are task-level bootstraps; random draws vary slightly between scripts, so [reports/tb21_full_report_20261201.txt](reports/tb21_full_report_20261201.txt) shows −1.1 to +12.3 for the first row. A cache break is a call whose cached tokens fall more than 256 below the previous call's whole prompt.
- **Image tasks:** build-pov-ray, chess-best-move, code-from-image, extract-moves-from-video, financial-document-processor, gcode-to-text, install-windows-3.11, make-mips-interpreter, path-tracing, path-tracing-reverse, pytorch-model-cli, raman-fitting, sam-cell-seg and video-processing. Their 2 remaining breaks are planned bulk drops in video-processing trials that read more than 20 images.
- **Medium tasks:** tasks that Octos, pi and opencode together passed 30–80% of the time. [scripts/tb21_medium_tasks.py](scripts/tb21_medium_tasks.py) rebuilds the list.
  - Pooled with the targeted runs (240 trials without step 3, 120 with it), step 3 raised their pass rate from 0.60 to 0.74 (+0.14, 95% +0.04 to +0.23).
  - Calls fell only 2.2 per trial (95% −6.3 to +1.7).
- **Against the board:** main is 11th of 13 at 70.1%. With steps 2 and 3, Octos ties Codex for 6th, at the same cost per trial as pi, the cheapest harness. See [reports/tb21_full_board_20261201.txt](reports/tb21_full_board_20261201.txt).
- **Answer key:** one torch-pipeline-parallelism trial with the steps fetched the task's test file from GitHub. It is scored as a fail.

### Two tasks that fell, and the recheck

- **In the full round,** two tasks fell with the steps: headless-terminal from 3/3 to 0/3, and overfull-hbox from 3/3 to 1/3. Neither reads images, so step 3 is the only difference.
- **The recheck,** 6 more trials per arm, gave:
  - overfull-hbox: 6/6 with the steps and 4/5 without, so the full-round drop was noise.
  - headless-terminal: 4 of 9 with step 3 and 9 of 9 without, over both runs. Earlier Octos runs passed it 9 of 10 times.
- **What the failing trials did:** each wrote its own buggy terminal emulator. In 4 the background web server never came up, and in 1 the pyte screen parser crashed. Nothing in them points at step 3's text, and one task this far off can happen by chance among 87. It stays on watch.
- See [reports/tb21_recheck_20261201.txt](reports/tb21_recheck_20261201.txt).

### Targeted A/B, 2026-11-30 and 2026-12-01

- **First attempt, 2026-11-30: void.** The three trees were built one after another into one cargo target directory. Cargo judged freshness by file times, so all three binaries held main's code. A search of the binaries for each change's unique prompt text caught it.
  - The builds now touch their tree first, and each run checks that its binary carries only its own change.
  - These jobs are kept as an A/A/A check of main.
- **Second attempt, 2026-12-01:** M ran the 28 tasks of both sets × 3. Step 2 alone ran 5 image tasks × 6, and step 3 alone ran the 26-task medium set × 3. Baselines pool the fresh M run with the three main-code runs from 2026-11-30. Full numbers are in [reports/tb21_ab_report2_20261201.txt](reports/tb21_ab_report2_20261201.txt).

| Change | Tasks | Trials, base / arm | Pass, base → arm | Calls | $ per trial | Cache breaks per trial |
|---|---|---|---|---|---|---|
| Step 2 | financial-document-processor, install-windows-3.11, gcode-to-text, video-processing, sam-cell-seg | 53 / 30 | 0.48 → 0.50 | 102.6 → 69.7 | 0.100 → 0.054 | 37.4 → 0.2 |
| Step 3 | 23 medium tasks without the image-loop tasks | 207 / 69 | 0.60 → 0.75 (+0.15, 95% +0.03 to +0.27) | 37.6 → 35.8 | 0.044 → 0.042 | 0.3 → 0.3 |

## What the long runs showed (build C)

- **Cache hits:** 98.2% of input tokens. The fixed prefix (system prompt and six tool schemas, about 8.1k tokens) is cached from the first call, even across trials. Shrinking it would save about $0.001 per trial.
- **The long tail:** 34 of 261 trials ran past 60 calls and carried 57% of the cost. On the other trials Octos cost $0.0161 per trial, against $0.0201 for pi and $0.0213 for opencode.
- **Compaction:** context was never compacted and peaked at 200–311k tokens.
- **Model time:** a call took about 1 s, plus 5.2 s per 1,000 output tokens, plus 0.03 s per 10k cached prompt tokens.

The full gap analysis is in [../docs/octos-performance-gaps.md](../docs/octos-performance-gaps.md).

## Files

- **`scripts/`**
  - `run-tb21.sh`: one Harbor job. Set the `JOB`, `N` (trials at once) and `EFFORT` variables; extra arguments go to `harbor run`, for example `-i <task> -k <attempts>` for a rerun.
  - `analyze.py`: scores jobs with the board's rules and compares them with the board. `--gaps` lists tasks Octos fails that most harnesses pass, `--json` writes per-trial data, and `--all-attempts` pools runs. It needs the board's `trials.csv.gz` in `board/`.
  - `ab_report.py`: A/B report against a base. It gives pass rate, calls, cost, cache hit rate, breaks, model minutes, timeouts, image re-reads and task-level bootstraps. Usage: `ab_report.py BASEJOB[,JOB..] ARMJOB[,JOB..]`, with `EXCLUDE=task,..` and `ONLY=task,..`.
  - `tb21_full_tally.py`: verdicts, exceptions, exit codes, binary hashes and lost trials per job.
  - `tb21_task_history.py`: one task's outcomes across the board and every local job.
  - `tb21_medium_tasks.py`: rebuilds the medium task set.
  - `tb21_full_queue.sh`: the full-round queue. It checks each binary's markers, then starts both arms.
- **`analysis/`**
  - `octos_cache_breaks.py`, `tb21_breaks_audit.py`: per-call cache breaks.
  - `octos_cache_hits.py`: per-trial hit rates.
  - `octos_call_latency.py`: model-time fit.
  - `octos_compact_sim.py`: compaction replay.
  - `tb21_img_timeline.py`: image reads per call.
  - `longruns.py`, `trace.py`, `ctxcap.py`: long-run and context-size analysis.
  - `mock_llm.py`, `mock_llm_long.py`, `mock_run.sh`: a scripted fake model endpoint, used to capture the exact requests Octos sends.
  - `ds_image_probe.py`, `ds_image_cache_probe.py`: checks that DeepSeek keeps and caches images from earlier turns.
- **`reports/`:** text outputs of the scripts above for the 2026-12-01 runs.
- **`results/`:** one CSV per job; the columns are described in the [top-level README](../README.md#per-trial-csv-columns).
