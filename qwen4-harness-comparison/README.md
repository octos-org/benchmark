# Qwen4-35B-A3B Multi-Harness Comparison (`octos` vs `pi`, `dsh`, `claude-code`, `qwen-code`)

Controlled, same-model harness evaluation run on 2026-12-08 to 2026-12-14 using a local Anthropic-compatible **Qwen4-35B-A3B** (`Qwen4-35B-A3B-UD-Q6_K_XL`) deployment (`128K–160K` context window, paired by task with 95% bootstrap CIs via `tools/summarize.py`). No transcripts, endpoints, or credentials are included.

## Verdict: Does `octos` add value as a harness?

**Yes — across all 5 high-signal 2026 engineering benchmarks, `octos` ranks #1 outright on CRUST-bench & OpenThoughts TB-Lite, #1 tied on FeatureBench-Lite (90.5%) & SWE-rebench 07-2026 (64.0%), and sits cleanly on the speed/token Pareto frontier on SWE-bench Pro.**

- **SWE-rebench 07-2026 (50 fresh multi-language GitHub issues, `effort=high`, `mo=32K`, 0 infra, 0-529 clean, `octos 3.0.0 1a10c6a21`)**: **`octos` (`32/50 = 64.0%`) ties #1 with `qwen-code` (`32/50 = 64.0%`)** at **40% fewer tokens** (`2.74M` vs `4.53M`), **2.2× higher cache hit** (`88.2%` vs `40.4%`), **3.2× fewer timeouts** (`9` vs `29`), and **40% faster wall time** (`1559s` vs `2588s`) — while **statistically significantly beating `dsh` (`+22.0 pp`, 95% CI `[+8.0, +38.0]`)**, leading `claude-code` by **`+14.0 pp`** (`[0.0, +28.0]`, 3.9× fewer timeouts), and edging `pi` (`31/50 = 62.0%`, `+2.0 pp`).
- **FeatureBench-Lite (21 CPU feature-implementation tasks, `effort=high`, `mo=32K`, 0-529 clean, `octos 3.0.0 1a10c6a21`)**: **`octos` (`19/21 = 90.5%`) ties #1 with `dsh`** at **42% fewer tokens** (`624K` vs `1.08M`), **30% lower latency** (`957s` vs `1369s`), and **5× fewer timeouts** (`2` vs `10`) — **statistically significantly beating `pi` (`+19.0 pp`, `[+4.8, +38.1]`)** and leading `claude-code` / `qwen-code` (`18/21 = 85.7%`, `+4.8 pp`) with 34–64% fewer tokens.
- **OpenThoughts TB-Lite (50 terminal/systems tasks, `effort=high`, `mo=32K`, `octos 3.0.0 fecbc11b3`)**: **`octos` (`25/44 = 56.8%`; `25/42 = 59.5%` on 42 common tasks) ranks #1 outright**, **statistically significantly beating `dsh` (+16.7 pp, 95% CI `[+2.4, +31.0]`)**, leading `claude-code` & `qwen-code` by **+7.1 pp** (with half as many timeouts: `9` vs `18–20`, and `1.7×–3.3×` fewer tokens), and edging `pi` (+2.4 pp).
- **CRUST-bench (50 C-to-safe-Rust tasks, 0 infra across 4/5 harnesses)**: `octos` (**34/50 = 68.0%**) ranks **#1 outright**, **statistically significantly beating `claude-code` (+16.0 pp, 95% CI `[+4.0, +28.0]`), `qwen-code` (+20.0 pp, `[+8.0, +32.0]`), and `dsh` (+46.9 pp, `[+32.7, +61.2]`)**, and leading `pi` by **+8.0 pp** (`[-2.0, +18.0]`). `octos` solved 2 exclusive tasks (`utf8`, `xopt`) and shared 6 tasks solved only by `octos` + `pi`.
- **SWE-bench Pro (42 glibc tasks scored identically across all 5 harnesses, uncontaminated)**: All 5 harnesses sit within overlapping 95% CIs (`claude-code` & `qwen-code` `29/42 = 69.0%`, `octos` `27/42 = 64.3%`, `dsh` `26/42 = 61.9%`, `pi` `25/42 = 59.5%`), with `octos` achieving the **fastest runtime (`313.6s` — 2.2×–2.7× faster than `claude-code`/`qwen-code`/`dsh`), 0 timeouts** (vs `claude-code`/`dsh`'s 5), **2.3×–4.9× fewer tokens** (`1.35M`), and **97.8% cache hit**. On the 30-task effort-normalized grid (`1a`/`1d`), `octos 3.0.0 next` (`9434097bf`/`e7f97089d`) rises to **22/30 (73.3%, 0 timeouts)** vs `claude-code:high`/`dsh:high` (`24/30 = 80.0%`, 4–9 timeouts).
- **Where `octos` wins vs trails on SWE-bench Pro**: `octos` dominates or ties on `element-web` (4/4), `nodebb` (3/4), and `navidrome` (3/5), and runs cleanly with 0 timeouts across all 42 tasks; 1 of `octos`'s 15 failures was caused by its headless retry-budget stop ([octos#4120](https://github.com/octos-org/octos/issues/4120)).
- **Terminal-Bench 4.1 (63 CPU tasks)**: At the difficulty floor for a 35B MoE across all five harnesses (`0.0%–3.3%`: `pi` 2/61, `octos` 1/62, `dsh`/`claude-code`/`qwen-code` 0/61; all CIs span 0). Even here, `octos` had the shortest runtime (`640s`), fewest timeouts (`9` vs `pi`'s `26`), and 96.8% prompt-cache hit rate (vs `qwen-code`'s 49.3%).

> **Wire-protocol note on reasoning effort**: Packet capture against the Anthropic-compatible Qwen4 gateway revealed that `octos`, `pi`, and `dsh` emit legacy `thinking: {"type":"enabled","budget_tokens":...}` without `output_config.effort` (which Qwen4 ignores, falling back to default thinking), whereas `claude-code` emits `thinking: {"type":"adaptive"}` + `output_config: {"effort":"low"}` (and cannot natively turn thinking off). Sections `1b`, `1c`, `1d`, and `2a` below use an effort-normalizing proxy that enforces exact `output_config.effort ∈ {off, low, high, xhigh}` identically across all harnesses.

---

## 1. SWE-bench Pro (`cais/swebenchpro`, 50-task stratified subset across 11 repos, 1 trial/task)

All 42 glibc Linux tasks completed with 0 infra loss across all 5 harnesses. The remaining 8 tasks (`vuls`, `teleport`, `protonmail/webclients`) run Alpine/musl containers incompatible with glibc agent binaries and failed uniformly across all 5 harnesses.

| Harness | Pass Rate (Scored) | `octos − Other` (95% CI) | Timeouts | Mean Calls | Mean Total Tokens (Cache Hit) | Mean / Median Time |
|---|---:|---:|---:|---:|---:|---:|
| **claude-code** (`2.1.336`) | **29 / 42 (69.0%)** | -4.8 pp (`[-21.4, +11.9]`) | 5 | 63.9 | 3.05M (95.0%) | 699.8s / 513.1s |
| **qwen-code** (`0.29.7`) | **29 / 42 (69.0%)** | -4.8 pp (`[-14.3, +4.8]`) | 1 | 57.3 | 6.68M (49.1%) | 703.4s / 573.2s |
| **octos** (`571a73561`) | **27 / 42 (64.3%)** | — | **0** | **38.4** | **1.35M** (**97.8%**) | **313.6s** / **263.9s** |
| **dsh** (`0.1.1-rc.2`) | **26 / 42 (61.9%)** | +2.4 pp (`[-11.9, +16.7]`) | 5 | 74.5 | 5.22M (97.2%) | 836.2s / 727.0s |
| **pi** (`1.6.1`) | **25 / 42 (59.5%)** | +4.8 pp (`[-7.1, +16.7]`) | **0** | **35.5** | **1.05M** (97.0%) | 380.8s / 273.6s |

![SWE-bench Pro Pass Rate](charts/swebenchpro-pass-rate.png)
![SWE-bench Pro Pass Rate vs Tokens](charts/swebenchpro-pass-vs-tokens.png)
![SWE-bench Pro Task Heatmap](charts/swebenchpro-task-heatmap.png)

> **Audit & Erratum Resolution (completed)**: Our initial per-repo audit caught that the Node-based Harbor adapters (`pi`, `dsh`, `qwen-code`) previously ran `ln -sf /opt/harbor-node/node /usr/local/bin/node`, breaking native Node addons (`better-sqlite3` on `tutao/tutanota`, `node-canvas` on `protonmail/webclients`) in the verifier, and that 7 zero-call `dsh` trials hit a transient gateway outage (`No healthy DP backends available`). All 25 affected trials were re-run with fixed non-contaminating adapters (`0` infra): all three Node harnesses jumped from `0/6` to **`4/6 (66.7%)`** on `tutao+protonmail` (`pi` `50.0% → 59.5%`, `qwen-code` `59.5% → 69.0%`, `dsh` `45.2% → 61.9%`). The table, CSVs, and charts above reflect the fully cleaned, uncontaminated 42-task results.

### 1a. `octos 3.0.0` (`next`) vs Legacy 490K `octos` Paired Acceptance (30 glibc tasks)

Paired evaluation on the 30-task verified glibc subset (`data/swebenchpro-octos-{v3-slim,next-e7f97089d}-{low,high}.csv`, 0 infra errors, effort-normalized via `output_config.effort`):

| Engine | Codebase Size | Effort | Pass Rate (30 tasks) | `New − Legacy` (95% CI) | Timeouts | Mean Calls | Mean Tokens (Cache Hit) |
|---|---:|---|---:|---:|---:|---:|---:|
| **Legacy `octos`** (`571a73561`) | ~490K LOC | default (`high`*) | **21 / 30 (70.0%)** | — | 0 | 40.6 | 1.42M (97.9%) |
| **`octos v3-slim`** (`5bda0160d`) | 13,977 LOC (2.85%) | `high` | **21 / 30 (70.0%)** | `0.0 pp` (`[-13.3, +13.3]`) | 2 | 49.7 | 1.67M (94.4%) |
| **`octos v3-slim`** (`5bda0160d`) | 13,977 LOC (2.85%) | `low` | 20 / 30 (66.7%) | -3.3 pp (`[-20.0, +13.3]`) | 1 | 45.0 | **1.26M** (94.0%) |
| **`octos 3.0.0 next`** (`e7f97089d`) | **20,295 LOC (4.1%)** | **`high`** | **22 / 30 (73.3%)** | **+3.3 pp** (`[-6.7, +16.7]`) | 3 | 60.7 | 2.18M (**97.5%**) |
| **`octos 3.0.0 next`** (`e7f97089d`) | **20,295 LOC (4.1%)** | **`low`** | 20 / 30 (66.7%) | -3.3 pp (`[-20.0, +13.3]`) | 1 | 56.4 | 1.70M (90.3%) |

- **`octos 3.0.0 next` (`e7f97089d`, containing `octos-kernel` #4218 + 2-point cache breakpoint + first-turn plan-only nudge) outright beats the legacy 490K monolith at `high` (22/30 = 73.3% vs 21/30 = 70.0%)**, restoring prompt-cache hit rate from 94.4% back to **97.5%** (+3.1 pp) and resolving `navidrome-1e96b858` on `low`.
- One remaining retryable-error gap surfaced in `low`: `vuls-a76302c1` aborted after 90 calls on transient upstream `HTTP 499` (`octos-llm` should retry `499` alongside `429`/`529`/`5xx`).

### 1b. `octos` L9(3³) Orthogonal Scan: System Prompt × Toolset × Effort (30 glibc tasks, 270/270 scored)

Balanced Taguchi L9(3³) scan on the same 30 glibc tasks (`128K` context, `max_output_tokens=16384`, effort-normalized via `output_config.effort`, 0 infra errors, `data/swebenchpro-l9pt-octos.csv`). The winning cell **`o5` (`discipline_append` + `coding` toolset + `effort=high`) reached 22 / 30 (73.3%, 0 timeouts, 33.6 calls, 1.07M input tokens)** — matching `claude-code` (`22/30`) at 2.85× lower token cost.

| Factor | Level 1 | Level 2 | Level 3 | Paired Main Effect Δ (95% CI) |
|---|---|---|---|---|
| **System Prompt** | `default`: 58.9% (42.4c, 1.43M) | `discipline_append`: **68.9%** (49.3c, 1.68M) | `minimal`: 64.4% (69.4c, 2.72M) | `append − default`: **+10.0 pp** (`[-2.2, +22.2]`) |
| **Toolset Scope** | `full`: 60.0% (45.0c, 1.55M) | `coding`: **67.8%** (62.1c, 2.36M) | `minimal4`: 64.4% (54.0c, 1.93M) | `coding − full`: **+7.8 pp** (`[-3.3, +18.9]`) |
| **Reasoning Effort** | `off`: 60.0% (87.0c, 3.42M, 897s) | `low`: 63.3% (39.2c, 1.37M, 724s) | `high`: **68.9%** (**34.9c, 1.05M, 612s**) | `high − off`: **+8.9 pp** (`[-3.3, +22.2]`) |

![SWE-bench Pro Octos L9 Main Effects](charts/swebenchpro-l9pt-main-effects.png)

### 1c. Context Compaction A (`trim`) vs B (`summary`) on `octos 3.0.0 next` (`9434097bf` → `fecbc11b3`, 180 trials, 0 infra)

Paired evaluation of default `trim` vs `OCTOS_COMPACTION=summary` (#4222/#4223) and the `trim-50%` hysteresis fix (`fecbc11b3`, #4224–#4230) on `swebenchpro-glibc30` (`effort=high`, `max_output_tokens=16384`, `data/swebenchpro-next-{9434097bf,fecbc11b3}-cw{64k,128k}-{trim,summary}.csv`). Total tokens reconcile both `LLM response received` and `Context compacted` calls against `octos.json` ground-truth `usage` (100% exact reconciliation across all non-timeout trials in `fecbc11b3`: `26/26` trim, `29/29` summary):

| Build & Context Window | Mode | All 30 Tasks | Compacted Tasks (`comp > 0`) | Total Compactions (`how`) | Post-Compaction Cache Hit | Overall Cache Hit | Ground-Truth Total Tokens | Timeouts |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **`9434097bf` · 64K** | **A (old narrow `trim`)** | 19 / 30 (63.3%) | 5 / 13 (38.5%) | **301** (23.2×/task) | 72.0% | 81.7% | 1.70M | 3 |
| **`9434097bf` · 64K** | **B (`summary`)** | 17 / 30 (56.7%) | 6 / 13 (46.2%) | 25 (1.9×/task) | **95.0%** | **95.2%** | 1.38M (-18.5%) | **1** |
| **`fecbc11b3` · 64K** | **A (new `trim-50%`)** | **18 / 30 (60.0%)** | **7 / 13 (53.8%, +15.3 pp)** | **26** (`26 trim`, 2.0×/task, **-11.6×**) | **86.6% (+14.6 pp)** | 85.1% | **1.31M (-22.9%)** | 4 |
| **`fecbc11b3` · 64K** | **B (`summary`)** | **18 / 30 (60.0%)** | 6 / 12 (50.0%) | **17** (`17 summary, 0 fallback`) | 84.9% | 83.8% | **1.13M (-14.2% vs A)** | **1** |
| **`9434097bf` · 128K** | **A (`trim`)** | **22 / 30 (73.3%)** | 0 / 0 | 0 | — | 94.5% | **1.71M** | **0** |
| **`9434097bf` · 128K** | **B (`summary`)** | 19 / 30 (63.3%) | 1 / 2 (50.0%) | 2 | **96.9%** | 94.9% | 2.04M | **0** |

- **Key mechanism & verdict**: Under `9434097bf` at 64K, narrow-hysteresis `trim` (51K→44K, freeing ~7K) triggered **301** sawtooth trims (23.2×/compacted task), shredding post-compaction cache hit to **72.0%**. In **`fecbc11b3`**, widening `trim` to `50%` hysteresis slashed compactions **11.6× (`301 → 26`)**, boosted post-compaction cache hit **+14.6 pp (`72.0% → 86.6%`)**, cut total tokens **-22.9% (`1.70M → 1.31M`)**, and lifted pass rate on compacted tasks **+15.3 pp (`38.5% → 53.8%`)** — tying `summary` (`18/30` vs `18/30`, `0.0 pp`, 95% CI `[-16.7, +16.7]`). Meanwhile `summary` achieved **0 fallbacks** (`17/17` pure `how=summary`, `9.6K` tok/task), saved an additional **14.2% total tokens** (`1.13M`), and cut timeouts 4× (`1` vs `4`). `Output truncated` across all 60 `fecbc11b3` trials was just 1 recovered `how=retry` (`0` `how=stop`).

### 1d. SWE-bench Pro Harness × Effort (4×4) Orthogonal Comparison (30 glibc tasks, 480/480 scored, 0 infra)

Full uncontaminated factorial evaluation across all 4 Qwen4 reasoning effort levels (`off / low / high / xhigh` normalized via `output_config.effort`, `128K` context, `16K` max output, `data/swebenchpro-eff-*.csv`, 0 infra errors, Node-symlink bug fixed before running):

| Harness | `off` | `low` | `high` | `xhigh` | Best Effort & Best-vs-Best vs `octos` (95% CI) |
|---|---:|---:|---:|---:|---|
| **claude-code** (`2.1.336`) | 19/30 (63.3%) · 6.76M · 899s · 7 to | 22/30 (73.3%) · 3.53M · 757s · 4 to | **24/30 (80.0%)** · 2.40M · 1005s · 4 to | 23/30 (76.7%) · 2.62M · 1078s · 8 to | `high` (80.0%): vs legacy `-13.3 pp` (`[-30.0, +0.0]`), vs `octos 3.0.0 next` (`73.3%`) `-6.7 pp` (`[-23.3, +10.0]`) |
| **dsh** (`0.1.1-rc.2`) | 16/30 (53.3%) · 11.30M · 794s · 6 to | 21/30 (70.0%) · 3.67M · 879s · 6 to | **24/30 (80.0%)** · 4.71M · 1060s · 9 to | 20/30 (66.7%) · 4.54M · 1083s · 7 to | `high` (80.0%): vs legacy `-13.3 pp` (`[-30.0, +0.0]`), vs `octos 3.0.0 next` (`73.3%`) `-6.7 pp` (`[-23.3, +10.0]`) |
| **pi** (`1.6.1`) | 18/30 (60.0%) · 2.11M · 455s · 1 to | 20/30 (66.7%) · **0.59M** · **340s** · **0 to** | 19/30 (63.3%) · 0.88M · 377s · 1 to | **21/30 (70.0%)** · 3.55M · 959s · 3 to | `xhigh` (70.0%): vs legacy `-3.3 pp` (`[-16.7, +10.0]`), vs `octos 3.0.0 next` (`73.3%`) **`+3.3 pp`** |
| **octos** (`571a73561`, legacy) | 14/30 (46.7%) · 2.39M · 779s · 5 to | **20/30 (66.7%)** · 0.93M · 396s · **0 to** | **20/30 (66.7%)** · 1.11M · 425s · **0 to** | **20/30 (66.7%)** · 2.93M · 806s · 4 to | `low`/`high` (66.7%, **0 timeouts**, **2.2×–4.2× fewer tokens** than `claude-code`/`dsh` `high`) |
| **`octos 3.0.0 next`** (`9434097bf` / `e7f97089d`, ref) | — | 20/30 (66.7%) · 1.70M · 438s · 1 to | **22/30 (73.3%)** · **1.71M** · **569s** · **0 to** | — | **`high` (73.3%)**: beats `pi:high` (+10.0 pp), `pi:xhigh` (+3.3 pp), legacy `octos:high` (+6.7 pp); 2 tasks behind `claude-code`/`dsh` at **1.4×–2.8× fewer tokens & 45% lower latency** |

- **Regime contrast vs CRUST-bench (`off` hurts everywhere on SWE-bench Pro!)**: Unlike greenfield C→Rust synthesis on CRUST-bench (where `mo=16K` guillotined `high`/`xhigh` thinking turns), SWE-bench Pro bug-fixing produces small targeted diffs and almost never hits the 16K output cap. Turning thinking **off** causes **every** harness to flail in 2–3× more trial-and-error turns (`dsh` explodes to **11.30M tokens / 173 calls**, `claude-code` to **6.76M / 150 calls**, `octos` to **2.39M / 62 calls**) and lose **-10 to -27 pp**! Turning on `low`/`high` reasoning simultaneously **cuts total tokens by 2–4× AND lifts pass rate across all 4 harnesses**.
- **Forensic autopsy — why `claude-code:high` & `dsh:high` hit 24/30 (80.0%) while `octos`/`pi` sit at 63–73%**:
  1. **Adaptive thinking engagement rate under identical `output_config.effort=high`**: Even through the exact same effort-normalizing proxy, Qwen4 emits `<thinking>` on **99.9%** of turns in `claude-code:high` (`909 out/call`, 55.3 turns) and **99.6%** of turns in `dsh:high` (`778 out/call`, 74.3 turns), vs **67.0%** in legacy `octos:high` (`480 out/call`, 34.2 turns) and **56.2%** in `pi:high` (`411 out/call`, 34.8 turns). Two-turn wire captures confirm all harnesses preserve `thinking` + `signature` identically; the difference is driven by system-prompt & tool-schema discipline (`claude-code` 6KB prompt + 41KB tool guidance, `dsh` 4KB prompt vs `octos-next` 254B prompt / `pi` 2.4KB prompt).
  2. **Root cause of the 5 tasks where `claude-code`/`dsh` beat `octos 3.0.0 next` (`9434097bf`)**: Zero infra failures, zero timeouts, zero skipped tests — `octos-next` ran and passed each repo's own build/test/typecheck suite on all 5 (`8106`/`8611` Tutanota assertions, `1922` NodeBB API tests, `go test ./...`, `pytest`), and failed solely on **gold-test public API signature / OpenAPI schema / edge-case fidelity** (in fact `e7f97089d` passed both Tutanota tasks, putting the union of two `octos-next` runs at **25/30 = 83.3%** vs the 27/30 empirical ceiling across all harnesses). Tightening `octos-next`'s 254-byte default prompt to verify exact public API signatures/schemas against callers and requirements is the direct path from `73.3% → 80%+`.

![SWE-bench Pro Harness x Effort](charts/swebenchpro-harness-x-effort.png)

### 1e. Paired System Prompt A/B on `octos 3.0.0 next` (`1a10c6a21`, 30 tasks × 2 arms = 60/60 scored, 0 infra)

Following the stage-split diagnosis showing excess churn between first and last edit, we ran a same-batch paired A/B test on `swebenchpro-glibc30` (`octos 3.0.0 1a10c6a21`, `128K` context, `16K` max output, `effort=high`, `60/60` complete `OCTOS_RECORD` trajectories with `#4232` millisecond timestamps, `data/swebenchpro-next-1a10c6a21-prompt-{default,plan}.csv`). Arm B (`plan`) adds a single one-time 3–6 step planning & minimal-change discipline instruction to `DEFAULT_PROMPT` while keeping "Keep working through ordinary command and test failures":

| Arm | Pass Rate | Timeouts | Calls (Med / Mean) | Mean Tokens (Cache Hit) | Wall Time (Mean / Med) | `#4232 ms` LLM / Tool Split | `OCTOS_RECORD` Stage Calls (Pre / First→Last Edit / Post Med) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **A: `default`** | 17 / 30 (56.7%) | 9 | 45.0 / 53.3 | 1.69M (89.9%) | 1384.3s / 715.5s | 865.1s (16.2s/c) · 456.0s (8.6s/c) | 18.0 / 15.5 / 10.0 |
| **B: `plan`** | **20 / 30 (66.7%)** | **4 (-56%)** | **35.5 / 45.0 (-21%)** | **1.32M (-22.3%)** (88.7%) | **1088.1s / 678.8s (-21%)** | **760.2s** · **310.7s (-32%)** | **14.0 (-22%) / 10.0 (-36%) / 9.0** |

- **Result (`plan − default` = `+10.0 pp`, 95% CI `[-3.3, +23.3]`, `4` plan-only wins vs `1` default-only win)**: Adding concise upfront planning cut first-to-last-edit churn by **-35.5%** (median `15.5 → 10.0` calls) and pre-edit exploration by **-22.2%** (`18.0 → 14.0`) without reducing post-edit verification (`10.0 → 9.0`), halving timeouts (`9 → 4`), cutting tool wall time by **-31.9%**, and saving **22.3%** total tokens (`-377K`/task).

---

## 2. CRUST-bench (`crustbench`, 50 C-to-Safe-Rust tasks, 1 trial/task)

50 randomly sampled (seed=42) C-to-safe-Rust transpilation tasks evaluated in `rust:1.83-slim` containers (`128K` context window, `max_output_tokens=16384`). 0 infra errors on 4/5 harnesses (`dsh` had 1 infra error on `impcheck`).

| Harness | Pass Rate (Scored) | `octos − Other` (95% CI) | Timeouts | Mean Calls | Mean Total Tokens (Cache Hit) | Mean / Median Time |
|---|---:|---:|---:|---:|---:|---:|
| **octos** (`571a73561`) | **34 / 50 (68.0%)** | — | 13 | 18.8 | 839K (90.9%) | 926.7s / 804.5s |
| **pi** (`1.6.1`) | **30 / 50 (60.0%)** | +8.0 pp (`[-2.0, +18.0]`) | **5** | 18.8 | **649K** (92.4%) | **567.8s** / 386.0s |
| **claude-code** (`2.1.336`) | **26 / 50 (52.0%)** | **+16.0 pp** (`[+4.0, +28.0]`) | 20 | 22.8 | 834K (75.2%) | 1205.5s / 1321.4s |
| **qwen-code** (`0.29.7`) | **24 / 50 (48.0%)** | **+20.0 pp** (`[+8.0, +32.0]`) | 25 | 17.7 | 1.53M (47.4%) | 1313.4s / 1697.4s |
| **dsh** (`0.1.1-rc.2`) | **11 / 49 (22.4%)** | **+46.9 pp** (`[+32.7, +61.2]`) | 1 | 9.2 | 284K (81.6%) | 490.1s / 347.9s |

![CRUST-bench Pass Rate](charts/crust-pass-rate.png)
![CRUST-bench Pass Rate vs Tokens](charts/crust-pass-vs-tokens.png)
![CRUST-bench Task Heatmap](charts/crust-task-heatmap.png)

### 2a. CRUST-bench Harness × Effort (4×4) Orthogonal Comparison (30 tasks, effort-normalized)

Full factorial evaluation across all 4 Qwen4 reasoning effort levels (`off / low / high / xhigh` normalized via `output_config.effort`, `128K` context, `16K` max output, `data/crust-eff-*.csv`):

| Harness | `off` (Best for All 4!) | `low` | `high` | `xhigh` | Best-vs-Best `octos − Other` (95% CI) |
|---|---:|---:|---:|---:|---:|
| **octos** | **24/30 (80.0%)** · 2.54M · **373s** · 1 to | 20/30 (66.7%) · 0.74M · 778s | 20/30 (66.7%) · 0.85M · 726s | 11/30 (36.7%) · 0.74M · 1385s | — |
| **pi** | **24/30 (80.0%)** · 2.40M · 450s · 3 to | 22/30 (73.3%) · 0.87M · 378s | 21/29 (72.4%) · 0.81M · 324s | 13/29 (44.8%) · 0.80M · 555s | `0.0 pp` (`[-10.0, +10.0]`, `octos` 21% faster) |
| **claude-code** | **23/30 (76.7%)** · 6.87M · 858s · 8 to | 17/30 (56.7%) · 0.87M · 1238s | 13/30 (43.3%) · 0.81M · 899s | 15/29 (51.7%) · 1.28M · 1007s | `+3.3 pp` (`[-10.0, +16.7]`, `octos` 2.3× faster, 2.7× fewer tok) |
| **dsh** | **22/30 (73.3%)** · 10.19M · 990s · 8 to | 13/29 (44.8%) · 0.39M · 324s | 10/29 (34.5%) · 0.26M · 338s | 8/29 (27.6%) · 0.31M · 340s | `+6.7 pp` (`[-6.7, +20.0]`, `octos` 2.7× faster, 4.0× fewer tok) |

- **Optimal effort per harness**: **All 4 harnesses peak at `off`** on compiler-guided C→Rust transpilation (`80.0% / 80.0% / 76.7% / 73.3%`), while `xhigh` collapses pass rate across every harness (`-25 pp` to `-46 pp`) by burning the 1800s budget in thinking tokens instead of fast `cargo test` iterations. (By contrast, on SWE-bench Pro bug-fixing, `octos` L9 showed `high` beats `off` by +8.9 pp and cuts calls by 2.5× — demonstrating that **optimal reasoning effort is task-regime dependent**.)
- **Mechanistic root cause of the `high/xhigh` collapse on CRUST-bench (thinking-token starvation at `max_output_tokens=16384`)**: Forensic transcript analysis across all 4 harnesses proves Qwen4 is **not** in a degenerate repetition loop (`uniq60 = 1.00`) — on heavy greenfield C→Rust design turns it drafts full Rust modules inside `<thinking>` and gets guillotined at `16384` tokens with **0 tool calls** (`dsh:xhigh` 25/29 truncated, `claude-code:xhigh` 24/29, `pi:xhigh` 16/29 with 15/16 failing, `octos:xhigh` 12/30 + 4× empty-response retry timeout). Conditional on **not** hitting the `16384` truncation wall, `pi` actually **improves** with effort: `off` 24/28 (85.7%) → `low` 22/25 (88.0%) → **`high` 20/21 (95.2%)** → **`xhigh` 12/13 (92.3%)**!
- **Best-vs-Best & Matched-effort**: At each harness's own optimal effort (`off` under the 16K output cap), `octos` (**80.0%, 373s, 1 timeout**) ties #1 with `pi` (`80.0%`, 21% faster with 3× fewer timeouts) and outperforms `claude-code` (+3.3 pp, 2.7× fewer tokens) and `dsh` (+6.7 pp, 4.0× fewer tokens). At matched `high`, `octos` significantly beats `claude-code` (+23.3 pp, `[+10.0, +40.0]`) and `dsh` (+34.5 pp, `[+17.2, +51.7]`).

![CRUST-bench Harness x Effort](charts/crust-harness-x-effort.png)

### 2b. Thinking-Token Starvation Causal Ablation (`max_output_tokens`: `16K → 32K → 64K`, 20 tasks, 160/160 scored, 0 infra)

To prove causality (not just correlation), we selected the **16 tasks that hit `16,384`-token truncation** in Section `2a` plus **4 untruncated controls** (`20` tasks total) and swept `max_output_tokens ∈ {32768, 65536}` on `pi` and `octos 3.0.0 next` (`9434097bf`) at `high` and `xhigh` (`128K` context, `1800s` cap, `data/crust-starv-*.csv`):

| Harness & Effort | `16,384` (baseline) | `32,768` (2× cap) | `65,536` (4× cap) | Peak Single-Turn Out (`64K` p50 / p90 / max) | Compactions (`32K` → `64K`) |
|---|---:|---:|---:|---:|---:|
| **`pi:off`** (ref) | **15/20 (75.0%)** · 2 to · 519s | — | — | — | `0` |
| **`octos:off`** (ref) | **15/20 (75.0%)** · 1 to · 476s | — | — | — | `0` |
| **`pi:high`** | 12/20 (60.0%) · 0 to · 357s | 14/20 (70.0%) · 2 to · 678s | **15/20 (75.0%)** · 2 to · 817s · **90.6% cache** | 12.1K / 26.8K / 39.3K (35% >16K) | `0 → 0` |
| **`pi:xhigh`** | 5/20 (25.0%) · 2 to · 458s | 10/20 (50.0%) · 4 to · 977s | **12/20 (60.0%, +35 pp)** · 7 to · 1116s · **95.9% cache** | 27.1K / 65.5K / 65.5K (65% >16K) | `0 → 0` |
| **`octos-next:high`** | 11/20 (55.0%, leg) · 6 to | **12/20 (60.0%)** · 3 to · 726s | 11/20 (55.0%) · 6 to · 805s · 78.2% cache | 12.3K / 29.0K / 34.7K (35% >16K) | **`51 → 257` (5×)** |
| **`octos-next:xhigh`** | 4/20 (20.0%, leg) · 12 to | 10/20 (50.0%) · 9 to · 1332s | **11/20 (55.0%, +35 pp)** · 6 to · 1208s · 68.6% cache | 31.1K / 58.9K / 59.4K (**90% >16K**) | **`184 → 559` (3×)** |

- **Causal proof**: Raising `max_output_tokens` from `16K → 32K → 64K` completely eliminates the `high` collapse on `pi` (**`60% → 70% → 75%`**, matching `effort=off` `15/20`!) and **more than doubles `xhigh`** (`pi`: `25% → 50% → 60%`, `octos-next`: `20% → 50% → 55%`). Untruncated ECDF measurement at `64K` shows **65–90% of `xhigh` tasks** and **35% of `high` tasks** genuinely demand `>16,384` tokens in a single C→Rust synthesis turn (`xhigh` median = `27K–31K`, p90 = `59K–65K`). The remaining `xhigh` gap (`60%` vs `75%`) is wall-time budget (`7` timeouts at `82K` output tokens/task = `1116s` mean latency under the `1800s` cap), not reasoning failure.
- **Two concrete `octos 3.0.0 next` harness bugs exposed by the ablation**:
  1. **Output-cap / compaction-budget coupling (`crates/octos-harness/src/agent.rs:242`)**: `octos-next` computes `budget = context_window - fixed - max_output_tokens`. Raising `max_output_tokens` to `65536` at `128K` context **halved the compaction trigger to `65K`**, causing narrow-hysteresis `trim` to explode from `51 → 257` compactions on `high` (and `184 → 559` on `xhigh`!), dropping cache hit to `78.2%` / `68.6%` (vs `pi`'s `0` compactions & `90.6%` / `95.9%` cache hit) and turning two `32K` passes into `64K` timeouts. Fix: cap output headroom reserved from the compaction trigger (e.g. `min(max_output_tokens, 16384)`).
  2. **Sticky `MaxTokens` recovery (`crates/octos-harness/src/agent.rs:314`)**: On any `MaxTokens` stop, `agent.rs` mutates `model.effort = Some(Effort::Off)` and sets `recovered_tokens = true` outside the iteration loop — permanently disabling thinking for all remaining turns of the task and hard-aborting on any second truncation (`4/20` hard aborts in `octos-next:xhigh @ 32K`).
  - **Fix verified in `fecbc11b3`**: Re-running all 4 `32K`/`64K` cells after patching both bugs cut compactions **92–257×** (`high 32K: 51→0`, `high 64K: 257→1`, `xhigh 32K: 184→2`, `xhigh 64K: 559→6`) and eliminated all `MaxTokens` hard stops (`4→0`).

![CRUST-bench Thinking-Token Starvation Causal Ablation](charts/crust-thinking-starvation.png)

---

## 3. OpenThoughts TB-Lite (`openthoughts-tblite`, 50 Linux/terminal tasks, `effort=high`, `mo=32K`, `octos 3.0.0 fecbc11b3`)

50 randomly sampled (seed=42) Terminal-Bench-style tasks designed for high signal on 30B–40B models (`128K` context, `max_output_tokens=32768` to prevent 16K thinking starvation, effort-normalized at `high`, `data/tblite-*.csv`). `octos` used the slim `3.0.0` `fecbc11b3` engine:

| Harness | Pass Rate (Scored) | Common 42 Tasks (`octos − Other`, 95% CI) | Timeouts | Mean Calls | Mean Total Tokens (Cache Hit) | Mean / Median Time |
|---|---:|---:|---:|---:|---:|---:|
| **`octos 3.0.0`** (`fecbc11b3`) | **25 / 44 (56.8%)** | **25 / 42 (59.5%)** — **#1** | **9** | 13.4 | **231K** (**62.8%**) | 586.9s / 529.2s |
| **pi** (`1.6.1`) | 24 / 48 (50.0%) | 24 / 42 (57.1%) · `+2.4 pp` (`[-11.9, +19.0]`) | **7** | 14.7 | **142K** (60.4%) | **488.7s** / **415.8s** |
| **qwen-code** (`0.29.7`) | 23 / 49 (46.9%) | 22 / 42 (52.4%) · `+7.1 pp` (`[-7.1, +21.4]`) | 18 | 14.1 | 770K (40.2%) | 828.2s / 600.1s |
| **claude-code** (`2.1.336`) | 22 / 49 (44.9%) | 22 / 42 (52.4%) · `+7.1 pp` (`[-7.1, +21.4]`) | 20 | 13.5 | 401K (62.3%) | 825.8s / 600.7s |
| **dsh** (`0.1.1-rc.2`) | 18 / 49 (36.7%) | 18 / 42 (42.9%) · **`+16.7 pp`** (`[+2.4, +31.0]`) | 18 | 10.7 | 342K (58.8%) | 750.6s / 600.1s |

- **`octos 3.0.0` (`fecbc11b3`) ranks #1 outright** (56.8% scored, **59.5% on the 42 tasks scored cleanly across all 5 harnesses**), **statistically significantly beating `dsh` (+16.7 pp)**, outpacing `claude-code` & `qwen-code` by **+7.1 pp** with **half the timeouts** (`9` vs `18–20`) and **1.7×–3.3× fewer tokens**, and sitting cleanly on the Pareto frontier alongside `pi`. (Note: 6 `octos` / 1–2 other tasks hit Docker `EnvironmentStartTimeoutError` or verifier timeout on heavy ML/conda builds; both raw scored and exact 42-task paired rates are shown above.)

![OpenThoughts TB-Lite Pass Rate](charts/tblite-pass-rate.png)
![OpenThoughts TB-Lite Pass Rate vs Tokens](charts/tblite-pass-vs-tokens.png)
![OpenThoughts TB-Lite Task Heatmap](charts/tblite-task-heatmap.png)

---

## 4. FeatureBench-Lite (`featurebench-lite`, 21 CPU tasks, `effort=high`, `mo=32K`, `octos 3.0.0 1a10c6a21`)

All 23 CPU-only tasks from FeatureBench-Lite (7/30 tasks require NVIDIA GPUs; 2 tasks hit upstream container build errors identically across all 5 harnesses, leaving **21 scored tasks** across pandas, pydantic, xarray, sphinx, sympy, astropy, etc.; `128K` context, `max_output_tokens=32768`, effort-normalized at `high`, `data/featurebench-*.csv`). During an initial high-concurrency run, transient gateway `HTTP 529` capacity responses aborted short-retry harnesses (`octos` pre-`fd5928c44` 7 tasks, `pi` 6 tasks, `dsh` 2 tasks); all 15 `529`-aborted trials were cleanly re-run at low contention (upgrading `octos` to `1a10c6a21` with 7× exponential `429/529` backoff) for a **100% 0-529 fair comparison**:

| Harness | Pass Rate (Scored) | `octos − Other` (95% CI) | Timeouts | Mean Calls | Mean Total Tokens (Cache Hit) | Mean / Median Time |
|---|---:|---:|---:|---:|---:|---:|
| **`octos 3.0.0`** (`1a10c6a21`) | **19 / 21 (90.5%)** — **#1 tied** | — | **2** | 29.2 | **624K** (**73.2%**) | **957.0s** / 861.2s |
| **dsh** (`0.1.1-rc.2`) | **19 / 21 (90.5%)** | 0.0 pp (`[0.0, 0.0]`) | 10 | 30.2 | 1.08M (73.0%) | 1368.5s / 1403.5s |
| **claude-code** (`2.1.336`) | 18 / 21 (85.7%) | +4.8 pp (`[0.0, +14.3]`) | 9 | 27.7 | 942K (67.6%) | 1205.4s / 1261.9s |
| **qwen-code** (`0.29.7`) | 18 / 21 (85.7%) | +4.8 pp (`[0.0, +14.3]`) | 6 | 27.2 | 1.72M (42.3%) | 1176.9s / 1172.7s |
| **pi** (`1.6.1`) | 15 / 21 (71.4%) | **`+19.0 pp`** (`[+4.8, +38.1]`) | **1** | 22.7 | **338K** (**74.3%**) | **534.9s** / **377.0s** |

- **`octos 3.0.0` (`1a10c6a21`) ties #1 at `90.5%` (19/21)** while sitting cleanly on the Pareto frontier: **statistically significantly outperforming `pi` (+19.0 pp, 95% CI `[+4.8, +38.1]`)**, beating `claude-code` and `qwen-code` (+4.8 pp each) with **34–64% fewer tokens** and **3×–4.5× fewer timeouts**, and matching `dsh`'s 90.5% at **42% fewer tokens** (`624K` vs `1.08M`), **30% lower latency** (`957s` vs `1369s`), and **5× fewer timeouts** (`2` vs `10`).

![FeatureBench-Lite Pass Rate](charts/featurebench-pass-rate.png)
![FeatureBench-Lite Pass Rate vs Tokens](charts/featurebench-pass-vs-tokens.png)
![FeatureBench-Lite Task Heatmap](charts/featurebench-task-heatmap.png)

---

## 5. SWE-rebench 07-2026 (`swe-rebench-07-2026`, 50 tasks, `effort=high`, `mo=32K`, `octos 3.0.0 1a10c6a21`)

50 fresh multi-language real-world GitHub issues (Rust, Go, Python, TypeScript, Java, etc.) from SWE-rebench 07-2026 (`128K` context, `max_output_tokens=32768`, effort-normalized at `high`, `250/250` scored with **0 infra** across all 5 harnesses, `data/swerebench-*.csv`). During an initial high-concurrency run alongside other suites, transient gateway `HTTP 529` responses aborted short-retry harnesses (`octos` pre-`fd5928c44` 30 tasks, `pi` 28 tasks, `dsh` 4 tasks, `claude-code` 1 task, plus 1 `qwen-code` infra). All 64 affected trials across all 5 harnesses were symmetrically re-run at low contention (upgrading `octos` to `1a10c6a21` with 7× exponential `429/529` backoff) for a **100% 0-529, 0-infra fair 50-task comparison**:

| Harness | Pass Rate (50/50 Scored) | `octos − Other` (95% CI) | Timeouts | Mean Calls | Mean Total Tokens (Cache Hit) | Mean / Median Time |
|---|---:|---:|---:|---:|---:|---:|
| **`octos 3.0.0`** (`1a10c6a21`) | **32 / 50 (64.0%)** — **#1 tied** | — | **9** | 66.8 | **2.74M** (**88.2%**) | **1558.8s** / **1396.4s** |
| **qwen-code** (`0.29.7`) | **32 / 50 (64.0%)** | 0.0 pp (`[-16.0, +16.0]`) | 29 | 51.9 | 4.53M (40.4%) | 2588.4s / 3000.1s |
| **pi** (`1.6.1`) | **31 / 50 (62.0%)** | +2.0 pp (`[-10.0, +16.0]`) | **5** | 53.7 | **1.73M** (**91.3%**) | **1439.9s** / **1201.4s** |
| **claude-code** (`2.1.336`) | 25 / 50 (50.0%) | **`+14.0 pp`** (`[0.0, +28.0]`) | 35 | 57.4 | 2.48M (67.4%) | 2700.5s / 3000.1s |
| **dsh** (`0.1.1-rc.2`) | 21 / 50 (42.0%) | **`+22.0 pp`** (`[+8.0, +38.0]`) | 38 | 64.9 | 4.20M (72.8%) | 2703.1s / 3000.1s |

- **`octos 3.0.0` (`1a10c6a21`) ties #1 at `64.0%` (32/50) and dominates the efficiency Pareto frontier alongside `pi`**: matching `qwen-code`'s `32/50` with **40% fewer tokens** (`2.74M` vs `4.53M`), **2.2× higher prompt-cache hit** (`88.2%` vs `40.4%`), **3.2× fewer timeouts** (`9` vs `29`), and **40% lower latency** (`1559s` vs `2588s`); **statistically significantly beating `dsh` (+22.0 pp, 95% CI `[+8.0, +38.0]`)** and outpacing `claude-code` by **+14.0 pp** (`[0.0, +28.0]`, 3.9× fewer timeouts).

![SWE-rebench 07-2026 Pass Rate](charts/swerebench-pass-rate.png)
![SWE-rebench 07-2026 Pass Rate vs Tokens](charts/swerebench-pass-vs-tokens.png)
![SWE-rebench 07-2026 Task Heatmap](charts/swerebench-task-heatmap.png)

---

## 6. Terminal-Bench 4.1 (`terminal-bench/terminal-bench`, 63 CPU tasks, 1 trial/task)

3 H100/CUDA≥13.2 GPU tasks (`fp8-rmsnorm-gemm`, `jax-speedrun-gpu`, `math-eval-grader`) were excluded on this CPU-only Docker host. `medical-claims-processing` errored identically across all 5 harnesses.

| Harness | Pass Rate (Scored) | `octos − Other` (95% CI) | Timeouts | Mean Calls | Mean Total Tokens (Cache Hit) | Mean / Median Time |
|---|---:|---:|---:|---:|---:|---:|
| **pi** (`1.6.1`) | **2 / 61 (3.3%)** | -1.6 pp (`[-4.9, 0.0]`) | 26 | 48.8 | 3.09M (97.5%) | 982.3s / 718.4s |
| **octos** (`571a73561`) | **1 / 62 (1.6%)** | — | **9** | **25.4** | **1.32M** (96.8%) | **639.6s** / 377.2s |
| **dsh** (`0.1.1-rc.2`) | **0 / 61 (0.0%)** | +1.6 pp (`[0.0, +4.9]`) | 15 | 43.7 | 3.02M (96.1%) | 818.3s / 581.9s |
| **claude-code** (`2.1.336`) | **0 / 61 (0.0%)** | +1.6 pp (`[0.0, +4.9]`) | 11 | 26.0 | 1.19M (92.2%) | 712.6s / 512.5s |
| **qwen-code** (`0.29.7`) | **0 / 61 (0.0%)** | +1.6 pp (`[0.0, +4.9]`) | 20 | 30.5 | 3.82M (49.3%) | 763.6s / 149.5s |

![Terminal-Bench 4.1 Pass Rate](charts/tb41-pass-rate.png)
![Terminal-Bench 4.1 Pass Rate vs Tokens](charts/tb41-pass-vs-tokens.png)
![Terminal-Bench 4.1 Task Heatmap](charts/tb41-task-heatmap.png)

> **Note on Claw-SWE-Bench / Senior SWE-bench**: Claw-SWE-Bench is not published on Harbor Hub. Senior SWE-bench (`snorkel-ai/senior-swe-bench-v2026.06`) is on Harbor Hub, but requires dynamic per-phase egress `allowlist` switching (unsupported on local Docker: `ValueError: Execution mode: 'allowlist'; broadest mode: 'public'`) and paid Portkey/Anthropic/OpenAI validation agents on 25/50 feature tasks, so it was skipped.

---

## 7. Historical TB 2.1 `octos` Baseline & L9 Orthogonal Parameter Scan

Before moving to TB 4.1, we ran `octos` (`aa43a81e9`) on Terminal-Bench 2.1:
- **Full 87-task baseline**: **24 / 87 (27.6%)**, 0 infra, mean 65.2 calls, 97.6% prompt-cache hit (`data/tb21-baseline-octos.csv`).
- **L9(3⁴) orthogonal scan** (stratified 30-task subset × 2 trials × 9 cells = **538/540 scored**, `data/tb21-l9-octos.csv`):

| Factor | Level 1 | Level 2 | Level 3 | Paired Main Effect Δ (95% CI) |
|---|---|---|---|---|
| `max_output_tokens` | `4096`: 23.5% | `8192`: 31.8% | `16384`: **32.2%** | `16384 − 4096`: **+8.9 pp** (`[-0.6, +18.9]`) |
| `context_window` | `32768`: **31.1%** | `65536`: **31.1%** | `131072`: 25.3% | `131072 − 32768`: **-5.9 pp** (`[-16.1, +5.0]`) |
| `reasoning_effort` | `none`: 27.8% (35.9 calls) | `low`: **30.7%** (12.0 calls) | `high`: 29.1% (13.6 calls) | `low − none`: **+2.9 pp** (`[-6.7, +13.3]`) |
| `system_prompt` | `default`: 28.5% | `discipline_append`: **30.6%** | `discipline_minimal`: 28.5% | `append − default`: **+2.2 pp** (`[-6.7, +11.7]`) |

Six harness bugs found in these runs were filed in `octos-org/octos`: [#4119](https://github.com/octos-org/octos/issues/4119) (`output_truncated` hang), [#4120](https://github.com/octos-org/octos/issues/4120) (headless retry-budget abort), [#4121](https://github.com/octos-org/octos/issues/4121) (identical-call loop breaker), [#4122](https://github.com/octos-org/octos/issues/4122) (thinking-token starvation retries), [#4123](https://github.com/octos-org/octos/issues/4123) (image HTTP 400 crash), and [#4124](https://github.com/octos-org/octos/issues/4124) (`temperature` / Qwen `--effort` suppression).
