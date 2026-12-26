# Octos benchmarks

Same-model benchmark runs of [Octos](https://github.com/octos-org/octos) on DeepSeek V4.1 Flash, from 2026-11-23 to 2026-12-01:

- **Terminal-Bench 2.1,** scored the way the [Harness Leaderboard](https://huggingface.co/spaces/joelniklaus/harness-leaderboard) scores it, so Octos can be placed among the 12 harnesses on the board.
- **Frontier-CS and AlgoTune,** with Claude Code run on the same model, the same tasks and the same machine.
- **A/B tests of Octos changes:** a workflow tool that runs many jobs in parallel, an image-handling fix, and a progress check.
- **GAAC-PPTX-Editable v1 ([gaac-pptx/](gaac-pptx/), [HTML spec](gaac-pptx/index.html)):** a 16-slide industrial editable-PPTX reconstruction benchmark (KDN Hard-8 + AgentOS Hard-8) with deterministic OOXML L1 + anti-raster-cheat hard gates, decoupled blind VLM L2 visual judging, L3 efficiency metrics, and GAAC certification tiers.
- **GAAC-DeepResearch v1 ([gaac-deep-research/](gaac-deep-research/), [HTML spec](gaac-deep-research/index.html)):** a contestant-facing, agent-agnostic open-web deep-research competition standard (Track A `asml-supply-chain` panorama + Track B `asml-neways-deepdive` bilateral due diligence & entity disambiguation) with 6 deterministic L1 + headless-Chrome SVG `getBBox()` hard gates (55%), decoupled cross-family blind L2 review (45%), L3 efficiency/search-backend parity, and GAAC certification tiers.
- **GAAC-Multimodal-OASP v1 ([gaac-multimodal-oasp/](gaac-multimodal-oasp/), [HTML spec](gaac-multimodal-oasp/index.html)):** an engine-agnostic, accelerator-agnostic, and agent-agnostic multimodal co-serving & OASP QoS soaking competition standard (Track A `oasp-qos-core`: dynamic priority isolation, live `/v1/oasp/reprioritize`, HBM KV pin survival under churn, and Host RAM L2 KV bit-exact cross-replica hydration; Track B `multimodal-5model-soak`: ≥180s simultaneous lossless LLM + resident TTS/ASR + high-res Image Diffusion + Video DiT soaking with concurrent `C=1/C=4` real Coding Agents), deterministic hard gates & scorer, neutral adapters, and verified Ascend 910B1 baselines.

`octos --minimal`, the small four-tool entry point, is compared with pi in [octos-minimal/](octos-minimal/), on other models and dates; that folder is updated as runs finish.

The repository holds numbers and code: one CSV row per trial (about 2,300 trials), the scripts that ran and scored them, and the reports. Agent transcripts and the solutions agents wrote are left out; see [What is not here](#what-is-not-here).

The list of known Octos weaknesses these runs found, and the plan to fix them, is in [docs/octos-performance-gaps.md](docs/octos-performance-gaps.md).

## Setup common to every run

- **Model:** DeepSeek V4.1 Flash (`deepseek-flash`) through DeepSeek's official API, at low reasoning effort.
- **Runner:** [Harbor](https://github.com/harbor-framework/harbor) 0.24 with Docker, on one x86_64 Linux host (72 vCPUs). One Frontier-CS round ran on an Apple-silicon Mac under colima.
- **Harnesses:**
  - Octos runs headless through the adapter in [harness/octos_harbor.py](harness/octos_harbor.py), with no step cap.
  - Claude Code 2.1.332 runs through Harbor's own `claude-code` agent, pointed at DeepSeek's Anthropic-compatible API with every model slot set to `deepseek-flash` ([harness/run-cc.sh](harness/run-cc.sh)).
- **Cost:** every cost is priced at the Harness Leaderboard's rates for this model, so it compares with the board: $0.20 per million uncached input tokens, $0.006 per million cached input tokens and $0.60 per million output tokens. DeepSeek's own off-peak list price ($0.15 / $0.003 / $0.60) is also in the CSVs.
- **Statistics:** differences are paired by task, with bootstrap 95% intervals over tasks.

## Results

[tools/summarize.py](tools/summarize.py) recomputes the scores, costs and paired comparisons below from the CSVs. The cache-break and per-task-group figures for Terminal-Bench come from the [Terminal-Bench reports](terminal-bench-2.1/reports/), which were made from the trial logs.

### Terminal-Bench 2.1

87 tasks × 3 attempts each. The board's 12 harnesses also run DeepSeek V4.1 Flash at low effort (Harness Leaderboard v0.1.10), but on other providers (deepinfra, novita and a self-hosted H100).

| Octos | Passed | Cost per trial | Calls per trial | Place among 13 |
|---|---|---|---|---|
| Build B, 2026-11-23 | 190/261 (72.8%) | $0.0317 | 30.4 | 9th, level with deepseek-harness |
| Build C, 2026-11-23 | 186/261 (71.3%) | $0.0324 | 32.6 | 11th |
| main, 2026-12-01 | 183/261 (70.1%) | $0.0275 | 28.8 | 11th |
| main + plan steps 2 and 3, 2026-12-01 | 197/261 (75.5%) | $0.0233 | 25.9 | 6th, level with codex; as cheap as pi, the cheapest on the board |

- **The board, for reference** (pass rate; cost per trial from $0.023 for pi to $0.041 for mini-swe-agent): kimi-code 77.4%, fx 76.6, opencode 76.6, mini-swe-agent 76.2, grok-build 75.9, codex 75.5, claude-code 73.2, pi 73.2, deepseek-harness 72.8, qwen-code 72.4, hermes 67.0, openclaw 64.4.
  - None of the top six's leads over Octos with steps 2 and 3 is statistically significant.
  - Octos with the steps is significantly ahead of hermes and openclaw.
- **Step 2** keeps every image on the message that first showed it, instead of swapping older images for a "read it again" note. That note caused re-read loops and was Octos's only prompt-cache breaker. It is merged as [octos#3466](https://github.com/octos-org/octos/pull/3466).
- **Step 3** tells the model to start with the simplest approach that could work, and adds a progress note every 25 model calls. It is merged as [octos#3662](https://github.com/octos-org/octos/pull/3662), without its unit test, which main's CI rules no longer allow to grow.
- **Steps 2 and 3 against main:**
  - Passes rose by 5.4 points (95% interval −1.1 to +11.9).
  - Cost per trial fell 15%.
  - Prompt-cache breaks fell from 250 to 3.
  - On the 14 tasks that read images, passes went from 19/42 to 25/42 and cost fell 31%.
  - On 20 medium-difficulty tasks that read no images, step 3 raised the pass rate from 0.60 to 0.74, pooled over 360 trials (95% +0.04 to +0.23).

Details are in [terminal-bench-2.1/](terminal-bench-2.1/).

### Frontier-CS

20 algorithmic problems × 2 attempts, scored 0–100 by the problems' own judge, with 30 minutes per trial.

| Round | Octos | Octos + workflow tool | Claude Code |
|---|---|---|---|
| 2 CPUs per trial | 38.4 | 40.1 | — |
| 8 CPUs, web allowed | 38.7 | 36.9 | 50.2 |
| 8 CPUs, web blocked | 37.3 | 41.0 | 40.9 |

With the web allowed, both harnesses looked up the original contest problems and fetched editorials or accepted code, and Claude Code gained much more from it: paired by task it led Octos by 11.5 points (95% +3.5 to +20.9). With the web blocked, the three arms are level: Claude Code minus Octos is +3.5 points (95% −3.7 to +10.5). Details are in [frontier-cs/](frontier-cs/).

### AlgoTune

20 tasks × 2 attempts. The score is the speedup of the agent's solver over the reference solver, averaged by harmonic mean. A slower, invalid or crashed solver scores 1.0.

| Round | Octos | Octos + workflow tool | Claude Code |
|---|---|---|---|
| Web allowed (Octos arms: 26 usable trials each) | 1.75 (1.64) | 1.89 (1.65) | 2.49 (2.00) |
| Web blocked | 2.00 (1.74) | 1.97 (1.97) | 2.34 (1.99) |

- **In brackets:** the score with solvers that remember answers between the verifier's repeated calls counted as 1.0.
- **Lost trials:** the first round lost 14 trials in each Octos arm when the DeepSeek account ran out of credit.
- **The remaining gap:** with answer-caching trials counted as 1.0, Claude Code's solvers are, per task, 1.77× as fast as Octos's (arm A) with the web allowed (95% 1.12–2.93) and 1.56× with it blocked (95% 0.98–2.69). AlgoTune is the one benchmark where Claude Code still looks ahead, though the offline interval just reaches 1.

Details are in [algotune/](algotune/).

### Workflow tool A/B

The workflow tool is an experimental Octos tool that runs a script of many shell jobs in parallel. It is not merged. This A/B ran on Terminal-Bench tasks.

| Round | Octos | Octos + workflow tool |
|---|---|---|
| overfull-hbox, 16 trials per arm | 15/16 | 16/16 |
| 4 hard tasks × 4 | 11/16 | 8/15 |
| 5 tasks × 4, after design review | 10/20 | 11/20 |

The tool made no measurable difference here or on Frontier-CS and AlgoTune; the model rarely chose it. Details are in [workflow-ab/](workflow-ab/).

## Measurement traps we hit

Each of these bent a comparison at least once.

1. **Agents look answers up online.**
   - **Frontier-CS:** both harnesses fetched contest editorials and accepted code.
   - **AlgoTune:** Claude Code fetched other models' published runs.
   - **Terminal-Bench:** six Octos trials, across all runs, fetched a task's tests or solution online, for example from a GitHub copy of Terminal-Bench. They are scored as fails, as on the board.
   - **How to run offline:** use Harbor's network allowlist (`[agent] network_mode = "allowlist"`) with only the model API and package mirrors allowed ([tools/mk_offline.py](tools/mk_offline.py)), and turn the web tools off: `OCTOS_HLB_NO_WEB=1` for Octos and `--ak disable_web_search=true` for Claude Code.
2. **The allowlist leaks through a CDN.** Harbor's egress proxy routes by TLS server name. One trial sent `curl --resolve pypi.org:443:<ip> -H "Host: <other site>"` and reached other sites on PyPI's CDN. Install packages into the image instead of allowing public CDN hosts.
3. **AlgoTune rewards remembering answers.** The verifier times repeated calls on the same problem, so a solver that caches its last answer scores up to 65,000×. Both harnesses wrote such solvers on purpose. Report scores both raw and with those trials counted as 1.0; [algotune/scripts/algo_cache.py](algotune/scripts/algo_cache.py) finds them.
4. **Setup can fail before the agent starts.**
   - Ubuntu archive outages cost Octos 24 trials on 2026-11-23, 16 on 2026-11-29 and 14 on 2026-11-30. The Octos adapter's setup has Harbor install `ca-certificates`, which runs apt in images that lack it.
   - Claude Code, which the Frontier-CS image ships preinstalled, lost none.
   - Rerun those trials and pool them; [tools/export_trials.py](tools/export_trials.py) marks them.
5. **An empty API balance looks like a bad trial.** After DeepSeek's prepaid balance ran out, every call got HTTP 402 and trials ended with zero calls but no error from Harbor. Check the balance before a run; [tools/quota_hits.py](tools/quota_hits.py) lists the hit trials.
6. **A shared build cache can hand every arm the same binary.** Three Octos trees built one after another through one cargo target directory came out identical, because cargo judged freshness by file times. The first steps 2 and 3 A/B was void for this reason. Search each binary for a string unique to its change before running.
7. **More CPUs invite threaded solutions that the judge rejects.** With 8 CPUs per container, agents wrote multithreaded Frontier-CS solutions that the judge's sandbox kills ("Resource temporarily unavailable").
8. **Providers differ in prompt-cache hit rates.** Compare total tokens and cost at one price list, never uncached tokens across providers.

## Layout

```
README.md                  this file
docs/                      the Octos performance-gap register and improvement plan
harness/                   the Octos Harbor adapter, Octos build scripts, the Claude Code runner, host setup
terminal-bench-2.1/        scripts, analysis tools, reports and per-trial results
workflow-ab/               the workflow-tool A/B: launchers, reports, per-trial results
frontier-cs/               dataset localization, launchers, report script, per-trial results
algotune/                  launchers, report and answer-caching scripts, per-trial results
tools/                     shared scripts: per-trial export, headline summary, harness comparison,
                           offline datasets, web-use audits, lost-trial listing
atlas/                     a bilingual catalog of 99 benchmarks that can compare agent harnesses
octos-minimal/             octos --minimal against pi on the same model and tasks
gaac-pptx/                 GAAC-PPTX-Editable v1 benchmark (KDN Hard-8 + AgentOS Hard-8), HTML spec,
                           anti-cheat L1/L2 evaluators, harness adapters, and baseline results
gaac-deep-research/        GAAC-DeepResearch v1 contestant-facing competition protocol & rubric
                           (ASML supply-chain panorama + ASML-Neways due diligence), HTML spec,
                           agent-agnostic L1/L2 evaluators, neutral adapters, and verified baselines
gaac-multimodal-oasp/      GAAC-Multimodal-OASP v1 engine- and agent-agnostic multimodal co-serving
                           & OASP QoS soaking standard (Track A OASP QoS core + Track B 180s
                           5-model soaking & C=1/C=4 coding agents), HTML portal, deterministic
                           evaluators, neutral adapters, and Ascend 910B1 verified baselines
```

## Per-trial CSV columns

Every `*/results/<job>.csv` has one row per trial, written by [tools/export_trials.py](tools/export_trials.py) from Harbor's job folder.

| Column | Meaning |
|---|---|
| `benchmark` | `tb21`, `frontiercs` or `algotune` |
| `job`, `trial`, `task` | Harbor job name, trial name, task name |
| `harness`, `harness_version`, `model` | as Harbor recorded them |
| `started_at` | trial start, UTC |
| `status` | Terminal-Bench: `pass`, `fail` or `infra`, where `infra` means lost to setup or the model API and left out. Others: `scored`, `lost_http_402` or `lost_before_start` |
| `reward` | the verifier's reward |
| `score` | Terminal-Bench: 1 or 0. Frontier-CS: 100 × reward. AlgoTune: the speedup used for scoring |
| `timeout` | the agent hit the task's time limit |
| `exception` | Harbor's exception type, if any |
| `answer_key` | Terminal-Bench: the agent fetched the task's tests or solution online; scored as a fail |
| `answer_cached` | AlgoTune: the solver remembers answers between the verifier's repeats (checked by eye) |
| `raw_speedup`, `invalid_solution` | AlgoTune: the verifier's raw speedup and its validity check |
| `llm_calls` | Octos: model calls in the trial |
| `workflow_tool_enabled`, `workflow_script_calls` | Octos: whether the workflow tool was offered, and how often it was called |
| `web_tool_calls` | calls to web search, fetch or browser tools |
| `agent_seconds` | wall time of the agent phase |
| `input_tokens`, `cached_tokens`, `output_tokens` | input includes cached input |
| `cost_official_usd`, `cost_board_usd` | at DeepSeek's off-peak list price and at the Harness Leaderboard's price |
| `octos_bin_sha` | first 12 hex digits of the Octos binary's SHA-256 |

## Reproducing

1. **Set up the run host.** Run [harness/setup.sh](harness/setup.sh): it installs Harbor 0.24 into `~/hlb-local/.venv`, checks out Terminal-Bench 2.1 at `d49e28f` and pulls the task images.
   - Put a DeepSeek API key in `~/hlb-local/.deepseek.key` (mode 600). The scripts read it from there and never print it.
2. **Build Octos for Linux x86_64 against glibc 2.31,** so that one binary runs in every task image.
   - On the run host, use [harness/build-x.sh](harness/build-x.sh) (about 6 minutes).
   - On a Mac, use [harness/build-octos-linux.sh](harness/build-octos-linux.sh), which is emulated and slow.
3. **Run a benchmark** with its `run-*.sh` script, then score the job with that benchmark's report script; each benchmark's README gives the commands.
   - For Terminal-Bench, `analyze.py` compares a job with the board. It needs the board's `trials.csv.gz`, from the Harness Leaderboard's published results.
4. **Export and summarize.** Run `python3 -I tools/export_trials.py OUT jobs/<job>...` from the run host's work folder, then `python3 tools/summarize.py` here.

## What is not here

- **Agent transcripts, tool outputs and the agents' solutions.** They hold working answers to public benchmark tasks, and agents in these very runs went looking for answers online. Publishing them would make the benchmarks easier to game.
- **Task files and datasets.** Terminal-Bench 2.1 comes from [harbor-framework/terminal-bench-2-1](https://github.com/harbor-framework/terminal-bench-2-1) at commit `d49e28f`. AlgoTune and Frontier-CS come from Harbor's registry: `harbor datasets download algotune` and `harbor datasets download yanagiorigami/frontier-cs`.
- **The leaderboard's per-trial data.** It is published with the Harness Leaderboard.
- **Octos source.** It lives at [octos-org/octos](https://github.com/octos-org/octos). The workflow tool is on a branch that is not merged; plan steps 2 and 3 are in main as [#3466](https://github.com/octos-org/octos/pull/3466) and [#3662](https://github.com/octos-org/octos/pull/3662).

## License

Apache-2.0, the same as Octos. [atlas/](atlas/) and the reports quote third-party benchmark and leaderboard facts; those belong to their owners.
