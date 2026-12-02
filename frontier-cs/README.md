# Frontier-CS

Octos with and without the workflow tool, and Claude Code, on open-ended algorithmic problems, all on DeepSeek V4.1 Flash at low effort.

## The benchmark

- **Problems:** [Frontier-CS](https://github.com/FrontierCS/Frontier-CS)'s algorithmic track, from Harbor's registry: `harbor datasets download yanagiorigami/frontier-cs` gives 172 problems. The judge mounts each problem's data from a checkout of the Frontier-CS repository at commit `61bfa6dd`.
- **Task:** the agent writes `/app/solution.cpp`. No test data is given, so the agent has to make its own tests, for example by checking against a brute-force solution.
- **Score:** the judge's score × 100, which is the share of test cases passed. Some problems have a special judge that gives partial credit per case. The judge limits CPU time and wall time per case, so CPU contention between trials barely moves scores.
- **Draw:** 20 problems drawn with seed 20261129: 5, 158, 113, 54, 11, 151, 120, 68, 243, 6, 25, 175, 50, 14, 85, 145, 187, 183, 27 and 249.
- **Attempts and time:** 2 attempts per problem and arm, and 30 minutes per trial (`--agent-timeout-multiplier 0.16666667` on the task's 3 hours). Many trials run until the time limit; the verifier then scores whatever solution is there.

## Running it locally

[scripts/fcs_localize.py](scripts/fcs_localize.py) makes a local copy of the downloaded dataset in which every trial uses one prebuilt judge image instead of building the judge from the 2.1 GB repository each time.

- **Judge image:** built from a filtered copy of the repository's judge folder. Upstream's `npm install -g npm@latest` fails on the image's Node 20, so npm is pinned to 10.
- **Judge output:** the localized judge writes its detail to `judge_result.json`. Upstream writes it to `reward.json`, which Harbor 0.24 rejects because it holds non-numeric values; with no `reward.json`, Harbor reads the score from `reward.txt`.
- **Containers:** the task container runs as `linux/amd64`. CPUs, memory and judge workers are set per host.

| | 2-CPU round | 8-CPU rounds |
|---|---|---|
| Host | Apple-silicon Mac, colima VM with Rosetta (10 CPUs, 20 GB) | x86_64 Linux, 72 vCPUs |
| Task container | 2 CPUs, 4 GB, amd64 through Rosetta | 8 CPUs, 16 GB |
| Judge | native arm64, 4 workers | native amd64, 8 workers |
| Script | `run-frontiercs-colima.sh`, `lbwf_fcs.sh` | `run-frontiercs.sh`, `lbwf_fcs_ec2.sh` |

On the Mac, the judge compiles for arm64 while the agent tests on x86, so the platforms differ in `char` signedness and `long double`. Both arms share that, so the A/B stands, but the 2-CPU scores do not compare with the 8-CPU ones.

## Rounds

| Round | Dates (UTC) | Arms | Jobs (`results/<job>.csv`) |
|---|---|---|---|
| 2 CPUs | 2026-11-29 21:50 to 2026-11-30 03:56 | Octos A, Octos B | `lbwf-fcs20-*`, plus `lbwf-fcs20r-*` |
| 8 CPUs, web allowed | 2026-11-30 00:58 to 08:57 | Octos A, Octos B, Claude Code | `lbwf-fcs8-*`, `cc-fcs8-*` |
| 8 CPUs, web blocked | 2026-11-30 08:57 to 22:18 | Octos A, Octos B, Claude Code | `off-fcs8-*` |

- **Arms:**
  - Octos A runs without the workflow tool and B runs with it. Both use the same binary; see [../workflow-ab/](../workflow-ab/).
  - The 2-CPU round used `d45d175b4` (`octos_bin_sha` `f5248e9e0e9f`). The 8-CPU rounds used `12c63d736` (`13bc5d8d78d6`), which adds the CPU-count fix described below.
  - Claude Code 2.1.332 runs through Harbor's `claude-code` agent on DeepSeek's Anthropic-compatible API ([../harness/run-cc.sh](../harness/run-cc.sh)).
- **2-CPU round: lost trials.** The first job lost 26 A and 27 B trials when the DeepSeek balance ran out. Every call then returned HTTP 402, and those trials are left out. The lost task-attempts were rerun as `lbwf-fcs20r-*` and pooled, so each arm has 40 scored trials.
- **Web-blocked round:**
  - **Network:** the agent's network reached only the model API and package hosts (Harbor's `network_mode = "allowlist"`, made by [../tools/mk_offline.py](../tools/mk_offline.py)), and the web tools were off: `OCTOS_HLB_NO_WEB=1` for Octos, and `--ak disable_web_search=true` for Claude Code, whose search otherwise runs on DeepSeek's servers and ignores the container's network.
  - **Judge networking:** under the allowlist, the judge container lost its own address, so [scripts/judge_net.py](scripts/judge_net.py) gives it explicit networking.
  - **Lost trials:** 14 Octos trials (A 8, B 6) never started, because `apt-get update` in setup hung during an Ubuntu archive outage. They were rerun as `off-fcs8-{a2,b2}-*`. Claude Code is preinstalled in the image, so its setup needs no apt and it lost none.

## Results

Each arm has 40 scored trials, 2 per problem. Cost is at the Harness Leaderboard's price for this model.

| Round | Arm | Mean score | Scored above 0 | Timeouts | Trials using the workflow tool | $ per trial |
|---|---|---|---|---|---|---|
| 2 CPUs | Octos A | 38.4 | 34 | 10 | — | 0.0725 |
| 2 CPUs | Octos B | 40.1 | 32 | 9 | 7 | 0.0865 |
| 8 CPUs, web allowed | Octos A | 38.7 | 32 | 8 | — | 0.0863 |
| 8 CPUs, web allowed | Octos B | 36.9 | 30 | 13 | 4 | 0.1128 |
| 8 CPUs, web allowed | Claude Code | 50.2 | 39 | 17 | — | 0.1058 |
| 8 CPUs, web blocked | Octos A | 37.3 | 34 | 14 | — | 0.0922 |
| 8 CPUs, web blocked | Octos B | 41.0 | 34 | 14 | 6 | 0.1000 |
| 8 CPUs, web blocked | Claude Code | 40.9 | 35 | 18 | — | 0.1206 |

Paired by problem (difference of per-problem means, bootstrap 95% over problems; [../tools/summarize.py](../tools/summarize.py)):

| Round | Comparison | Difference, points | 95% interval | Ahead / behind on |
|---|---|---|---|---|
| 2 CPUs | B − A | +1.7 | −8.8 to +12.6 | 8 / 8 |
| 8 CPUs, web allowed | B − A | −1.8 | −10.8 to +7.6 | 4 / 10 |
| 8 CPUs, web allowed | Claude Code − A | +11.5 | +3.5 to +20.9 | 10 / 2 |
| 8 CPUs, web blocked | B − A | +3.6 | −2.4 to +11.3 | 7 / 7 |
| 8 CPUs, web blocked | Claude Code − A | +3.5 | −3.7 to +10.5 | 11 / 5 |

**Scoring note:** a 2-CPU B trial, `frontier-cs-151__4LQ2XuU`, hit the verifier's time limit after the judge had written its score of 0.505. It counts here, as in [../tools/cc_compare.py](../tools/cc_compare.py), which reads `reward.txt` when `result.json` has no reward. The first report for that round scored it 0 and gave B 38.8 and B − A +0.4.

## What the rounds showed

- **Claude Code's lead with the web allowed came from looking answers up.**
  - **Who searched:** with the web allowed, Octos used its web tools in 19 (A) and 16 (B) of 40 trials, and Claude Code in 22. Both searched for the original contest problems behind Frontier-CS's problems and fetched editorials and accepted code. Examples: IOI 2025, SEERC 2024 and Google Code Jam 2020 solutions, and Codeforces and cnblogs write-ups.
  - **When the web was blocked,** Claude Code's score fell from 50.2 to 40.9, while Octos A went from 38.7 to 37.3 and B from 36.9 to 41.0.
  - **Where Claude Code lost most,** as per-problem means with the web allowed and then blocked:

    | Problem | Allowed | Blocked |
    |---|---|---|
    | 14 | 57.5 | 16.7 |
    | 11 | 75.2 | 37.9 |
    | 68 | 60.1 | 24.1 |
    | 113 | 60.2 | 30.1 |
    | 145 | 30.1 | 0 |

  - **Agents also fetch from the shell,** with `curl` and the like. Turning the web tools off is not enough without a network block.
- **The allowlist leaked once.** In the web-blocked round, Claude Code trial `frontier-cs-145__qFyELFi` sent `curl --resolve pypi.org:443:<ip> -H "Host: <other site>"`.
  - Harbor's egress proxy routes by TLS server name, so PyPI's CDN edge served other sites on the same CDN: raw.githubusercontent.com, `*.github.io` and deb.debian.org.
  - It found nothing about the task and scored 0, so no score changed.
  - Future rounds should allow only the model API during the agent phase and install packages into the image.
- **CPU counts.**
  - **2-CPU containers:** `nproc` reported the VM's 10 CPUs. The two takeovers in the first 2-CPU job both asked for 10 jobs at a time, so each job got a fifth of a core and time-limited searches failed.
  - **The fix:** `12c63d736` makes the tool state the CPUs its jobs get and warn when asked for more. With it, every 8-CPU takeover stayed within the quota.
  - **8 CPUs invite threads:** multithreaded solutions crash in the judge's sandbox, which has its own process limit, with `std::system_error: Resource temporarily unavailable`. This hit one trial in each Octos arm of the web-allowed round.
- **Cost:** Octos B and Claude Code use more input per trial than Octos A. Web-blocked input per trial was about 4.4M tokens for A, 5.0M for B and 6.1M for Claude Code.

## Files

- **`scripts/`**
  - `fcs_localize.py`: builds the localized dataset. Usage: `fcs_localize.py <dataset> <out> <judge image> [--judge-platform] [--judge-workers] [--cpus] [--memory-mb]`.
  - `judge_net.py`: the judge networking fix for allowlist runs.
  - `run-frontiercs.sh`, `run-frontiercs-colima.sh`: one Harbor job on each host. `AGENT=oracle` runs the reference solution; only problem 0 has one.
  - `lbwf_fcs.sh`, `lbwf_fcs_ec2.sh`: start both A/B arms at once.
  - `lbwf_fcs_rerun.sh`: reruns lost trials arm by arm.
  - `lbwf_fcs_report.py`: the A/B report: per-problem scores, the judge's verdicts and the paired comparison.
  - `colima-host-setup.sh`: installs lima, colima, the Docker CLI and uv on an Apple-silicon Mac without sudo.
- **`results/`:** one CSV per job; the columns are described in the [top-level README](../README.md#per-trial-csv-columns).
