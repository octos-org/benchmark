# GAAC public debugging set: octos --minimal and pi, 12 tasks × 1 run

Run on 2026-12-10 and 2026-12-11 with the GAAC competition's evaluation runner, and graded by the competition's public grading service. The set is the competition's public debugging set: 8 finance tasks (`finance-0201` to `finance-0208`) and 4 deep-research tasks (`deep-research-0201` to `deep-research-0204`). The task text and materials belong to the competition and are not published here.

## Setup

- **Model:** Qwen4-35B-A3B (`Qwen4-35B-A3B-UD-Q6_K_XL`), a local deployment, over the Anthropic Messages protocol for both arms, context 131,072 tokens, no reasoning setting.
- **Arms,** started together for each task, with the order swapped between tasks:
  - **octos-minimal:** Octos main `cd8d7794`, the minimal entry point built as its own executable, `--tools bash,read,write,edit --context-window 131072 --json`.
  - **pi** 1.9.1: `pi -p --mode json --no-session --no-context-files --no-skills --no-extensions --no-mcp --no-prompt-templates --no-themes`.
- **Limits:** 2,700 s per finance task, 3,600 s per deep-research task, as published for the set. At most 4 runs at a time across both arms.
- **Tasks:** each finance task has six phases and asks for `phase-01/` … `phase-06/`, each holding `workbook.xlsx` and `summary.md` (12 files). Each deep-research task asks for `report.md`. The grading service scores 0–100; the pass line is 60.
- **Upstream errors:** a forwarding layer in front of the model retried HTTP 429, 5xx and 529 and failed connections, the same for both arms, before any byte reached the agent. It was added on 2026-12-11; runs before that had no such layer.
- **Rounds:** three rounds were planned. Both arms had no passing run in round 1, so the set was closed after round 1 and these 24 runs are the result.

## Results

| | octos-minimal | pi |
|---|---|---|
| Runs passing (score ≥ 60) | 0 / 12 | 0 / 12 |
| Finance: all 12 files delivered | 0 / 8 | 7 / 8 |
| Deep research: report delivered | 0 / 4 | 1 / 4 |
| Graded runs, nonzero score | 0, 0 | 7, 1 |
| Hit the time limit | 6 | 3 |
| Exited early with code 1 | 3 | 0 |
| Finance, mean requests per run | 200 | 80 |
| Finance, mean input tokens per run | 15.1M | 5.2M |
| Finance, mean output tokens per run | 194k | 106k |

Finance means leave out the one minimal run that ended at its first request. Cached tokens were about 96–97% of input for both arms.

- **pi's only nonzero score** is `finance-0206`, 29.52. Its other five graded finance runs scored 0: the grader's basic check on the phase-1 deliverables failed. Its one delivered deep-research report scored 0. Its `finance-0202` upload was refused by the grading service as too large.
- **minimal delivered nothing gradable.** On none of the 8 finance tasks did it create the `phase-NN/` folders the task asks for; where it wrote output, the files were at the top of the working directory or under names of its own. All 4 deep-research runs hit the time limit before writing `report.md`.
- **minimal exited early three times,** each on an endpoint error, ending with code 1 because it did not retry then: `finance-0201` and `finance-0202` after HTTP 529 (overloaded) more than 20 minutes in, and `finance-0205` at its first request, on a connection reset while the forwarding layer was being switched. pi, which retries on its own, had none. Retries in minimal were added later in [octos#4177](https://github.com/octos-org/octos/pull/4177).

## What this shows and what it does not

- **This model cannot pass these tasks** with either harness, so the set does not compare answer quality. It shows process differences: whether the required files are delivered, how much is spent, and how runs end.
- **One run per task.** On the finance tasks pi delivered the required files on 7 of 8 tasks and minimal on none, a difference in following the task's output layout. minimal also used about 2.5 times the requests and about 3 times the input tokens per finance run.
- **The runner marked two pi finance runs (`finance-0201`, `finance-0203`) as infrastructure,** because one model request lacked its cached-token count. They ran to the end and were graded; they are kept in the table.
- **The grading service paused for about five and a half hours** on 2026-12-11; runs submitted during the pause were regraded afterwards. pi's `finance-0202` upload was refused when regraded; whether the pause played a part is not known.
- **Both arms are on builds of 2026-12-10/11.** Later Octos changes are not reflected.

## Files

- [data/runs.csv](data/runs.csv): one row per run: the runner's class, exit code, time, requests and tokens, deliverables and grade.
- [scripts/export_runs.py](scripts/export_runs.py): writes that CSV from the runner's `summary.json` files and the grading results.
- [scripts/summarize.py](scripts/summarize.py): recomputes the table (`python3 -I scripts/summarize.py`).

The GAAC runner is not public, so the runs cannot be repeated from this repository; the CSV and the summary can be checked.
