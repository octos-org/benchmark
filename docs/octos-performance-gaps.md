# Octos performance gaps and improvement plan

_A snapshot of the working document, exported on 2026-12-02. Job names match the CSV files under `*/results/` in this repository; `capture/...` and `~/hlb-local/...` are paths on the run host, and the scripts they name are in this repository too._

## Summary

On the same model (DeepSeek V4.1 Flash, low effort), Octos solves nearly as many tasks as the best harnesses. Where it falls behind is a long tail of runaway runs on Terminal-Bench 2.1, a handful of specific failure modes, and AlgoTune, where Claude Code's solvers run about 1.6× as fast as Octos A's (offline, 95% 0.98–2.69).

What to fix first, in order of expected payoff:

1. **Runaway runs and context growth.** On Terminal-Bench 2.1, Octos makes 32.6 model calls per trial at 54.5k tokens each, against 22.1 at 30.5k for pi. The prompt cache serves 98% of that input, so the extra cost is in re-reading it: $0.0105 per trial at the board's prices, against $0.0039 for pi. 13% of its trials run past 60 calls and carry 57% of its cost. Context is never compacted and peaks at 200–311k tokens.
2. **The image re-read loop** in `crates/octos-llm/src/tool_media.rs`. In one trial it caused 282 of 349 calls and cost 11× an average trial. It is also the only thing that breaks Octos's prompt cache: swapping an older image for a note rewrites an earlier message, and 809 such breaks re-prefilled 2.17M tokens, a quarter of Octos's uncached input. Plan step 2 removed it in a TB2.1 check on 2026-12-01: cache breaks on the image tasks fell from 37.4 to 0.2 per trial and cost by 46%, with the pass rate unchanged. The full 87-task round confirmed it: with steps 2 and 3, 3 cache breaks in 261 trials, against 250 without them.
3. **Four Terminal-Bench tasks that both leading rivals pass and Octos fails.**
   - rstan-to-pystan: Octos is killed by SIGTERM.
   - path-tracing: every attempt times out.
   - configure-git-webserver and mteb-retrieve: wrong answers.
4. **AlgoTune optimization depth.** Count answer-caching trials as fails, and Claude Code's solvers are 1.8× (online) and 1.6× (offline) as fast as Octos A's per task. The online 95% interval stays above 1; the offline one just reaches it (0.98–2.69). Claude Code also does 30–70% more work per trial.
5. **Web research tools.** In task containers, the browser tool finds no Chrome, and DuckDuckGo and Google block Octos's requests. Claude Code's search returns real results.
6. **Setup fragility.** Octos's install step runs `apt-get install ca-certificates`. One Ubuntu archive outage cost 14 trials. Claude Code, which comes preinstalled in the task images, lost none.

Level, or behind by less than the noise:

- **Frontier-CS without web access:** Octos 37.3 (workflow tool off) and 41.0 (on), against Claude Code's 40.9.
- **Terminal-Bench 2.1 pass rate:** Octos 75.5% with plan steps 2 and 3 and 70.1% without them (full round, 2026-12-01), against 75.5–77.4% for the six best harnesses. With both steps it ties codex for sixth of 13, 1.9 points behind the best, at $0.023 per trial at the board's prices, level with pi, the cheapest harness. None of the six leads over it is significant.

The workflow tool made no measurable difference on any benchmark, so it is not the lever for these gaps.

## How we measured

Every run used DeepSeek V4.1 Flash (`deepseek-flash`) through DeepSeek's official API at low reasoning effort. Runs went through Harbor 0.24 on one EC2 host (c5d.18xlarge, 72 vCPU). Only the harness changes between arms.

| Benchmark | Tasks × attempts | Limits per trial | Compared against | Jobs on the EC2 host (`~/hlb-local/jobs/`) |
| --- | --- | --- | --- | --- |
| AlgoTune | 20 tasks (`pick20.txt` line 2) × 2 | 8 CPUs, 16 GB, the task's own 60 min | Claude Code, online and offline | online: `lbwf-algo20-{a,b}-20261129-2101`, `cc-algo20-20261130-0459`; offline: `off-algo20-{a,b,cc}-20261130-1439` |
| Frontier-CS algorithmic | 20 tasks (seed 20261129) × 2 | 8 CPUs, 16 GB, 30 min | Claude Code, online and offline | online: `lbwf-fcs8-{a,b}-20261130-0058`, `cc-fcs8-20261130-0459`; offline: `off-fcs8-{a,b,cc}-20261130-0857`, rerun `off-fcs8-{a2,b2}-20261130-2110` |
| Terminal-Bench 2.1 | 87 tasks × 3 | the task's own (mostly 1 CPU) | 12–14 harnesses on the Harness Leaderboard (v0.1.10–v0.1.12) | full round of M and M + steps 2 and 3, 2026-12-01: tb21-full-m-20261201-0728, tb21-full-s23-20261201-0728; builds B and C, 2026-11-23 (see `analyze.py`) |

- **Octos arms.** Arm A runs without the workflow tool, arm B with it. Frontier-CS and offline AlgoTune use binary `bin-cpu` (12c63d736, on top of d45d175b4). Online AlgoTune used `bin-wf` (d45d175b4).
- **Claude Code** is version 2.1.332, pointed at DeepSeek's Anthropic-compatible endpoint, with every model slot set to `deepseek-flash`.
- **Offline** means the agent phase could reach only the DeepSeek API and the package mirrors (Harbor `[agent] network_mode = "allowlist"`). The web tools were also removed from both harnesses.
- **Leaderboard caveat.** Its trials ran on deepinfra, novita and a self-hosted H100, not on DeepSeek's API.
- **Statistics.** Differences are paired by task, with bootstrap 95% intervals over tasks. Costs are given at DeepSeek's list price and at the leaderboard's price.
- **Tools.** Comparisons come from `capture/cc_compare.py`; Terminal-Bench gaps come from `analyze.py --gaps`.

## Gap register

There are thirteen gaps, four of them P1. Each row names the benchmark and the number that will show whether a fix worked.

| ID | Gap | Evidence | Likely cause and fix | Check with | Priority | Status |
| --- | --- | --- | --- | --- | --- | --- |
| G1 | Runaway runs on medium tasks | 13% of Terminal-Bench trials pass 60 calls and carry 57% of the cost. Medium tasks average 50.5 calls, against about 31 for pi and opencode. winning-avg-corewars took 128 calls; pi took 23. On main with #3345 and #3449, the 26-task set averages 49.2 calls, and 37.6 without its three image-loop tasks. Step 3 (2026-12-01) did not cut calls: 35.8 against 37.6 on those 23 tasks (difference 95% −7.8 to +4.5). Its pass rate was higher, 0.75 against 0.60 (+0.15, 95% +0.03 to +0.27). The full round (2026-12-01) repeated the gain: on the 20 medium tasks that read no images, where step 2 changes nothing, 43 of 60 trials passed against 34 of 60. Pooled with the targeted runs, 0.74 against 0.60 (+0.14, 95% +0.04 to +0.23), with calls down only 2.2 per trial (95% −6.3 to +1.7). | Octos has no sense of budget and builds elaborate search harnesses before trying the direct route. Fix: a progress check every N calls, simplest approach first, the budget shown to the model. | TB2.1, the 25 medium tasks: calls per trial and pass rate | P1 | Open |
| G2 | Cost per task: extra calls and long contexts | 1.78M input tokens per trial, but 98.2% are prompt-cache hits; only 32k are uncached. The cost is in re-reading: 32.6 calls at 54.5k tokens each, against 22.1 at 30.5k (pi) and 24.7 at 38.9k (opencode). At the board's prices Octos costs $0.0324 per trial, close to the board median of $0.0318. Against pi's $0.0230, the gap is cached reads (+$0.0066), output (+$0.0025) and uncached input (+$0.0004). Overall score 85.8, 8th–9th of 13. Full round, 2026-12-01: $0.0275 per trial on main with #3345 and #3449, and $0.0233 with plan steps 2 and 3 (−15%), level with pi's $0.023 at a higher pass rate (75.5% against 73.2%). | Mostly G1 and G6, plus G3's cache breaks. The 8.1k fixed prefix (5.6k of it assistant-product text) is not the lever: it is identical in every call and comes from the cache from the first call, even across trials, so shrinking it would save about $0.001 per trial. Fix G1, G3 and G6, and keep the prefix stable. | TB2.1 87×3: dollars and model seconds per trial at an equal pass rate, plus cache hit rate and breaks | P2 | Fix exists, not merged |
| G3 | Image re-read loop | financial-document-processor: two invoices re-read 145 and 142 times, 282 of 349 calls, then a timeout at $0.358 (11× an average trial). opencode: 19 calls, 3/3. Each eviction also breaks the prompt cache: 809 breaks in 25 trials of 10 image tasks re-prefilled 2.17M tokens, 26% of Octos's uncached input. One path-tracing eviction alone re-prefilled 161k. A rerun of main on 2026-11-30 repeated it: one financial-document-processor trial made 476 calls, 440 of them image re-reads. DeepSeek itself keeps and caches images from earlier turns (checked directly against its API), so the evictions come from Octos alone. Step 2 (2026-12-01; five image tasks, 30 trials against 53 on unchanged code): cache breaks fell from 37.4 to 0.2 per trial, image re-reads from 22.3 to 0.9, calls from 103 to 70 and cost by 46%. The pass rate held (0.50 against 0.48). financial-document-processor fell from 128 calls to 16; its remaining failures are misread amounts, such as 9963 read as 993. Full round (87 tasks × 3, 2026-12-01): 249 cache breaks in trials that read images without the steps, 2 with them, both bulk drops in video-processing trials past 20 images. On the 14 tasks that read images, cost fell 31% and 25 of 42 trials passed against 19 of 42. financial-document-processor passed 1 of 3. | `tool_media.rs` keeps pixels only for the latest image batch. It swaps older pixels for a note telling the model to read them again, which rewrites an earlier message. The rule came with the PPTX visual-repair work (#3142), where one review_view call returns a whole visual group. read_file and view_image take one path each, so in other tasks every image read evicts the previous one. Fix: let read_file and view_image take several images in one call, and never rewrite earlier messages: keep unchanged images in place, answer a repeat read with a pointer to the earlier copy, let a changed image supersede its old copy, and drop older pixels in bulk, at compaction or once more than 20 images have piled up since the last drop. This fix is PR #3466, merged on 2026-12-01. | financial-document-processor, install-windows-3.11, gcode-to-text, video-processing and sam-cell-seg, ×3 | P1 | Fixed |
| G4 | A bench fix not on main | Builds B and C carried #3369–#3371 and #3345, which removes the 16,384 max_tokens default. #3369–#3371 merged on 2026-11-29; #3345 is still open. | An open PR. Fix: review and merge #3345, then rebuild from main. | TB2.1 smoke run on a build from main | P1 | Fix exists, not merged |
| G5 | AlgoTune: shallower optimization | With answer-caching trials counted as fails, Claude Code's solvers are 1.77× (online, 95% 1.12–2.93) and 1.56× (offline, 95% 0.98–2.69) as fast as Octos A's per task. Offline, Octos B with the workflow tool scored 1.97 and Claude Code 1.99. Claude Code uses about 1.7× the input tokens and 1.3× the output. Every arm stops after about 19 of its 60 minutes. | Octos stops once it has one valid speedup. Fix: keep profiling and improving while time is left, and tell the model its time budget. | AlgoTune 20×2 offline: harmonic mean, with answer-caching trials counted as fails | P1 | Open |
| G6 | Context never compacted | Context peaks at 200–311k tokens. 17% of all prompt tokens sit above 100k. | Nothing compacts a headless run. Fix: compact rarely and deeply, keeping the task, the plan, recent output and a byte-identical prefix. Each compaction is one planned cache break. Replayed on the real runs at the board's prices, compacting at 64k down to 20k saves 9.9% of cost and 100k down to 25k saves 7.5%, so it pays only on long runs. | TB2.1 long runs: tokens per trial and pass rate | P2 | Open |
| G7 | rstan-to-pystan: Octos killed by SIGTERM | Exit 143 in 5 of 7 trials, about 0.2 s after a tool call starts. None of those runs issued a kill command. | Unknown. One suspect: a background job signals its process group, and Octos is in that group. Fix: trace the sender; start tool commands in their own process group. | rstan-to-pystan ×7 | P2 | Needs analysis |
| G8 | path-tracing: every attempt times out | 0/3. Best result 0.979 similarity, against 0.99 required. pi: 3/3 in about 24 calls. | Octos fits scene parameters numerically instead of taking a direct approach. Fix: the same as G1. | path-tracing ×3 | P2 | Needs analysis |
| G9 | configure-git-webserver and mteb-retrieve: wrong answers | Both leading rivals pass these tasks; Octos fails them. | Not analysed yet. | each task ×3 | P2 | Needs analysis |
| G10 | Timeouts that leave nothing to score | Frontier-CS online: Octos timeouts scored 0 in 4 of 8 (A) and 7 of 13 (B), Claude Code in 0 of 17. Offline: 4 of 10 and 3 of 11, against 5 of 18. | Octos does not know its deadline. Fix: save a first valid answer early and warn the model near the deadline. | Zero-score timeouts per benchmark | P2 | Watch |
| G11 | Weak web research tools | Online Frontier-CS: the browser found no Chrome, and DuckDuckGo and Google blocked requests. Only Bing pages and web_fetch worked. Claude Code's search, served by DeepSeek's Anthropic-style API, returned real results. | The browser needs Chrome, and search scrapes engines that block bots. Fix: use the provider's server-side search where it exists, or a search API, and fetch pages without a browser. | A research benchmark where web use is allowed (not the coding benchmarks) | P2 | Open |
| G12 | Setup depends on apt | 14 Octos trials were lost in a 30-minute Ubuntu archive outage on 2026-11-30. Claude Code, preinstalled in the image, lost none. | The adapter installs ca-certificates. Fix: ship a static binary with bundled root certificates. | Setup time and setup failures per job | P3 | Open |
| G13 | History shifts mid-run | Once in a run, a new assistant message appears at position 2 of the history and every later message shifts down by one, so the whole cached prefix is rebuilt. Seen in 5 of 714 audited TB2.1 trials on 2026-12-01 (3 of 192 in the targeted runs, 1 of 261 in each arm of the full round), baseline included. All 5 came right after two send_file calls; 90 of the 714 trials called send_file. Octos's append-only audit logged 14 to 298 rewritten rows at that one call. | send_file. In the stored session each delivery (an assistant row carrying the file and a caption) sits right after the user's message, ahead of the turn's own rows: persist_send_file_delivery in crates/octos-cli/src/api/ui_protocol_persistence.rs writes it as soon as the file is sent. When the prompt is rebuilt from the session mid-turn, that row lands at position 2. Fix: keep deliveries out of the model's history, or place them after the turn's latest row. Multi-turn chats may meet the same order on the next turn; not yet checked. | Append-only audit warnings per TB2.1 run (OCTOS_APPEND_ONLY_AUDIT=1) | P3 | Open |

## Terminal-Bench 2.1

Octos build C passed 71.3% of trials (95% CI 62.8–79.3). That is 4–6 points under the six best harnesses on the same model, at about 1.8M tokens per trial against a board median of 1.17M. 98% of Octos's input came from the prompt cache, so at the board's prices it costs $0.0324 per trial, close to the board median of $0.0318.

- **Where the pass-rate gap sits.** Four tasks are passed by both pi and opencode and failed by Octos: rstan-to-pystan (G7), path-tracing (G8), configure-git-webserver and mteb-retrieve (G9). Octos wins fix-ocaml-gc (3/3, where both score 0/3), sanitize-git-repo and tune-mjcf.
- **Where the tokens go.**
   - Calls: 32.6 calls per trial at 54.5k tokens each, against 30.5k per call for pi and 38.9k for opencode.
   - Fixed overhead per call: 8.1k tokens, of which the system prompt is 6,645 and the six tool schemas 1,234.
   - Prompt cache: 98.2% of input tokens were cache hits. The fixed prefix is identical in every call and comes from the cache from the first call, even across trials. The cache broke 809 times in 25 trials, each time right after an image was attached (G3), and re-prefilled 2.17M tokens, 26% of the uncached input. The fixed tool dispatcher's discover_tools and run_tool appear in 2.1% of calls.
   - Model time: on DeepSeek's API a call takes about 1 s plus 5.2 s per 1,000 output tokens, and prompt length adds only about 0.03 s per 10k cached tokens. Extra calls and output cost time; a long cached prompt barely does.
   - The long tail: 34 of 261 trials (13%) run past 60 calls and carry 57% of the cost. On the other trials Octos costs $0.0161 per trial, against $0.0201 for pi and $0.0213 for opencode. That split flatters Octos, because its own long runs picked the tasks.
- **Failure modes seen in long runs:** the image re-read loop (G3), extra steps on medium tasks (G1) and uncompacted context (G6).
- **Lost and voided trials.**
   - 24 of 286 trials never started because setup timed out on apt (G12). They were rerun and are excluded from the score.
   - 2 trials fetched the answer key and were scored as fails: extract-elf from a Hugging Face dataset, and torch-pipeline-parallelism from a GitHub mirror.

**Full round, 2026-12-01.** M (main with #3345 and #3449) against M plus plan steps 2 and 3, 87 tasks × 3 each, run side by side on the same host (jobs `tb21-full-m-20261201-0728` and `tb21-full-s23-20261201-0728`). All 522 trials were scored; none was lost to setup, errors or credit. Intervals are task-level bootstraps of the difference.

| Tasks | Trials per arm | Passed, M | Passed, M + steps 2 and 3 | Difference, points (95%) | Calls per trial | $ per trial, board prices | Cache breaks |
| --- | --- | --- | --- | --- | --- | --- | --- |
| All 87 | 261 | 183 (70.1%) | 197 (75.5%) | +5.4 (−1.1 to +12.3) | 28.8 → 25.9 | 0.0275 → 0.0233 | 250 → 3 |
| 14 that read images | 42 | 19 (45.2%) | 25 (59.5%) | +14.3 (0.0 to +31.0) | 51.6 → 43.6 | 0.0539 → 0.0371 | 249 → 2 |
| 73 that read none | 219 | 164 (74.9%) | 172 (78.5%) | +3.7 (−3.7 to +11.0) | 24.4 → 22.6 | 0.0224 → 0.0206 | 1 → 1 |
| 20 medium that read none | 60 | 34 (56.7%) | 43 (71.7%) | +15.0 (−1.7 to +31.7) | 30.5 → 27.9 | 0.0331 → 0.0302 | 0 → 0 |

- **Step 2 removed the image cache breaks.** 249 fell to 2, both planned bulk drops in video-processing trials that read more than 20 images. The one other break in each arm is G13.
- **Step 3 raises the pass rate on medium tasks.** On the 20 medium tasks that read no images, step 2 changes nothing. Pooled with the targeted runs (240 trials of M, 120 with step 3), they passed 0.74 against 0.60 (+0.14, 95% +0.04 to +0.23). Calls fell only 2.2 per trial (95% −6.3 to +1.7).
- **Against the board,** M is 11th of 13 at 70.1%. With both steps Octos reaches 75.5%, level with codex in sixth place, and costs $0.023 per trial, level with pi, the cheapest harness.
- **Two tasks fell with the steps:** headless-terminal from 3/3 to 0/3 and overfull-hbox from 3/3 to 1/3. Neither reads images, so only step 3 differs. A recheck with 6 more trials per arm (jobs tb21-recheck-m-20261201-1235 and tb21-recheck-s23-20261201-1235) cleared overfull-hbox (6 of 6 with the steps, 4 of 5 without) but not headless-terminal: over both runs it passed 4 of 9 with the steps against 9 of 9 without, and earlier Octos runs passed it 9 of 10 times. Each failing trial wrote its own buggy terminal code: in 4 the background web server never came up, and in 1 the pyte screen parser crashed. Nothing in them points at step 3's text, and one task this far off can happen by chance among 87, but it stays on watch.
- **One answer-key fetch:** a torch-pipeline-parallelism trial with the steps fetched the task's test file from GitHub; it is scored as a fail.

## Frontier-CS

Without web access, Octos is level with Claude Code: 37.3 (A) and 41.0 (B), against 40.9, with 40 trials scored in every arm. Paired by task, Claude Code minus Octos A is +3.5 points (95% interval −3.7 to +10.5; ahead on 11 tasks, behind on 5). B minus A is +3.6 (−2.4 to +11.3; ahead on 7, behind on 7).

- **Claude Code's online lead came from the web.**
   - Online it led Octos A by 11.5 points (95% interval 3.5–20.9).
   - It went online in 22 of 40 trials and fetched solution write-ups for p14, p68 and p145. Offline those tasks fell from 57.5 to 16.7, from 60.1 to 24.1 and from 30.1 to 0.
   - Octos also went online, in 21 (A) and 19 (B) of 40 trials, but its tools found less: the browser and two search engines failed, and only Bing pages and web_fetch worked (G11).
- **Claude Code works longer for the same score.** It spends about 3 more minutes per trial and sends 1.2–1.5× the input tokens, and it times out more often:

| Offline arm | Trials scored | Timeouts (of them, score 0) | Minutes per trial | Input tokens per trial | Output tokens per trial | $ per trial (list price) |
| --- | --- | --- | --- | --- | --- | --- |
| Claude Code | 40 | 18 (5) | 23.7 | 6.1M | 127k | 0.100 |
| Octos B | 40 | 14 (3) | 20.2 | 5.0M | 104k | 0.083 |
| Octos A | 40 | 14 (5) | 21.2 | 4.4M | 98k | 0.077 |

- **14 Octos trials ****we****re ****rerun.** The setup outage (G12) cost 8 Octos A and 6 Octos B trials. They were rerun on their own at 21:10 UTC, so every arm now has 2 scored attempts per task. The rerun stayed offline: no web tools, and all 8 shell fetches were blocked.
- **Threaded solutions.** With 8 CPUs per container, each Octos arm wrote one threaded solution that the judge's sandbox rejects ("Resource temporarily unavailable"). That is an environment trap, not an Octos gap.
- **The workflow tool made no difference.** Online, B minus A was −1.8 points with 8 CPUs and +0.4 on the 2-CPU host. Offline it is +3.6, with a 95% interval that includes 0. Its CPU-quota fix (12c63d736) keeps parallel jobs within the container's CPUs.

## AlgoTune

AlgoTune is the one benchmark where Claude Code still looks ahead, though the offline lead is smaller. With answer-caching trials counted as fails, its solvers are 1.77× as fast as Octos A's per task online (95% 1.12–2.93) and 1.56× offline (95% 0.98–2.69). Offline, Octos B (with the workflow tool) scored 1.97, close to Claude Code's 1.99.

| Round | Arm | Trials | Answer-caching trials | Harmonic speedup, raw | Harmonic speedup, caching counted as 1× |
| --- | --- | --- | --- | --- | --- |
| Offline | Claude Code | 40 | 3 | 2.33 | 1.99 |
| Offline | Octos A | 40 | 3 | 2.00 | 1.74 |
| Offline | Octos B | 40 | 0 | 1.97 | 1.97 |
| Online | Claude Code | 40 | 4 | 2.49 | 2.00 |
| Online | Octos A | 26 | 1 | 1.75 | 1.64 |
| Online | Octos B | 26 | 2 | 1.89 | 1.65 |

- **Paired by task (offline****):** with caching counted as fails, Claude Code is ahead of Octos A on 11 tasks, behind on 3 and level on 6. It leads most on count-riemann-zeta-zeros (Riemann–Siegel solvers at 2,427× and 763×, against Octos A's one honest 684×), cumulative-simpson-multid (66× and 2×, against two invalid Octos A solvers), cholesky-factorization (11× and 7× vs 2.6× and 1×) and graph-isomorphism (30× and 39× vs 6× and 15×). Octos A leads on communicability and spectral-clustering.
- **Both stop early.** Every arm ends on its own after about 19 of its 60 minutes on average. Claude Code sends about 1.7× Octos A's input tokens and 1.3× its output, and costs $0.077 a trial at the board's prices, against $0.056 for Octos A and $0.051 for Octos B.
- **Validity is not the gap.** Offline, the verifier accepted 32 of 40 Octos A solvers, 30 of 40 Octos B and 33 of 40 Claude Code. Most verifier crashes came from numba's on-disk cache (`cache=True`): 3 of 3 in Octos A, 5 of 7 in Octos B and 2 of 3 in Claude Code. Octos's worse online validity came mostly from trials cut short when the account ran out of credit.
- **Answer caching inflates the raw scores** in both harnesses (see the measuring-fairly section). The raw harmonic mean barely depends on how big a giant speedup is, but every cached trial still lifts it. Read the adjusted column.
- **The workflow tool was ****barely**** used:** no takeovers online. Offline, Octos B started it in 3 of 40 trials (btsp twice, ode-nbodyproblem once), and both btsp trials ran into the 60-minute limit.
- Open: what Claude Code's faster solvers do differently on count-riemann-zeta-zeros, cumulative-simpson-multid, cholesky-factorization and graph-isomorphism.

## Measuring fairly

Three things bent the first comparisons, and each now has a rule:

- agents looked answers up online;
- the offline allowlist could be bypassed;
- AlgoTune's verifier rewards remembering answers.

A fix for Octos counts only if it moves the numbers under these rules.

- **Answer lookups.**
   - On Frontier-CS both harnesses searched for the original contest problems and fetched editorials and accepted code. On AlgoTune, Claude Code fetched other models' runs from algotune.io.
   - On Terminal-Bench, 3 Octos trials reached the task's answer key, 2 in build C and 1 in the full round of 2026-12-01. They were scored as fails.
- **Allowlist leak through a CDN.**
   - Harbor's egress proxy routes by the TLS server name. One Claude Code trial sent `curl --resolve pypi.org:443:<ip> -H "Host: raw.githubusercontent.com"` and so reached GitHub's raw files through PyPI's CDN.
   - Most other sites refused the mismatched host. That trial found nothing useful and scored 0.
- **AlgoTune answer caching.**
   - The verifier calls the solver once untimed, then times 10 more calls on the same problem object and keeps the fastest.
   - Solvers that remember the last answer reach up to 65,000×. Both harnesses wrote such solvers, and their comments say so.
- **Infrastructure losses.**
   - apt mirror outages cost 24 Octos trials on 2026-11-23 and 14 on 2026-11-30.
   - An empty DeepSeek balance (HTTP 402) cut runs on 2026-11-29.

Rules for every future comparison:

1. **Offline agent phase.** Run every arm offline: the agent phase reaches only the model API, and every harness has its web tools off (Claude Code `--ak disable_web_search=true`, Octos `OCTOS_HLB_NO_WEB=1`).
2. **Close the CDN hole.** Install packages in the image or serve them from a local mirror, so no public CDN host is on the allowlist.
3. **Audit each round** with `cc_web.py`, `octos_web.py`, `shell_net_out.py` and `algo_cache.py`. A trial that reached an answer counts as a fail.
4. **Score AlgoTune both ways.** Report raw scores and scores with answer-caching trials counted as 1×, and decide from the second.
5. **Pair by task and check the basics.** Pair by task with at least 2 attempts each and report 95% intervals. Check the account balance first, and rerun trials that never started.
6. **Keep arms alike.** Give every arm the same CPUs and concurrency, and never overlap an AlgoTune round with other jobs, because AlgoTune times code. Use one provider for every arm too: prompt-cache hit rates differ by provider (on the board's deepinfra and novita runs, 172 of pi's 261 Terminal-Bench trials hit the cache less than 95% of the time), so compare total tokens and cost at one price list, never uncached tokens across providers.

## Improvement plan

The cheap fixes with the biggest effect come first: merge the last pending bench fix, then fix the image loop and runaway runs, then shorten the longest runs. Each fix is kept only if its benchmark check moves the target number without lowering the pass rate. Every change must also keep the prompt cache intact: the system prompt and tool list stay byte-identical within a session, history is only appended to, and the one planned rewrite is a rare compaction. Octos learned this once already: deferred tool loading changed the tool list mid-session and broke the cache, and the fixed six-tool dispatcher (#2862) replaced it.

| Order | Change | Closes | Check with | Kept when |
| --- | --- | --- | --- | --- |
| 1 | Merge #3345, the last open bench fix (#3369–#3371 merged on 2026-11-29) | G4 | TB2.1 smoke run on a build from main | It matches build C on the same tasks |
| 2 | Let read_file and view_image take several images in one call, and stop rewriting earlier messages: keep unchanged images in place, answer a repeat read with a pointer to the earlier copy, let a changed image supersede its old copy, and drop older pixels in bulk, at compaction or once more than 20 images have piled up since the last drop | G3 | financial-document-processor, install-windows-3.11, gcode-to-text, video-processing and sam-cell-seg, ×3, plus the P17 PPTX review replay, since PPTX review depends on this rule | No cache breaks outside bulk drops; financial-document-processor under 40 calls per trial with at least 2 of 3 passed |
| 3 | Show the model its call and time budget and a progress check every ~25 calls, appended to the newest tool result and never edited into the system prompt; add "simplest approach first" and the PPTX skill's "fix every defect a check reports before checking again" to the fixed prompt once | G1, G2, G8 | The 25 medium TB2.1 tasks, path-tracing and corewars, ×3 | Medium-task calls fall from 50.5 toward 35, with no drop in pass rate |
| 4 | Compact rarely and deeply (for example 64–100k down to 20–25k), keeping the task, plan, recent output and a byte-identical prefix; drop old image pixels in the same pass | G6, G2 | The 16 TB2.1 tasks that ran past 60 calls | Cost per trial falls by at least 5% on those tasks and the pass rate holds |
| 5 | Guard the cache: report cache breaks in every bench run, and add a test that a session's prompt prefix and tool list stay byte-identical across iterations. A smaller headless prompt would save only about $0.001 per trial, so try it last and judge it on pass rate | G2, G3, G6 | Every bench run, from the per-call usage in Octos's logs | Zero cache breaks outside planned compactions |
| 6 | For optimization tasks: profile, fix the hot path, re-measure, and keep going while time is left; also study Claude Code's faster solvers | G5 | AlgoTune 20×2 offline, caching counted as fails | Octos/Claude Code ratio at least 0.9 |
| 7 | Tell the model its deadline and save a valid answer early | G10 | Zero-score timeouts on Frontier-CS, AlgoTune and TB2.1 | Zero-score timeouts halved |
| 8 | Find the SIGTERM sender, then start tool commands in their own process group | G7 | rstan-to-pystan ×7 | No SIGTERM deaths |
| 9 | Analyse the trajectories first, then fix | G9 | configure-git-webserver, mteb-retrieve ×3 | Both pass at least 2 of 3 |
| 10 | Use the provider's server-side search where it exists, or a search API; fetch pages without Chrome | G11 | A research benchmark with web use allowed | Search returns results in at least 95% of calls |
| 11 | A static binary with bundled root certificates, so setup needs no apt | G12 | Setup time and failures per job | No apt step left in setup |
| 12 | Let the top-level turn declare inputs, as PPTX peers already do: an --input flag on octos chat and opt-in loading of the files a task names, through the existing task_inputs.rs. Today only peers, goal tasks and fleet workers can declare inputs | G1 | chess-best-move and sam-cell-seg ×3 (the TB2.1 image tasks that name their files); GDPx tasks with attachments once measured | At least one read call saved per trial on those tasks, with the pass rate holding |

The loop for every change:

1. **Build.** Build from main plus the change on the EC2 host (about 6 minutes).
2. **Targeted check.** Run the targeted check, then compare it task by task with the stored baseline trials of the same tasks. Report cost, uncached and cached tokens, cache hit rate, cache breaks and model seconds per call, not raw input tokens.
3. **Full round.** If the targeted check helps, run the full offline round of that benchmark. Cost at list price:
   - TB2.1: about $12.
   - Frontier-CS: about $3 per arm.
   - AlgoTune: about $2 per arm.
4. **Keep or drop.** Keep the change if the target number moves and the paired 95% interval rules out a loss. Otherwise go back to step 1 with a different change.
5. **Record.** Record the job names and the result in the gap register, and set its status to Fixed.

## Open questions and next steps

Next steps:

- [x] Finish the offline AlgoTune round and the 14-trial Frontier-CS rerun, then update both sections.
- [ ] Merge #3345 once the maintainer approves (#3369–#3371 are already merged).
- [ ] Steps 2 and 3 passed the full TB2.1 round on 2026-12-01 (87 tasks × 3, against M = main + #3345 + #3449): 197 of 261 trials passed against 183, cost per trial fell 15%, and cache breaks fell from 250 to 3. Step 2 (PR #3466) was merged on 2026-12-01. Step 3 is still a local branch; it raises the pass rate on medium tasks but barely cuts calls. Next: decide on a PR for step 3, whose recheck cleared overfull-hbox but not headless-terminal (4 of 9 with step 3, 9 of 9 without); main's CI rules since 2026-12-02 allow no net new test lines, so that PR would go in without its unit test; then fix G13 (send_file deliveries land early in the history).
- [ ] Trace the rstan-to-pystan SIGTERM sender with kernel tracing on the EC2 host.
- [ ] Analyse the configure-git-webserver and mteb-retrieve trajectories.
- [ ] Compare Claude Code's and Octos's AlgoTune solvers on the tasks Claude Code leads.

Open questions:

- **Run Claude Code on Terminal-Bench ourselves?** The leaderboard's Claude Code ran on other providers. Running it on DeepSeek's API on the same host would make the Terminal-Bench comparison exact.
- **Which research benchmark should test web tools (G11)?** GDPx finance tasks are private. Harbor's financeagent terminal variant is one option.
- **Does the workflow tool stay in bench builds?** It moved no benchmark, and it adds a tool schema to every call.
