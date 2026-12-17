# Terminal-Bench 4.1.0: octos --minimal and pi (Qwen4-35B-A3B)

Dated record, 2026-12-17. 126 runs (63 tasks × 2 arms); 4 tasks dropped for both arms, leaving 59 paired tasks.

## Summary

- **Pass rates are low for both arms, and the difference is not significant.** octos --minimal passed 0/59 (95% CI 0–6.1%); pi passed 1/59 (0.3–9.0%). Exact McNemar test on paired tasks: 0 vs 1 discordant, p = 1.0. The one pass was pi on `wal-recovery-ordering` (827 s, 94 requests).
- **This model rarely solves these tasks in this setup** (Q6_K_XL quantization, one hour per task, which is 1/8 of the official limit). The run therefore cannot separate the two agents on task-solving ability. What it does show is how they behave and what they consume.
- **Behaviour differs:**
  - octos used the full time limit more often: 45/59 timeouts, against 33/59 for pi.
  - pi more often finished early with a wrong answer: 25/59, against 6/59 for octos.
  - octos sent more requests and more input tokens: a mean of 453 requests and 28.2M input tokens per task, against 296 and 20.3M for pi. octos sent more requests than pi on 41 of the 59 tasks.
- **octos exited with an error 8 times; pi did not.** Causes: input above the model's context limit, a 300-second client read timeout while the proxy was retrying the upstream, empty model responses, and an empty compaction summary. See [Outcomes](#outcomes).

## Setup

| Item | Setting |
|---|---|
| Benchmark | Terminal-Bench 4.1.0 (harbor-framework/terminal-bench, released 2026-11-03, 66 public tasks), Harbor 0.28.0 |
| Tasks | The runner has no GPU, so the 63 CPU tasks (all except fp8-rmsnorm-gemm, jax-speedrun-gpu, math-eval-grader). 4 of these could not start in one arm and were dropped for both, leaving 59 |
| Model | Qwen4-35B-A3B-UD-Q6_K_XL through an upstream API forwarding service, same for both arms |
| octos | octos-org/octos main `cd8d7794`, built statically with the `minimal` feature; `--tools bash,read,write,edit --context-window 131072 --json`, other settings default |
| pi | @earendil-works/pi-coding-agent 1.9.1 (latest on npm), Harbor's built-in pi adapter, `context_window=131072`, other settings default |
| Time limit | 3600 s per task for both arms (official 28800 s × 0.125); other timeouts as official |
| Concurrency | Both arms go through the same recording proxy, with at most 4 model requests in flight. The two arms of a task sit next to each other in the queue, alternate which goes first, and run in the same period |
| Retries | The proxy retries 429, 5xx and connection errors for both arms the same way (up to 8 times, backoff 5·2^n s capped at 60 s), before the first byte is returned |
| Sampling | Each harness's own defaults, not aligned: octos sends temperature=0 and no max_tokens; pi sends max_tokens=16384 and no temperature |
| Runner | Cloud VM, no GPU, Docker |

## Results (59 paired tasks)

| | octos --minimal | pi |
|---|---:|---:|
| Passed | 0/59 (0%) | 1/59 (1.7%) |
| 95% CI (Wilson) | 0–6.1% | 0.3–9.0% |
| Wall time per task, mean / median (s) | 3031 / 3600 | 2746 / 3600 |
| Finished before the time limit | 14 | 26 |
| Requests per task, mean / median | 453 / 407 | 296 / 232 |
| Requests, total | 26,703 | 17,459 |
| Input tokens per task, mean / median | 28.23M / 25.83M | 20.26M / 14.40M |
| Input tokens, total | 1,665.8M | 1,195.2M |
| Output tokens per task, mean / median | 149,495 / 109,327 | 128,178 / 95,656 |
| Output tokens, total | 8.82M | 7.56M |
| Cached tokens | not returned by the upstream | same |
| Mean input / output tokens per request | 62,384 / 330 | 68,458 / 433 |
| Largest single-request input, median / max | 111,057 / 155,252 | 114,592 / 120,245 |
| Tasks with a request above the 131,072-token window | 13 | 0 |
| Requests retried by the proxy, then succeeded | 133 | 149 |

Wall time is the agent execution time recorded by Harbor (environment build and grading excluded). Tokens and requests come from the proxy's per-request log within each run's agent execution window.

## Outcomes

| Outcome | octos --minimal | pi |
|---|---:|---:|
| Passed | 0 | 1 |
| Timed out (used all 3600 s) | 45 | 33 |
| Finished, wrong answer | 6 | 25 |
| Agent exited with an error | 8 | 0 |

The 8 octos error exits:

| Cause | Count | Tasks |
|---|---:|---|
| Input above the model limit of 163,840 tokens; upstream returned 400 | 2 | data-anonymization, glycan-ms2-elucidation |
| Upstream overloaded (529); while the proxy was retrying, octos's 300 s streaming read timeout expired and octos exited | 2 | freecad-spring-clip, ontology-kg-querying |
| Empty model response | 2 | music-harmony, photonic-waveguide-routing |
| Empty summary returned during context compaction | 1 | layout-config-recreation2 |
| Upstream inference engine error inside the stream | 1 | sound-change-cascade |

Notes:

- In sound-change-cascade the engine error arrived at about minute 57, at the same moment for both arms. pi then finished and was graded wrong; octos exited. The effect is symmetric and covers at most the last 3 minutes, so the run is counted as it ended.
- In freecad-spring-clip and ontology-kg-querying, pi hit the same upstream overload in the same period but waited for the retry. octos --minimal does no model-request retries of its own, and its 300 s streaming read timeout is shorter than the proxy's total retry wait. This is a difference in how the two handle an unstable upstream, and the runs are counted as they ended.
- On 13 tasks octos sent a request above the configured 131,072-token window, and on 2 of them the input passed the model limit and octos exited. octos's context compaction did not keep input within the configured window on long tasks. pi's largest input stayed at or below 120,245.

## Dropped tasks

Rule: if either arm's agent cannot start, the task is dropped for both.

| Task | Reason |
|---|---|
| medical-claims-processing | Needs the task's browser MCP server. octos --minimal does not support MCP; Harbor's pi MCP adapter supports pi 0.84.1–0.86 only, not 1.9.1 |
| cumulative-layout-shift | The task configures a skills directory; octos --minimal does not support skills |
| risk-scorer-replay, rs-archive-clone | The task image runs as user `nobody`; Harbor's pi adapter cannot set permissions on the config file it writes, and pi fails to start |

## Upstream outages and reruns

The upstream API forwarding service went down several times during the run. Affected runs were discarded and the whole pair rerun.

- **Rule, same for both arms:** if any model request in a run's agent execution window finally returned a status of 499 or above (retries exhausted), the run is treated as affected by the outage and both arms of that task are rerun.
- **2026-12-11 22:00 to 12-12 01:48 UTC:** Cloudflare returned 521/525 throughout; 20 pairs discarded and rerun.
- **2026-12-14 10:21 to 12:27 UTC:** 521 throughout, plus one upstream 499; 15 pairs discarded again and rerun.
- **2026-12-16 12:52 to 18:45 UTC:** the forwarding service was down. The run scheduler now checks upstream health and pauses, so no new runs were discarded, except production-planning, whose pair received a 502 as the outage began and was rerun.
- **Final data:** a recheck with the outage script found no affected runs among the 126. The discarded runs are kept by the authors and available on request.

## Limitations

- **Shortened time limit.** One hour per task is 1/8 of the official 8 hours. octos and pi used the full hour on 45 and 33 tasks; results under the official limit may differ.
- **Sample size.** With 59 tasks and pass rates near zero, statistical power is very low. These results cannot say which agent solves more tasks with this model; that needs a stronger model or a longer time limit.
- **Different sampling defaults.** temperature and max_tokens differ between the arms; each ran with its own defaults.
- **No cache comparison.** The upstream does not return cached_tokens.
- **The agent could reach the proxy.** The proxy address was reachable from inside the task container. In pretrain-shard-corruption, pi requested paths such as `/health` on the proxy and got 404; this did not affect model requests or grading.
- **Training data.** The forwarding service logs all requests. Terminal-Bench asks that its tasks stay out of training data, so these logs should be excluded from any training set.

## Files

- [`data/per_task.csv`](data/per_task.csv): all 126 runs, one row each, including the dropped tasks. Columns: `task`, `arm`, `passed`, `reward`, `cls` (outcome class), `wall` (agent execution seconds), `trial_wall` (whole trial seconds), `requests`, `inp`, `out`, `cached` (input, output and cached tokens), `max_prompt` (largest single-request input), `llm_err` (requests that finally failed), `retries` (requests retried then succeeded), `exc` (Harbor exception), `agent_rc` (agent exit code).
- [`data/summary.json`](data/summary.json): the summary statistics.
- [`scripts/summarize.py`](scripts/summarize.py): recomputes every number in the results and outcome tables from the CSV: `python3 -I scripts/summarize.py`.
- Per-request logs, raw Harbor results, the discarded-run archive and the run scheduler are not published here; they are kept by the authors and available on request.
