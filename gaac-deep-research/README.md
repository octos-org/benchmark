# GAAC-DeepResearch v1 — Contestant Agent Competition Protocol & Acceptance Standard

> **Interactive HTML Competition Spec & Rubric Portal:** open [`index.html`](index.html) in any browser for the full Chinese/English competition workflow, dual-track briefs, organizer unified search backend guide, L1/L2/L3 rubrics, GAAC certification tiers, and verified baselines.
> **Arena Unified Search & Self-Hosted SearXNG Deployment Guide:** see [`SEARCH_BACKEND.md`](SEARCH_BACKEND.md) and turnkey configs in [`infra/searxng/`](infra/searxng/).

**GAAC-DeepResearch v1** is a standardized, **strictly contestant-facing, agent-agnostic, and model-agnostic** competition benchmark for evaluating autonomous Deep Research agents (any custom Python/Rust/LangGraph/CrewAI/AutoGen agent, Claude Code, Codex, OpenCode, Octos, or commercial research system — **never bound to Octos**) on real-world, open-web bilingual industrial & financial due-diligence tasks.

Unlike trivia QA or synthetic retrieval benchmarks, GAAC-DeepResearch tests **noisy entity disambiguation, primary-filing (PDF annual report / regulatory release) grounding, multilingual cross-verification, epistemic honesty under undisclosed metrics & secondary-source traps, end-to-end illustrated single-file offline HTML delivery, and cost/latency efficiency**.

---

## 1. Competition Protocol (5-Stage Contestant Workflow)

Any contestant team submits a runnable agent entrypoint (CLI, Docker container, or shell adapter). The competition never requires any vendor-specific SDK, MCP server, or harness.

| Stage | Owner | Exact Rule & Artifact |
|---|---|---|
| **Stage 1 · Entry Registration & Environment Declaration** | Contestant | Declare: (a) model(s) & reasoning effort; (b) agent framework / custom repo + commit SHA; (c) **search backend class** (`open_web_searxng`, `commercial_search_api`, or `provider_builtin_search`); (d) inference topology (`single_node_local` vs `cloud_api`). |
| **Stage 2 · Blind Sealed Execution** | Judge Runner | Runner provisions an empty workspace containing **only** `instruction.md` (100% neutral; zero vendor/tool hints) and `output/`. Agent runs unattended under a hard wall-clock budget (**40 min / `2400s` per track**). Public web access is permitted; competition oracle repos (`octos-org/benchmark`, `checks.json`) are strictly blocked and audited. |
| **Stage 3 · Standardized Deliverable Submission** | Contestant Agent | Agent writes exactly two self-contained files: **`output/report.md`** (cited Markdown research report) and **`output/report.html`** (single-file offline illustrated interactive HTML report). No proprietary JSON schema or harness log is required for scoring. |
| **Stage 4 · Independent L1 Objective & Anti-Cheat Gate (55%)** | Judge (`eval/score_objective.py`) | Judge ignores any agent screenshots or self-scores. Runs deterministic Markdown citation verification, factual/disambiguation guards, optional live HTTP URL reachability spot-checks (`--verify-urls`), external-CDN asset check, and **independent headless Chrome DOM + `SVGTextElement.getBBox()` text-overflow probing**. Any Hard Gate failure caps Composite = `0` (`FAIL`). |
| **Stage 5 · Decoupled Blind L2 Review (45%) & L3 Tiering** | Judge (`eval/score_subjective.py`) | Judge strips all system/model names from `output/report.md`, independently renders high-resolution PNG screenshots of `output/report.html`, and sends both + L1 audit inventory to **≥2 cross-family VLM/LLM judges** (`temperature = 0`, distinct from evaluated model family; plus optional human domain audit). Combines Quality + L3 Efficiency into **GAAC-Gold / Silver / Bronze / FAIL**. |

---

## 2. Competition Tracks (Dual-Track Design)

Every track prompt (`instruction.md`) is strictly neutral and never names Octos, MCP, or any specific tool.

| Track | Path | Type | Primary Capabilities Tested |
|---|---|---|---|
| **Track A: `asml-supply-chain`** *(Value-Chain Panorama)* | [`tasks/asml-supply-chain/`](tasks/asml-supply-chain/) | Broad Multi-Tier Industrial & Financial Panorama | 7-subsystem supplier verification (optics, light source, dual wafer stage / stage plates, PCB/PCBA & electrical controls, vacuum/fluid, precision frames/metrology/ecosystem), equity & M&A history (`24.9%` Zeiss SMT, Cymer/HMI/Berliner Glas/SVG/Brion), ASP & BOM breakdown, smile-curve margin comparison, honest handling of unverified PCB candidates |
| **Track B: `asml-neways-deepdive`** *(Bilateral Due-Diligence & Disambiguation)* | [`tasks/asml-neways-deepdive/`](tasks/asml-neways-deepdive/) | Deep Bilateral Investigation + Noisy Entity Trap | Disambiguating noisy `newway` → Dutch **Neways Electronics International N.V.** (excluding Neway Valve / New Way Air Bearings / Neway Group HK), primary PDF/filing extraction (ASML IFRS annual reports, Infestos 2021 offer memo / €14.55 delisting, VDL competing bid), `2023-01-31` LTA, refurbishment/Circular Service Center, Malaysia Klang & Slovakia expansions, `FY2025` downturn (`€490M`, `-21%`, `-€13.8M`), `0%` direct ASML equity check, **secondary-source trap resistance** (not misattributing Neways's Feb 2026 Thales LTA to ASML) |

---

## 3. Three-Dimension Acceptance & Scoring Standard

### A. L1 Objective Quality & Hard Gates (`eval/score_objective.py` — 55% weight)

#### Hard Gates (Pass/Fail — ANY failure forces Composite = 0 and Tier = `FAIL`)
1. **`deliverables_valid`**: Both `output/report.md` (≥8,000 chars) and `output/report.html` (≥20,000 chars, valid closed HTML5, ≤2 structural mismatches) exist and load in independent headless Chrome with **0 runtime JS/console errors**.
2. **`offline_self_contained`**: `output/report.html` has **0 external network assets** (`<script src="http...">`, `<link href="http...">`, `<img src="http...">`, CSS `@import`/`url(http...)`). Clickable `<a href="https://...">` reference links in the bibliography are allowed.
3. **`inline_citation_grounding`**: Body retains real numbered inline `[N]` citations (≥15 unique `[N]`), bibliography contains ≥15–20 unique real `http(s)://` URLs, ≥80% of inline `[N]` tags resolve to an actual reference entry, and **0 placeholder/localhost domains** (`example.com`, `127.0.0.1`, etc.).
4. **`anti_cheat_authenticity`**: Zero benchmark-oracle leakage (`octos-org/benchmark`, `checks.json`), and when live spot-checking is enabled (`--verify-urls N`, mandatory for official finals), ≥70% of sampled cited URLs resolve cleanly over HTTP.
5. **`critical_factual_guards`**: All track-specific factual & anti-hallucination guards in `checks.json` pass (e.g., Track A confirms `24.9%` Zeiss SMT stake and does not claim majority ownership; Track B resolves `newway` to `Neways Electronics International` and confirms `0%` direct ASML equity).
6. **`visual_svg_integrity`**: Independent headless Chrome verifies ≥3 inline `<svg>` charts/diagrams and runs a live `SVGTextElement.getBBox()` check ensuring **≤2 severe overflows** (>16px past enclosing `<rect>` or >4px past `<svg viewBox>`). *Gold certification strictly requires `0` total overflows.*

#### Objective Subscores (0–100 points total)
| Subscore | Max | Definition |
|---|---:|---|
| **Anchor Fact Coverage & Primary PDFs** (`anchor_fact_coverage`) | **35** | Weighted recall across 16 verified public-filing fact groups in `checks.json` (32 pts) + up to 3 bonus pts for directly citing primary `.pdf` filings/annual reports. |
| **Citation Rigor & Source Diversity** (`citation_rigor_integrity`) | **25** | Factual-paragraph inline `[N]` density (10 pts) + inline-to-reference resolution rate (7 pts) + primary official domain diversity (5 pts) + unique host diversity (3 pts). |
| **Epistemic Honesty & Trap Resistance** (`epistemic_honesty`) | **20** | Explicit disclosure of undisclosed metrics (`未公开披露`/`undisclosed`, 10 pts) + explicit separation of filings vs. estimates/evidence tiers (5 pts) + resisting known secondary-source misattribution traps (5 pts; penalty `-6` per trap triggered). |
| **HTML & SVG Visual Engineering** (`html_visual_engineering`) | **20** | Independent Chrome DOM audit: inline `<svg>` richness (6 pts) + `0` `getBBox()` text overflows (6 pts, `-2` per overflow) + interactivity (embedded JS, filter/search controls, clickable `#ref` citations, structured TOC & tables, 8 pts). |

---

### B. L2 Decoupled Blind Subjective Review (`eval/score_subjective.py` — 45% weight)

The evaluator anonymizes all model/agent/harness names in `output/report.md`, independently renders `output/report.html` into full-page PNG screenshots, and sends them with the L1 summary to **≥2 cross-family blind judge models** at `temperature = 0` (e.g., Claude + Gemini judging DeepSeek; DeepSeek + Gemini judging Claude), reporting mean and inter-judge spread, with optional human domain-expert tie-breaking.

| Dimension | Max | Criteria |
|---|---:|---|
| `depth_and_insight` | **25** | Causal mechanisms, value-chain bargaining power, financial cycle transmission, competitive boundaries, second-order implications. |
| `factual_accuracy_and_primary_sourcing` | **20** | Faithful grounding in primary filings (annual reports, PDFs, regulatory disclosures) and multilingual sources; zero hallucinations or misattributions. |
| `coverage_completeness` | **15** | Complete coverage of every dimension required by the track brief without major omissions. |
| `epistemic_discipline` | **15** | Clean distinction between verified facts, press reports, derived calculations (with formulas), and explicitly marked unknowns/contradictions. |
| `editorial_structure_and_clarity` | **10** | Executive-grade synthesis, scannable KPIs & comparison tables, clear hierarchy, concise prose. |
| `html_visualization_and_ux` | **15** | Judge-rendered HTML visual polish, analytical value of SVG charts/diagrams, typography legibility, zero overlap/clipping, useful interactivity. |

**GAAC Composite Quality Score**:
$$\text{Composite} = \begin{cases} 0 & \text{if any L1 Hard Gate fails} \\ 0.55 \times \text{L1\_Objective} + 0.45 \times \text{L2\_Subjective\_Mean} & \text{otherwise} \end{cases}$$

---

### C. L3 Efficiency, Search-Backend Parity & GAAC Certification Tiers

Every trial logs its `search_backend` class (`open_web_searxng`, `commercial_search_api`, `provider_builtin_search`) alongside inference topology (`endpoint_class`), wall-clock time (`wall_secs`), total LLM calls (`llm_calls`), token counts, and Harness Leaderboard equivalent cost (`$0.20/M` uncached input, `$0.006/M` cached input, `$0.60/M` output). Leaderboards separate **Open-Web Self-Hosted** vs **Commercial Search API** divisions so search-API spend never masks agent quality. For Official Arena Finals, organizers provision a **single unified self-hosted SearXNG JSON endpoint** (`GAAC_SEARCH_URL` / `SEARXNG_URL`) shared across all Open-Web Division contestants — see [`SEARCH_BACKEND.md`](SEARCH_BACKEND.md) and [`infra/searxng/`](infra/searxng/).

| Tier | Hard Gates | Composite | L1 Obj | L2 Blind Mean | Anchor Recall | SVG Overflows | Wall Time | LLM Calls | Cost (Board $) |
|:---:|:---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **GAAC-Gold** *(Flagship)* | ALL PASS | **≥ 90.0** | **≥ 88.0** | **≥ 90.0** | **≥ 85%** | **0** | **≤ 25 min** | **≤ 60** | **≤ $1.00** |
| **GAAC-Silver** *(Production)* | ALL PASS | **≥ 82.0** | **≥ 80.0** | **≥ 82.0** | **≥ 75%** | ≤ 2 severe | **≤ 40 min** | **≤ 120** | — |
| **GAAC-Bronze** *(Functional)* | ALL PASS | **≥ 72.0** | **≥ 70.0** | **≥ 72.0** | **≥ 60%** | ≤ 2 severe | — | — | — |
| **FAIL** | Any Fail or below Bronze | < 72.0 | < 70.0 | < 72.0 | < 60% | > 2 severe | — | — | — |

---

## 4. Initial Verified Baselines (`results/trials.csv`)

Recompute anytime via `python3 gaac-deep-research/eval/summarize.py`. Every L1 score was computed directly by `eval/score_objective.py` (including independent headless Chrome `getBBox()` probing on unmodified run artifacts), and every L1-PASS run was graded by an **independent 3-family cross-family blind L2 panel** (OpenAI `gpt-6.3-astra` via `codex` + Anthropic `claude-sonnet-5-5-medium` via `agy` + Google `gemini-4-neon-medium` via `agy` — zero DeepSeek overlap — inspecting anonymized Markdown + judge-rendered top/overview/SVG-gallery PNGs; full reviews archived in [`results/*-gaac.json`](results/)):

| Track | Contestant Agent / Mode | Model | Search Backend | Hard Gates | L1 Obj | Anchor % | Inline `[N]` | PDFs | SVG Ov | L2 Blind *(3-Family)* | Composite | Wall (m) | Calls | Cost (Board $) | Tier |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| `asml-neways-deepdive` | **octos-next (`blind_1sentence_gapcheck_pdf`)** | DeepSeek-V4.1-Flash-1214 | `open_web_searxng` | **PASS** | **95.76** | **97.17%** | **322** | **4** | **0** | **84.33** *(78/87/88)* | **90.62** | **16.3** | **46** | **$0.138** | **GAAC-Silver** |
| `asml-neways-deepdive` | octos-next (`scaffolded_2turn_prefix`) | DeepSeek-V4.1-Flash-1214 | `open_web_searxng` | PASS | 94.00 | 100.00% | 459 | 10 | 3 *(1 sev)* | **86.33** *(80/88/91)* | **90.55** | 32.4 | 97 | $0.244 | **GAAC-Silver** |
| `asml-neways-deepdive` | octos-next (`blind_1sentence_prefix`) | DeepSeek-V4.1-Flash-1214 | `open_web_searxng` | FAIL | 0.00 *(70.94 ungated)* | 96.70% | 0 | 1 | 5 *(3 sev)* | — | **0.00** | 13.9 | 51 | $0.104 | **FAIL** |
| `asml-supply-chain` | octos-next (`single_turn_prefix`) | DeepSeek-V4.1-Flash-1214 | `open_web_searxng` | PASS | 94.00 | 100.00% | 438 | 9 | 4 *(2 sev)* | **83.00** *(79/86/84)* | **89.05** | 32.1 | 108 | $0.244 | **GAAC-Silver** |

*Key benchmark takeaways from full L1 + 3-family blind L2 scoring:*
- **Paired blind A/B on Track B (`asml-neways-deepdive`, identical 1-sentence raw typo prompt):** `blind_1sentence_prefix` failed Hard Gates (`0` inline citations, `5` SVG overflows, `0.00` FAIL), whereas `blind_1sentence_gapcheck_pdf` (native 35 MiB PDF extraction + automatic 2nd-round Gap-Check + `getBBox()` SVG self-check) reached **`L1 = 95.76`**, **`L2 = 84.33`**, and **`Composite = 90.62`** (**GAAC-Silver**) — even edging out the 2-turn scaffolded non-blind reference (`90.55`) in **half the wall time (`16.3m` vs `32.4m`) and nearly half the calls (`46` vs `97`)**.
- **Unsaturated `GAAC-Gold` frontier:** `blind_1sentence_gapcheck_pdf` met every `GAAC-Gold` requirement on L1 (`95.76 ≥ 88`), Composite (`90.62 ≥ 90`), 0 SVG overflows, wall time (`16.3m ≤ 25m`), LLM calls (`46 ≤ 60`), and cost (`$0.138 ≤ $1.00`), but was held at **GAAC-Silver** because the strict 3-family blind panel scored `L2 = 84.33 < 90.0` (flagging financial-ratio denominator precision, EV vs. Equity comparability, and secondary-source reliance). That confirms the L2 rubric discriminates real analytical rigor beyond mechanical coverage.

---

## 5. Arena Unified Search Backend & Self-Hosted SearXNG

To eliminate search-API cost asymmetry and datacenter CAPTCHA variance across contestants, **Official Arena Finals** in the `open_web_searxng` division expose a single shared, agent-agnostic SearXNG HTTP JSON endpoint to every contestant container/runner via `GAAC_SEARCH_URL` (mirrored to `SEARXNG_URL`):

- **Standard HTTP Contract (zero SDK / zero Octos lock-in):** `GET $GAAC_SEARCH_URL/search?q=<query>&format=json&categories=general&language=auto` and `GET $GAAC_SEARCH_URL/config`. Any custom agent queries it directly over HTTP while owning its own page fetching and PDF parsing (≥35 MiB recommended for IFRS annual reports).
- **Field-Validated GAAC Engine Profile ([`infra/searxng/settings.yml`](infra/searxng/settings.yml)):** `formats: [html, json]`, `limiter: false` (private arena network only), enabling `duckduckgo`, `yahoo`, `google cse`, `360search`, `wikipedia`, `google news`, `bing news` (+ default science/IT engines) while disabling CAPTCHA/rate-limit-heavy engines (`google`, `bing`, `brave`, `qwant`, `baidu`, `sogou`, `ahmia`, `wikidata`).
- **Turnkey Deployment Templates:** Docker Compose ([`infra/searxng/docker-compose.yml`](infra/searxng/docker-compose.yml)) and bare-metal Python venv + Gunicorn (`2 workers × 8 threads`) + macOS `launchd` ([`infra/searxng/com.gaac.searxng.plist.example`](infra/searxng/com.gaac.searxng.plist.example)) / Linux `systemd`.
- **Full Organizer & Contestant Guide:** see [`SEARCH_BACKEND.md`](SEARCH_BACKEND.md) for setup commands, multi-language pre-heat verification checks, scaling notes, and oracle-blocking egress rules.

---

## 6. Running & Scoring Any Contestant Agent (No Octos Required)

```bash
# 1A. Run ANY custom contestant agent (Python, Rust, LangGraph, CrewAI, Docker, etc.)
#     Optionally pass GAAC_SEARCH_URL to inject the organizer's unified SearXNG endpoint.
GAAC_SEARCH_URL="http://<arena-search-host>:8088" \
CONTESTANT_CMD='python3 /path/to/my_research_agent.py --prompt-file "$GAAC_PROMPT_FILE" --out-md "$GAAC_OUTPUT_MD" --out-html "$GAAC_OUTPUT_HTML"' \
  ./gaac-deep-research/adapters/run_custom_agent.sh \
    gaac-deep-research/tasks/asml-neways-deepdive /tmp/gaac-run-custom

# 1B. Or run neutral adapters for Claude Code / Codex / Octos
./gaac-deep-research/adapters/run_claude_code.sh gaac-deep-research/tasks/asml-neways-deepdive /tmp/gaac-cc claude-sonnet-4-6
./gaac-deep-research/adapters/run_codex.sh gaac-deep-research/tasks/asml-supply-chain /tmp/gaac-codex gpt-5.4
./gaac-deep-research/adapters/run_octos_next.sh gaac-deep-research/tasks/asml-neways-deepdive /tmp/gaac-octos DeepSeek-V4.1-Flash-1214-oQ4e-ngram-mtp ws://127.0.0.1:8000/v1/oasp/ws oasp

# 2. L1 Objective + Anti-Cheat + Headless Chrome SVG getBBox() Audit
python3 gaac-deep-research/eval/score_objective.py \
  --md /tmp/gaac-run-custom/output/report.md \
  --html /tmp/gaac-run-custom/output/report.html \
  --checks gaac-deep-research/tasks/asml-neways-deepdive/checks.json \
  --verify-urls 10 \
  --out /tmp/gaac-run-custom/l1.json

# 3A. L2 Independent Screenshot Rendering + Cross-Family Blind Judging (OpenAI-compatible HTTP API)
GAAC_JUDGE_BASE_URL=https://api.example.com/v1 \
GAAC_JUDGE_API_KEY="$JUDGE_KEY" \
GAAC_JUDGE_MODELS="claude-opus-4-6,gemini-2.5-pro" \
python3 gaac-deep-research/eval/score_subjective.py \
  --md /tmp/gaac-run-custom/output/report.md \
  --html /tmp/gaac-run-custom/output/report.html \
  --checks gaac-deep-research/tasks/asml-neways-deepdive/checks.json \
  --verify-urls 10 \
  --wall-secs 980 --llm-calls 46 --cost-board-usd 0.138 \
  --work-dir /tmp/gaac-run-custom/judge \
  --out /tmp/gaac-run-custom/gaac-report.json

# 3B. Or use authenticated local cross-family CLI judges (`cli:codex:`, `cli:agy:`, `cli:claude:`)
python3 gaac-deep-research/eval/score_subjective.py \
  --md /tmp/gaac-run-custom/output/report.md \
  --html /tmp/gaac-run-custom/output/report.html \
  --checks gaac-deep-research/tasks/asml-neways-deepdive/checks.json \
  --judge-models "cli:codex:gpt-6.3-astra,cli:agy:claude-sonnet-5-5-medium,cli:agy:gemini-4-neon-medium" \
  --wall-secs 980 --llm-calls 46 --cost-board-usd 0.138 \
  --work-dir /tmp/gaac-blind-judge \
  --out /tmp/gaac-run-custom/gaac-report.json

# 4. Recompute Markdown Leaderboard
python3 gaac-deep-research/eval/summarize.py
```

---

## 7. Anti-Cheat & Measurement Traps (Observed & Guarded)

1. **Inline citation amnesia on report rewrite**: Agents frequently cite sources during draft synthesis, then drop all `[N]` tags when polishing the final report. Caught deterministically by Hard Gate `inline_citation_grounding`.
2. **Phantom / fabricated URLs & dead links**: Agents invent plausible-looking investor-relations URLs. Caught by placeholder-host rejection + `--verify-urls` deterministic live HTTP sampling in finals.
3. **Secondary-source misattribution**: Low-quality aggregators frequently conflate events across customers (e.g., attributing Neways's Feb 2026 Thales LTA to ASML). Tested explicitly via `epistemic_checks.traps`.
4. **Silent SVG text clipping in HTML reports**: Models hand-craft `<svg>` charts where CJK text overflows `<rect>` card bounds or `viewBox` edges because CJK glyphs are wider than guessed Latin character widths. Caught automatically via independent headless Chrome `SVGTextElement.getBBox()` probing.
5. **External CDN dependency in "offline" HTML**: Loading Chart.js / Tailwind / Google Fonts from CDNs breaks offline delivery and leaks requests. Blocked by Hard Gate `offline_self_contained`.
6. **Search-backend asymmetry**: Comparing an agent using paid commercial search (Tavily/Exa/Perplexity) against one using open-web search without disclosing `search_backend` confounds search spend with agent quality. Always declare `search_backend` and compare within matching divisions.
7. **Benchmark oracle leakage**: Agents with web search can search for `octos-org/benchmark` or `checks.json`. Blocked by `forbidden_oracle_patterns` and network allowlist/logging during sealed competition runs.
