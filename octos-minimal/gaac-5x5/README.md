# GAAC tasks: octos --minimal and pi, 5 tasks × 5 runs

Run on 2026-12-11 with the GAAC competition's evaluation runner and grader. GAAC scores an agent by **qualified tasks per GPU-hour**: runs that pass the task's grader, divided by 4 GPUs × the summed wall time of all counted runs. Faster agents score higher at equal quality.

## Setup

- **Model:** Kimi K3.1 Pro (`kimi/k3.1-pro`) through an OpenAI-compatible gateway, the same for all arms.
- **Tasks:** five computation and data-tidying tasks: three finance tasks from the runner's example set (`finance-0001`, `finance-0003`, `finance-0004`) and two local file tasks (`local-csv-0001`, `local-inventory-0001`). The task files belong to the competition and are not published here.
- **Arms,** run one after another, each 5 runs per task:
  - **pi** 1.9.0: `pi -p --mode json --no-session --no-context-files --no-skills --no-extensions --no-mcp --no-prompt-templates --no-themes`, model context 131,072.
  - **octos-minimal:** `octos --minimal --tools bash,read,write,edit --json`, Octos main release build of 2026-12-10 (2.1.0).
  - **octos-minimal-effort-low:** the minimal entry point with `--effort low`, built from the branch of [octos#4175](https://github.com/octos-org/octos/pull/4175) (since merged) as an executable that contains only that entry point. It is a later build than the arm above, so the difference between the two arms is not due to `--effort` alone.
- **Runner options:** `--gpus 4 --repeats 5 --infra-retries 1`; the runner's gateway records every model request.

## Results

| | pi | octos-minimal | octos-minimal-effort-low |
|---|---|---|---|
| Counted runs / qualified | 25 / 25 | 25 / 25 | 24 / 24 |
| Excluded (upstream error) | 0 | 0 | 4 |
| Qualified tasks per GPU-hour [95%] | 7.01 [4.77, 13.05] | 14.28 [12.13, 17.38] | 30.85 [28.01, 33.57] |
| Wall time, mean / median | 128.5 s / 86.1 s | 63.0 s / 55.9 s | 29.2 s / 27.5 s |
| Model requests per run | 5.56 | 4.48 | 3.04 |
| Input tokens, mean / median | 30,822 / 12,154 | 9,144 / 6,459 | 3,518 / 3,645 |
| Output tokens, mean | 2,688 | 1,781 | 671 |
| Cached / input | 78.5% | 68.2% | 60.9% |
| Token cost per run | $0.00268 | $0.00152 | $0.00062 |
| Mean score | 96.0 | 96.8 | 95.8 |

Intervals resample tasks (2,000 draws). Against pi, minimal's mean wall time is 51% lower and its mean input 70% lower; with `--effort low`, wall time is 77% lower at about the same score. The `--effort low` interval overlaps neither of the other two.

Mean wall time per task (seconds) and model requests per run:

| Task | pi | octos-minimal | octos-minimal-effort-low |
|---|---|---|---|
| finance-0001 | 75.7 (4.0) | 52.1 (4.0) | 26.3 (2.5) |
| finance-0003 | 57.2 (3.8) | 44.5 (4.0) | 34.6 (3.8) |
| finance-0004 | 79.1 (3.8) | 66.1 (4.4) | 28.8 (2.8) |
| local-csv-0001 | 211.5 (7.8) | 79.0 (5.0) | 29.4 (3.0) |
| local-inventory-0001 | 218.9 (8.4) | 73.4 (5.0) | 26.3 (3.0) |

The two local file tasks account for most of the difference: pi made about 8 requests on each, minimal 5, minimal with `--effort low` 3.

## Where the time goes

From the gateway's per-request records of an earlier round on the same tasks (10 pi runs, 7 minimal runs), more than 99% of wall time is the model generating. Tool execution plus start-up and shutdown come to about 0.2 s per run for minimal and about 1.6 s for pi. Model time is roughly the first-token wait (5–7 s) × requests + output tokens ÷ generation speed (36–40 tokens/s), and more than half of the output tokens are reasoning. So the two things a harness can change here are the number of requests and the number of output tokens; `--effort low` reduced both.

## What this does not show

1. **The arms ran one after another,** not interleaved, so changes in the endpoint's speed over time are not controlled. The gaps (2× and 4×) are much larger than the spread within an arm, so the direction holds; the exact percentages should not be read as precise.
2. **Four `--effort low` runs were excluded.** The endpoint returned HTTP 429 or 502 and minimal exited with code 1; at that time minimal did not retry failed requests. The runner classified these as infrastructure failures and reran once, so they did not cost score here. Retries on 429, 5xx, timeouts and dropped connections were added afterwards in [octos#4177](https://github.com/octos-org/octos/pull/4177). With the exclusions, `finance-0001` has 4 counted runs in that arm instead of 5.
3. **Five short tasks only.** The tasks are computation and tidying tasks. Whether `--effort low` keeps its score on tasks that need long reasoning is not tested.
4. **`finance-0004` scores 80** in most runs of every arm, from one point where the grader's expected value and all three agents' reading of the task differ.
5. **One model.** The competition's fixed model is DeepSeek V4.1 Flash; whether `--effort low` has the same effect there depends on which reasoning control that endpoint accepts, and is not tested.

## Files

- [data/runs.csv](data/runs.csv): one row per run, including the excluded ones (`counted` = False).
- [scripts/export_runs.py](scripts/export_runs.py): writes that CSV from the runner's `summary.json` files.
- [scripts/summarize.py](scripts/summarize.py): recomputes the tables above from the CSV (`python3 -I scripts/summarize.py`).

The GAAC runner and grader are not public, so the runs themselves cannot be repeated from this repository; the CSV and the summary script can be checked.
