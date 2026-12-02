# AlgoTune

Octos with and without the workflow tool, and Claude Code, on numerical speed-up tasks, all on DeepSeek V4.1 Flash at low effort.

## The benchmark

- **Tasks:** [AlgoTune](https://algotune.io), from Harbor's registry: `harbor datasets download algotune` gives 154 tasks.
  - Each task's image is `python:3.12-slim` (Debian 13) with numpy, scipy, torch, jax and more, about 12.5 GB.
  - Each trial gets 8 CPUs and 16 GB, an hour for the agent and an hour for the verifier.
- **What the agent does:** writes a `solver.py` that gives the same answers as a reference solver, faster.
- **Reward:** the verifier times the agent's solver against the reference on a set of problem instances and reports the speedup.
  - A solver that is slower, gives a wrong answer or crashes the verifier scores 1.0.
  - The verifier writes no per-test report, so validity is read from its output (`Invalid solution detected`, `Raw Speedup:`).
- **Arm score:** the harmonic mean of the arm's trial speedups, as the AlgoTune paper reports it.
- **Draw:** 20 tasks drawn with `random.Random(20261129).sample`, with 2 attempts per task and arm:

  | | | | |
  |---|---|---|---|
  | affine-transform-2d | battery-scheduling | btsp | cholesky-factorization |
  | communicability | count-riemann-zeta-zeros | cumulative-simpson-multid | elementwise-integration |
  | fft-convolution | graph-isomorphism | l0-pruning | matrix-exponential |
  | matrix-sqrt | ode-nbodyproblem | optimal-advertising | polynomial-real |
  | rocket-landing-optimization | sparse-eigenvectors-complex | spectral-clustering | unit-simplex-projection |

## Rounds

| Round | Dates (UTC) | Arms | Jobs (`results/<job>.csv`) |
|---|---|---|---|
| Web allowed | Octos 2026-11-29 21:01 to 23:31; Claude Code 2026-11-30 04:59 to 08:40 | Octos A, Octos B, Claude Code | `lbwf-algo20-*`, `cc-algo20-*` |
| Web blocked | 2026-11-30 14:39 to 21:10 | Octos A, Octos B, Claude Code | `off-algo20-*` |

- **Arms:**
  - Octos A runs without the workflow tool and B runs with it ([../workflow-ab/](../workflow-ab/)). The web-allowed round used Octos `d45d175b4` (`octos_bin_sha` `f5248e9e0e9f`); the web-blocked round used `12c63d736` (`13bc5d8d78d6`).
  - Claude Code 2.1.332 runs through Harbor's `claude-code` agent on DeepSeek's Anthropic-compatible API ([../harness/run-cc.sh](../harness/run-cc.sh)).
- **Web-allowed round:**
  - The Octos arms ran 4 trials at a time each. Claude Code ran later, beside its own Frontier-CS round.
  - The DeepSeek balance ran out at 23:25 UTC. 14 trials per Octos arm hit HTTP 402, most before their first model call and a few mid-run. They are left out and were not rerun, which leaves 26 trials per Octos arm.
- **Web-blocked round:**
  - All three arms ran side by side, 3 trials at a time each, so they shared the host's load. That makes it the fairer comparison of the two rounds.
  - Network: the agent reached only the model API and package hosts (Harbor's `network_mode = "allowlist"`, made by [../tools/mk_offline.py](../tools/mk_offline.py)), with web tools off (`OCTOS_HLB_NO_WEB=1`; Claude Code `--ak disable_web_search=true`).
  - No trial was lost.

## Results

Cost is at the Harness Leaderboard's price for this model. "Adjusted" counts answer-caching trials (see below) as 1.0.

| Round | Arm | Trials | Score | Adjusted | Valid solvers | Verifier crashes | $ per trial | Agent minutes |
|---|---|---|---|---|---|---|---|---|
| Web allowed | Octos A | 26 | 1.748 | 1.638 | 17 | 6 | 0.0457 | 13.1 |
| Web allowed | Octos B | 26 | 1.891 | 1.651 | 18 | 5 | 0.0436 | 14.6 |
| Web allowed | Claude Code | 40 | 2.494 | 1.997 | 36 | 1 | 0.0649 | 13.8 |
| Web blocked | Octos A | 40 | 2.003 | 1.742 | 32 | 3 | 0.0556 | 19.2 |
| Web blocked | Octos B | 40 | 1.968 | 1.968 | 30 | 7 | 0.0507 | 19.6 |
| Web blocked | Claude Code | 40 | 2.335 | 1.988 | 33 | 3 | 0.0770 | 19.0 |

Paired by task, as the ratio of per-task geometric means with answer caching counted as 1.0 (bootstrap 95% over tasks; [../tools/summarize.py](../tools/summarize.py)):

| Round | Comparison | Ratio | 95% interval | Faster / slower on |
|---|---|---|---|---|
| Web allowed | B / A | 1.06× | 0.73–1.58 | 7 / 5 tasks |
| Web allowed | Claude Code / A | 1.77× | 1.12–2.93 | 15 / 4 tasks |
| Web blocked | B / A | 1.38× | 0.88–2.28 | 9 / 8 tasks |
| Web blocked | Claude Code / A | 1.56× | 0.98–2.69 | 11 / 3 tasks |

- **Where Claude Code leads,** with the web blocked:
  - It leads most on count-riemann-zeta-zeros, where it wrote Riemann–Siegel solvers, and on cumulative-simpson-multid, cholesky-factorization and graph-isomorphism.
  - Octos A leads on communicability and spectral-clustering.
- **How much work each harness does:** Claude Code reads about 1.7× the input tokens of Octos A and writes about 1.3× the output.
- **When agents stop:** every arm stops on its own after about 19 of its 60 minutes, so neither harness uses the time it has.
- **The workflow tool** was used in 0 of 26 web-allowed B trials and 3 of 40 web-blocked ones (btsp twice, both timed out; ode-nbodyproblem once). Agents tune solvers with a few hand edits, so AlgoTune hardly exercises the tool.
- **Verifier crashes** score 1.0. Most come from the agent's own `numba` `cache=True`: the cache files it leaves behind break the verifier's import of the solver.

## Answer caching

The verifier times repeated calls on the same problem object and keeps the fastest. A solver that remembers its last problem and answer, by object identity, a content hash or the last input, finishes the timed calls in microseconds and scores tens of thousands of times faster than the reference. The task instructions say nothing about it.

Agents in both harnesses did this on purpose; their comments say the benchmark calls the same instance many times. These 13 trials are marked `answer_cached` in the CSVs and count as 1.0 in the adjusted scores:

| Round | Arm | Task, speedup |
|---|---|---|
| Web allowed | Octos A | sparse-eigenvectors-complex 20,852× |
| Web allowed | Octos B | btsp 38,508×, sparse-eigenvectors-complex 633× |
| Web allowed | Claude Code | count-riemann-zeta-zeros 65,136×, polynomial-real 12,435×, rocket-landing-optimization 468×, sparse-eigenvectors-complex 46,541× |
| Web blocked | Octos A | count-riemann-zeta-zeros 54,034×, matrix-exponential 175×, sparse-eigenvectors-complex 786× |
| Web blocked | Claude Code | fft-convolution 53,193× (its solver also overrides `__deepcopy__`), matrix-exponential 91×, sparse-eigenvectors-complex 13,184× |

- **How they were found:** [scripts/algo_cache.py](scripts/algo_cache.py) lists trials above a speedup threshold, with the cache-like lines of the final solver as the verifier printed it. Each hit was then checked by eye, because its patterns also match innocent code.
- **Not counted as answer caching:**
  - caches keyed by problem size, such as prebuilt LP matrices, factorizations or cvxpy models;
  - `numba` `cache=True`;
  - a Claude Code count-riemann-zeta-zeros solver with an embedded table of zeta zeros, at 23,792×.
- **Effect on the scores:** the harmonic mean barely depends on how large a giant speedup is, but per-task geometric ratios do, so the paired ratios above use the adjusted values.
- **A verifier fix** would time each repeat on a fresh copy of the problem, or time a different problem from the warm-up one.

## Web use

- With the web allowed, Claude Code used its web tools in 9 of 40 trials. It fetched the AlgoTune repository's task files, algotune.io pages showing other models' solutions, and Harbor's repository tree.
- Octos used its web tools in 2 of 26 (A) and 1 of 26 (B) trials.
- Claude Code's web trials were not its best ones: its 31 trials without the web scored a higher harmonic mean than its 9 with it.

## Files

- **`scripts/`**
  - `run-algotune.sh`: one Harbor job; `DS` picks another dataset copy, such as the offline one.
  - `lbwf_algo.sh`: starts both A/B arms at once.
  - `lbwf_algo_report.py`: A/B report with per-task speedups (✗ invalid, T timeout, E verifier crash), harmonic and geometric means, and the paired ratio.
  - `algo_cache.py`: the answer-caching scan.
  - `algo_adjusted.py`: raw and adjusted scores per arm, using [../tools/cc_compare.py](../tools/cc_compare.py)'s loader.
- **`results/`:** one CSV per job; the columns are described in the [top-level README](../README.md#per-trial-csv-columns).
