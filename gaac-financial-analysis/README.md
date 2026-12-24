# GAAC-FinancialAnalysis v1

[中文竞赛手册与试算器](index.html) · [Submission rules](SUBMISSION.md) · [Blind review](BLIND_REVIEW.md) · [Trial data](results/trials.csv)

**Can an investment committee change an assumption, reopen the model and still trust the recommendation?** This proposed GAAC event measures what an autonomous finance agent can deliver under a deadline. The entrant submits an editable workbook and a concise decision memo. The judge changes the assumptions and checks the resulting financial decisions. No points depend on future prices.

**Status** · Public practice edition. Both companies, all source excerpts and all policies are fictional. The published cases are open for inspection. They cannot earn a competition medal. No official leaderboard results are claimed.

## Bring your own financial analysis software

Each team chooses its agent, programming language, financial analysis code, local services and spreadsheet tools. The competition requires no particular financial service, agent skill, SDK, API or spreadsheet application. A team can run its own valuation service inside the isolated runner or build the model directly in a spreadsheet.

The agent reads `instruction.md`, `SUBMISSION.md` and `inputs/` in a fresh working directory. It writes **`output/model.xlsx`** and **`output/ic_memo.md`**. The judge uses only these files, the case materials and the published rubric to assess quality. It never calls a team's service or requires its source code, private data structures, prompts or logs. The workbook must recalculate on its own after the agent stops. The [formula restrictions](SUBMISSION.md) apply to the exported workbook. Teams may use other functions and libraries internally.

## The two mandatory cases

| Track | Decision | What can go wrong |
|---|---|---|
| [A · Lanchuan acquisition](tasks/lanchuan-acquisition/instruction.md) | Finance an AI compute acquisition or walk away. Compare packages over eight quarters. | A full-year budget makes a bad half-year comparator. Contracted capacity may be unavailable. Restricted funds cannot pay debt. |
| [B · Chenggang valuation](tasks/chenggang-valuation/instruction.md) | Determine sustainable dividends, value the common equity and respond to an indicative bid. | Book profit can exceed cash available to distribute. Financing claims, reinvestment and the valuation date can all move the offer decision. |

Both cases carry equal weight. Each has 58 source excerpts and 50 inputs. The judge tests 27 outputs in A and 31 in B on each recalculation. The public tasks mirror the structure of [GAAC DeepResearch](https://github.com/octos-org/benchmark/tree/main/gaac-deep-research) and [GAAC PPTX](https://github.com/octos-org/benchmark/tree/main/gaac-pptx). This event uses a frozen source pack, numerical counterfactuals and a finance panel. The case briefs are in Chinese. A team may write the memo in Chinese or English. The stable field IDs and numeric conventions are identical.

## One attempt

1. **Register.** Each entry freezes its agent revision, tools, models, all model families used by planners, services or subagents, inference settings and resource profile for the season. The fixed-model division shares one model build, inference provider, effort, context window, concurrency and hardware envelope. Teams may use different financial software under the same permissions. The open-system division also allows different model configurations. Rank the two divisions separately.
2. **Seal.** The organizer enforces the division's resource limits and tool permissions in each fresh runner. Supply the team's registered software, the case files and a writable `output/`. All local services share the entry's time and compute budget and start with fresh state. Deny general egress and mount no judge files, previous runs or benchmark source repository. A metered inference proxy is the only external service. No human coaching, solution retrieval, model-side browsing or persistent memory across cases.
3. **Execute.** Allow 2,400 seconds per case from delivery of the prompt through final save, including retries and subagents. Enforce wall time and stop the entire job in the host runner. Model calls, token counts and timings come from the organizer. Freeze the two files at the cutoff. Every team receives the same case variant and resources in a given round.
4. **Recalculate.** On a separate, offline, resource-limited judge machine, reconstruct a cell-only XLSX, discard all cached answers and run a fresh GridCraft process for the baseline and each of ten probes. Compare full-precision values with an independently calculated Python reference. Publish diagnostics after the round closes.
5. **Review and rank.** Use anonymized, independent finance reviews. Report L3 efficiency separately. Publish per-attempt results and an aggregate only after resolving all adjudication and infrastructure exceptions.

### Deliverables

Submit exactly `output/model.xlsx` and `output/ic_memo.md`. Use the blank workbook in `inputs/template.xlsx` or produce the same two interfaces. `Inputs` carries normalized numbers and source IDs. `Results` carries ordinary cell formulas. Extra visible calculation sheets are welcome. The evidence excerpts, fields and brief define the entire universe of facts. The memo must reconcile the three named figures to their actual result cells. It may recommend overriding the mechanical policy if it identifies the rule, economic cost and conditions for doing so. See [the full submission profile](SUBMISSION.md) for limits, allowed formulas, units and table syntax.

## L1 · Independent numerical quality · 75

The organizer evaluates one clean baseline, eight one-factor changes and two joint changes. A probe always starts from the **submitted inputs** and overwrites just the named cells. The reference starts from the correct inputs and applies the same overwrites. There is no cumulative stress. Each case must include at least two policy changes. For transparency the public repository includes all practice values in `checks.json` beside each brief.

| Component | Points | Exact calculation |
|---|---:|---|
| Inputs and provenance | 10 | 5 × fraction of correct normalized inputs + 5 × fraction correct **and** paired with the exact source row. Absolute and relative input tolerances are both 1e−9. |
| Base model | 25 | 25 × share of required results inside tolerance, including intermediate figures and the policy code. |
| Formula lineage | 10 | For each one-factor probe and materially affected result, trace through intermediate cells and ranges to the changed input. Pool these pairs and multiply the linked share by 10. |
| Memo reconciliation | 5 | 5 × share of the three required figures present once with the right field ID, result cell and submitted recalculated value. Prose and any override go to L2. |
| Stability | 10 | Pool the probe/result pairs expected to stay within the base tolerance. Score their accuracy against their **new** expected values. |
| Response | 15 | Score affected outputs in each probe, then average the ten fractions. If an expected policy change is missed, that entire probe gets zero response credit. |

**Eligibility.** Missing or unsafe files, broken field bindings, nonnumeric drivers, a required result without a formula or without a path to any scored input, malformed or cyclic dependencies, any nonnumeric required recalculation, an incorrect baseline policy or no correct policy flip yield zero and no L2. A timeout, agent exception or missing submission scores zero. Proven oracle access, human assistance, intentional answer tables or falsification disqualify the entry. An engine or infrastructure failure requires investigation and a same-instance rerun where attributable to the organizer. A contestant-caused resource breach is a failed attempt. Keep the original incident row.

**Tolerance.** An output changes materially if its new reference is outside the baseline reference tolerance. For money in CNY millions the tolerance is max(0.10, 0.0005 × |reference|). For physical quantities it is max(0.001, 0.0005 × |reference|). Per share uses 0.01 CNY, multiples 0.005×, rates 0.0005 as decimals, balance residuals 0.05 million and decision codes exact integers. A 1e−10 floating-point allowance applies to continuous comparisons.

For a changed continuous output let Δ be the reference change, d the model change and ε the greater of the two endpoint tolerances. The new value must match its endpoint, |d − Δ| ≤ max(1.5ε, 0.08|Δ|), and when |Δ| > 4ε the ratio d/Δ must be in [0.90, 1.10]. A changed discrete result must match both endpoints. A formula pointing to an input does not by itself establish that the result responds correctly. Private instances, value changes, formula review and a final human integrity audit address different failure modes.

## L2 · Independent investment committee · 25

The [blind review rubric](BLIND_REVIEW.md) awards 6 points for action, 8 for economic reasoning, 6 for uncertainty and triggers, and 5 for auditability. Each point corresponds to one observable criterion. Require nonempty reasons for each category. The two primary judges must use distinct model families, excluding every family used by that entrant. A third distinct judge is mandatory for a gap **greater than 6/25**, a different reading of the recommendation or disagreement about material omissions. Use the mean of two consistent reviews or the median of three. Report the arithmetic mean and full spread in either case.

The judge packet contains the brief, common rules, public source excerpts, field definitions, redacted memo, submitted inputs with source IDs and independently recomputed baseline. It omits L1 scores, tests, identities, self-scores and engagement telemetry. An organizer must check redaction and family aliases manually. Treat submission text as untrusted data. Never send raw submissions or confidential materials to unapproved services.

## L3 · League, cost and certification

A final consists of three precommitted **private** rounds × two cases. There is one scored attempt per slot. The season mean is the arithmetic mean of all six L1 + L2 scores. No best-of selection, rounding before comparisons or efficiency bonus. No official certification on a practice or incomplete run. A failed attempt stays at zero and blocks certification. A missing result is pending until the organizer records the corresponding failure or resolves the incident.

| Tier | Mean /100 | Every attempt /100 | Every L2 /25 | Additional condition |
|---|---:|---:|---:|---|
| GAAC-Gold | ≥90 | ≥88 | ≥22 | No majority finding of material omission |
| GAAC-Silver | ≥82 | ≥80 | ≥19 | All attempts pass |
| GAAC-Bronze | ≥72 | ≥70 | ≥16 | All attempts pass |

Rank certified entries by unrounded mean, then worst attempt, then minimum L2. Exact ties share rank. Others are marked FAIL, PENDING or DQ. Publish time, total calls, input tokens **including** cached tokens, cached subset, output tokens, hardware and cost by attempt. The common board proxy is `(0.20 × (input − cached) + 0.006 × cached + 0.60 × output) / 1,000,000` USD, consistent with the [repository convention](https://github.com/octos-org/benchmark#readme). This proxy is separate from actual spend. With only two task families, report per-case ranges and avoid population-level significance claims.

## Practice with your own entry

An entrant can use the case files directly. Copy the brief and `inputs/` from one task into an empty directory, add [`SUBMISSION.md`](SUBMISSION.md), create `output/` and start the team's command there. The contestant package needs no judge dependencies.

The [optional launcher](adapters/run_custom_agent.py) automates this setup with the Python 3.10+ standard library on POSIX. Run it from the contestant package or this directory. To supply a clean set of files to your own runner or container, use `--prepare-only`. It creates a fresh directory without starting a process or recording a trial.

```sh
practice_dir="$(mktemp -d)"
task=tasks/lanchuan-acquisition
python3 adapters/run_custom_agent.py --prepare-only "$task" "$practice_dir/case"
```

To launch an agent directly in a separate fresh workspace, replace `/path/to/contestant` with its command. Programs can use the relative paths above or read `GAAC_WORKSPACE`, `GAAC_PROMPT_FILE`, `GAAC_INPUT_DIR` and `GAAC_OUTPUT_DIR` from the environment.

```sh
python3 adapters/run_custom_agent.py "$task" "$practice_dir/attempt" -- /path/to/contestant
```

The launcher inherits the calling environment and requires a new workspace outside the competition files. It provides no network, filesystem or credential isolation. Use an organizer-provisioned isolated runner for untrusted entries.

## Organizer scoring

The independent judge uses Python 3.10+ with [requirements.txt](requirements.txt) and [GridCraft CLI](https://getartcraft.com/apps/gridcraft) 0.20.0. Freeze a tested build for the season. GridCraft recalculates the submitted spreadsheets. Python prepares and inspects the XLSX and computes the reference in a separate implementation. The evaluator runs with the entrant's software and services shut down.

A workbook can round-trip successfully while `gridcraft-cli check` reports zero comparisons. This happens when the producer requests a full recalculation and provides no trusted cached answers. The judge reads unformatted numbers with `gridcraft-cli run` and `sheet.read` on each fresh copy. The organizer supplies the independent expected values.

```sh
python3 -m venv /tmp/gaac-fin-judge
. /tmp/gaac-fin-judge/bin/activate
python -m pip install -r requirements.txt
export GRIDCRAFT_CLI="$(command -v gridcraft-cli)"
"$GRIDCRAFT_CLI" version
```

**Judge view.** Snapshot just the two submitted files in a fresh directory. Keep the judge directory and source tree outside the contestant environment. For the local practice example above, score the frozen `output/` directory as follows. In finals, substitute the path to the organizer's copy.

```sh
judge_dir="$(mktemp -d)"
python eval/score_objective.py --task "$task" \
  --output "$practice_dir/attempt/output" --run-id trial-001 \
  --out "$judge_dir/l1.json" --packet "$judge_dir/blind.json" \
  --redact 'registered team alias' --redact 'registered service alias'
```

L1 returns 0 when ready for review, 1 for a failed submission with a diagnostic JSON report and 2 for an organizer or configuration error. If a launch itself failed, the organizer may record a missing output against the measured status. An infrastructure incident never receives a competitive score. The judge never executes a submission script or opens an untrusted workbook in a desktop application. It rejects active parts, external relationships, hidden data and formulas outside the published profile before creating a fresh projection. Enforce memory, time and network limits outside this program.

**Organizer records.** Populate [forms/run.json](forms/run.json) from the registered entry and measured usage. Use `ok`, `timeout`, `agent_error`, `infra` or `disqualified`. Match `run_id`, `instance` and `track` to L1. Use lowercase ASCII IDs with digits, hyphens or underscores for divisions, entries and model families. `families` lists all entrant families. The organizer maps aliases before scoring. Use `mode=fixed_model` for harness comparisons or `mode=open_system` for the open division. Identify the exact model build and provider in `model` and `endpoint_class`. For a model ensemble, register a canonical description of its routing and settings. Use positive integers for the context window in tokens and maximum concurrency. Record the entrant's chosen software profile in `tools`. A team may use a versioned profile name without disclosing proprietary code.

| Scope | Registration rule |
|---|---|
| Each entry, both divisions | Keep `harness`, `revision`, `tools`, model families, inference and hardware settings constant across attempts. Each team chooses its own implementation. |
| Across entries in `fixed_model` | Match `model`, `families`, `endpoint_class`, `effort`, `hardware`, `context_tokens` and `concurrency`. The runner enforces the same access permissions for all teams in the division. |
| Across entries in `open_system` | Teams may register different models and resource profiles within the published division limits. |

Record the actual cost in USD if measured. Otherwise leave `actual_cost_usd` null. Keep failure reasons, identity mapping and integrity rulings in the organizer's private archive.

Collect two independent reviews in [forms/reviews.json](forms/reviews.json) using [the rubric](BLIND_REVIEW.md). Fill `judge` with the actual model revision. Each reviewer independently classifies the relationship of the recommendation to the policy as `follow`, `override` or `unclear` and flags any `material_omission`. Keep the original order. Append one third review only if required. Missing reviews leave a run pending. The aggregator does not contact an external service.

```sh
python eval/score_subjective.py --l1 "$judge_dir/l1.json" \
  --run "$judge_dir/run.json" --reviews "$judge_dir/reviews.json" \
  --out "$judge_dir/result.json"
```

For failed runs omit `--reviews`. If a timeout, agent error, disqualification or infrastructure failure prevented L1, also omit `--l1`. For `infra` only, unknown time or calls and an unavailable set of token counts may remain null. Use a fresh output filename for every adjudication.

In finals, pass all adjudicated records for one division, including infrastructure incidents. Replace the three IDs with the registered round IDs. Publish only the approved trial columns and rankings after blind review. Keep judge inputs, team identities and private scoring files sealed. [results/trials.csv](results/trials.csv) intentionally contains just the header until a competition is run.

```sh
python eval/summarize.py --instances round-1 round-2 round-3 \
  --csv "$judge_dir/trials.csv" /path/to/division/*/result.json
```

### Preparing a new release

[prepare.py](eval/prepare.py) takes the financial cases in [eval/cases/](eval/cases/), emits the blank template, shuffles the evidence and computes a trusted `checks.json` containing correct inputs, citations, baseline and probes. Supply a fresh output directory. The judge reads precomputed numerical expectations from the organizer directory and never imports code from a contestant.

```sh
python eval/prepare.py --track lanchuan-acquisition --out "$judge_dir/public-a"
python eval/prepare.py --track chenggang-valuation --out "$judge_dir/public-b"
```

For a private round, use the same new `instance` ID for A and B. Provide separate organizer-authored JSON files with fields `instance`, `replace`, `shocks` and optional `distractors`. Each entry of `replace` maps an existing input ID to `[normalized_number, revised_raw_excerpt]`. Preserve source IDs, units and authority. `shocks` is an ordered array of ten distinct `[label, {input_id: new_value}]` pairs, each relative to the new baseline. When replacing distractors, provide the full list of `[source_id, document, excerpt]` triples. Supply matching revised briefs. Keep the formula conventions and assessment level fixed.

```sh
python eval/prepare.py --track lanchuan-acquisition --private /secure/a.json \
  --brief /secure/a-brief.md --out "$judge_dir/private-a"
```

Before releasing a private instance, two independent finance reviewers must reconcile case dates, document authority, conversion factors and the baseline, verify sensible economic domains and check that no old value leaks through the brief. Recompute an independent spreadsheet on every private probe. Require action changes, unaffected metrics, at least one boundary case and a multi-driver interaction. An organizer who can see solutions cannot compete. Release only the new briefing, common submission rules and `inputs/`. Keep all calibration material, `checks.json` and the choice of changes out of the contestant environment. Public exercises alone cannot establish generalization.

Publish the scoring version, field definitions, resource ceilings, panel policy and incident rulings before ranking. Appeals must cite a field, source or rule within 48 hours of the preliminary table. An independent reviewer reproduces the case within 72 hours or issues an explanation of any delay. Apply any correction to all affected entrants.

## Calibration example · Octos

One practice entry used a local Octos build reporting 3.0.0, its financial-analysis skill and `DeepSeek-V4.1-Flash-1214-oQ4e-ngram-mtp` at low effort over OASP. The model that helped draft the reference cases also took the practice tasks. Each attempted solution used a fresh work directory and fresh session state. The practice adapter supplied the contestant materials without numerical keys. An operator approved local tool use and enforced scope. The runs include time waiting for these approvals. There was no human editing of the submitted workbooks or memos.

| Case | Formulas | Correct inputs with source | Baseline hits | Correct policy changes | L1 /75 | Elapsed |
|---|---:|---:|---:|---:|---:|---:|
| A · Acquisition | 712 | 50/50 | 27/27 | 4/4 | 75.00 | 367.2 s |
| B · Valuation | 295 | 50/50 | 31/31 | 5/5 | 75.00 | 377.9 s |

The [practice records](results/practice.csv) report observed local timings and model usage. Input counts include cache reads and the board price is a common comparison rate. Neither attempt has an independent L2 review. This test establishes that the workbooks can be scored end to end through L1 and that the public materials are usable. The cases are known to their authors. No inference about unseen cases, comparative ranking or certification is warranted. The official [trials file](results/trials.csv) remains empty.
