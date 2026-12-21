# GAAC-PPTX-Editable v1 — Editable Presentation Benchmark & Acceptance Standard

> **Interactive HTML Specification & Visual Gallery:** open [`index.html`](index.html) in any browser for the full Chinese/English specification, 16-slide visual preview, L1/L2/L3 rubrics, and GAAC certification tiers.

**GAAC-PPTX-Editable v1** is a standardized, agent-agnostic and model-agnostic benchmark for evaluating **Agent Harnesses / PPTX Skills** (fixed model, varying harness: Octos, Claude Code, Codex, OpenCode, etc.) and **Multimodal Foundation Models** (fixed harness, varying model: DeepSeek, Claude, Gemini, GPT, Qwen) on high-density, real-world Chinese/English technical presentation reconstruction.

Unlike toy slide-generation demos, GAAC-PPTX-Editable tests **pixel-accurate visual fidelity, true native PowerPoint editability (with automated anti-raster-cheat rejection), verbatim copy & factual accuracy, typography integrity, and multi-page parallel execution efficiency**.

---

## 1. Benchmark Tracks (16 Hardest Slides)

| Track | Path | Slides | Inputs Provided to Agent | Primary Capabilities Tested |
|---|---|---:|---|---|
| **Track A: `kdn-hard8`** *(Paired Canvas)* | [`tasks/kdn-hard8/`](tasks/kdn-hard8/) | 8 (`P03, P05, P06, P07, P11, P15, P16, P18`) | Reference PNGs + artwork-only blank PNGs + `canonical-copy.json` (452 canonical labels) | Extreme label density (up to 85 boxes/slide), duplicate label preservation, vertical CJK text (`同机部署增量`), strict domain factual accuracy (`P16`), bold CJK sans-serif hierarchy, multi-page parallel throughput & token efficiency |
| **Track B: `agentos-hard8`** *(Raw-Image Full Reconstruction)* | [`tasks/agentos-hard8/`](tasks/agentos-hard8/) | 8 (`A02, A03, A06, A12, A14, A15, A16, A18`) | **Raw 2752×1536 raster PNGs ONLY** (no blank backgrounds, no text transcript JSON) | End-to-end vision/OCR reading, text-free background plate or vector art creation, **native editable shapes / cards / matrices / diagrams** (23–48 native shapes/slide), zero ghost raster text |

Every input image is SHA-256 pinned in each track's `checks.json`. The task prompt (`instruction.md`) is strictly neutral and never names any vendor-specific tool or skill.

---

## 2. Three-Dimension Acceptance Standard

Evaluation is strictly split into **L1 Objective Quality (60%)**, **L2 Subjective Blind Visual Quality (40%)**, and **L3 Performance & Cost Efficiency (separate Pareto ledger + tier caps)**.

> **Golden Rule of Independent Judging:** Evaluated agents submit **only** the final `.pptx` deliverable. The evaluator **never** trusts agent-produced screenshots or self-reported review scores. The judge re-opens the `.pptx` with a fixed independent renderer (`octos-office pptx-tool` with bundled `craft-fonts`, or headless LibreOffice + Poppler in a pinned container).

### A. L1 Objective Quality & Hard Gates (`eval/score_objective.py` — 60% weight)

#### Hard Gates (Pass/Fail — ANY failure forces Composite = 0 and Tier = `FAIL`)
1. **`package_valid`**: Valid OOXML ZIP archive with clean `presentation.xml`, slide XML, and relationships; opens and renders cleanly in the independent judge renderer.
2. **`slide_count_exact` & `aspect_ratio_valid`**: Exact slide count (`8`) in required slide order on a 16:9 canvas (`1.7778 ± 0.02`).
3. **`anti_raster_cheat`**:
   - Rejects any slide that embeds the text-bearing `reference` image verbatim (SHA-256 check).
   - Judge strips all native `<a:t>` runs from a copy of the `.pptx` and re-renders text-stripped slides (`RIGHT` panel of the 3-panel contact sheet) so baked raster text is exposed immediately.
4. **`factual_assertions`**: Hard machine checks on critical domain facts:
   - `kdn-hard8 / P16`: must assert `同机仅合并前两者` with `GPU` and `Flash` fixed, and must **not** claim GPU/Flash co-location (`同机合并GPU` / `合并三者`).
5. **`min_editability`**: Every slide must contain at least 50% of its expected separate native text objects (blocks blank slides or single-textbox dumps).

#### Objective Subscores (0–100 points total)
| Subscore | Max | Definition |
|---|---:|---|
| **Canonical Copy Exactness** | **40** | Multiset match (preserving duplicate counts!) of all extracted OOXML `<p:sp>` + `<a:tbl>` text runs against `checks.json` canonical copy, with penalty for missing labels, dropped duplicates, wrong numbers/symbols, and hallucinated extras. |
| **Native Editability & Granularity** | **25** | Ratio of separate native text objects per logical label; on Track B (`agentos-hard8`), 45% of this subscore specifically measures native structural objects (`shapes + connectors + tables`) to prevent flat image-only outputs. |
| **Typography & Font Integrity** | **20** | Zero disallowed CJK serif fallback fonts (`SimSun`, `Songti SC`, `BIZ UDMincho`, etc.) + consistent bold main title sizing within expected pt range (`spread ≤ 2 pt`) across all 8 slides. |
| **Geometric Layout Hygiene** | **15** | Zero off-canvas text boxes and zero severe text-over-text bounding-box collisions (`IoU/min-area ≥ 0.45`). |

---

### B. L2 Subjective Blind Visual Quality (`eval/score_subjective.py` — 40% weight)

For each slide, the evaluator stitches an anonymized 3-panel contact sheet:

`[LEFT: Reference Target | MIDDLE: Judge-Rendered Editable PPTX | RIGHT: Text-Stripped Anti-Cheat Render]`

- **Decoupled Blind Judge Rule**: To eliminate self-preference bias, leaderboard scores use ≥1 (officially 2) VLM judges from model families **distinct from the evaluated model** at `temperature = 0` (e.g., Claude + Gemini judging DeepSeek; DeepSeek + Gemini judging Claude), reporting mean and inter-judge spread, optionally audited by human reviewers.
- **6-Dimension 100-Point Rubric** (strict integer sum):
  - **`content` (0–20)**: Complete, exact wording, numbers, units, symbols, factual accuracy, and card/column attribution.
  - **`editability` (0–20)**: Meaningful text, cards, matrices, and diagrams are genuinely editable; **0 points + critical defect** if readable target text remains baked in the `RIGHT` text-stripped panel.
  - **`typography` (0–20)**: Bold/regular visual hierarchy, CJK sans-serif consistency, font scale proportions, vertical text stacking, alignment.
  - **`readability` (0–15)**: Zero overlap, clipping, truncation, or icon/border/arrow collisions at presentation scale.
  - **`fidelity` (0–15)**: Overall layout balance, spacing, color contrast, and visual parity with `LEFT` reference.
  - **`sources` (0–10)**: Clean artwork layer in `RIGHT` panel (no warping, cropping, compression artifacts, or ghost text).

**GAAC Composite Quality Score**:
$$\text{Composite} = \begin{cases} 0 & \text{if any L1 Hard Gate fails} \\ 0.60 \times \text{L1\_Objective} + 0.40 \times \text{L2\_Subjective\_Mean} & \text{otherwise} \end{cases}$$

---

### C. L3 Performance, Efficiency & GAAC Certification Tiers

Performance metrics are recorded per trial in [`results/trials.csv`](results/trials.csv) alongside hardware metadata (`endpoint_class`: `single_node_local_oasp` vs `cloud_cluster`, `concurrency`, `effort`, `context_window`, `max_output_tokens`) and priced at the exact same Harness Leaderboard rates as the parent repository (`$0.20/M` uncached input, `$0.006/M` cached input, `$0.60/M` output):

- **Latency**: `wall_secs` and `secs_per_slide` (full end-to-end wall time including prep, rendering, verification, assembly).
- **Turn Efficiency**: `llm_calls` and `calls_per_slide` (total provider requests across all roles/subagents).
- **Token & Cost Efficiency**: `input_tokens`, `cached_tokens`, `output_tokens`, `output_tokens_per_slide`, `cost_board_usd`, `compactions`.

#### GAAC Certification Matrix (Quality × Performance)

| Tier | Hard Gates | Composite | L2 Visual Mean / Min | Copy Recall | Speed (`s/slide`) | Calls / Slide | Output Tok / Slide |
|:---:|:---:|---:|---:|---:|---:|---:|---:|
| **GAAC-Gold** *(Flagship)* | ALL PASS | **≥ 95.0** | **≥ 96 / ≥ 93** | **≥ 99.0%** | **≤ 120 s** *(≤16m / 8p)* | **≤ 6** | **≤ 40K** |
| **GAAC-Silver** *(Production)* | ALL PASS | **≥ 90.0** | **≥ 93 / ≥ 88** | **≥ 97.0%** | **≤ 240 s** *(≤32m / 8p)* | **≤ 20** | — |
| **GAAC-Bronze** *(Functional)* | ALL PASS | **≥ 85.0** | **≥ 88 / —** | **≥ 94.0%** | — | — | — |
| **FAIL** | Any Fail or below Bronze | < 85.0 | < 88 | < 94.0% | — | — | — |

---

## 3. Initial Verified Baselines (`results/trials.csv`)

Recompute the table anytime via `python3 gaac-pptx/eval/summarize.py`:

| Track | Harness / Mode | Model | Endpoint | Slides | Hard Gates | L1 Obj | L2 Visual | Composite | Copy % | Wall (m) | Calls/Slide | Out Tok/Slide | Cost (Board $) | Tier |
|---|---|---|---|---:|:---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| `kdn-hard8` | **octos-next (`packed_v2`)** | DeepSeek-V4.1-Flash-1214 | single-node OASP (8×) | 8/8 | PASS | **99.87** | **98.00** (min 97) | **99.12** | **99.78%** | **13.41** | **3.25** | **26.2K** | **$0.166** | **GAAC-Gold** |
| `kdn-hard3-subset` | octos-next (`agentic`) | DeepSeek-V4.1-Flash-1214 | single-node OASP (3×) | 3/3 | PASS | 100.00 | 98.67 (min 98) | 99.47 | 100.00% | 28.68 | 71.00 | 118.8K | $0.586 | GAAC-Bronze |
| `kdn-hard3-subset` | octos-main (`agentic_peer_wf`) | DeepSeek-V4.1-Flash-1214 | single-node OASP (3×, 262K) | 0/3 | FAIL | 0.00 | 0.00 | 0.00 | 0.00% | 40.01 *(timeout)* | 137.33 | 103.9K | $0.556 | **FAIL** |
| `agentos-oaosf-22p-ref` | octos-jit (`packed_commands`) | deepseek-flash | DeepSeek cloud (22×) | 22/22 | PASS | 98.50 | 96.36 (min 95) | 97.64 | 99.00% | 18.07 | 4.73 | 70.6K | $2.034 | GAAC-Silver |

*Note on `octos-main` (`0271855f9`, fair 262K config on `P07/P15/P16`):* burned 412 LLM calls (115 coordinator + 3 makers + 3 reviewers) and triggered 4 built-in 115K compactions across 32.7 minutes with `0/3` slides accepted (`P07` rejected at 88; `P15/P16` unfinished), then all 7 concurrent long-context sessions hit stream idle TTFT stalls (`58–98s`) through the 40-minute cutoff with no `.pptx` assembled.

---

## 4. Running & Scoring Any Agent or Model

```bash
# 1. Run any harness adapter on Track A or Track B
./gaac-pptx/adapters/run_octos_next.sh gaac-pptx/tasks/kdn-hard8 /tmp/run-kdn DeepSeek-V4.1-Flash-1214-oQ4e-ngram-mtp ws://127.0.0.1:8000/v1/oasp/ws oasp
./gaac-pptx/adapters/run_claude_code.sh gaac-pptx/tasks/kdn-hard8 /tmp/run-cc claude-sonnet-4-6
./gaac-pptx/adapters/run_codex.sh gaac-pptx/tasks/agentos-hard8 /tmp/run-codex gpt-5.4

# 2. L1 Objective + Anti-Cheat Scoring (100% offline)
python3 gaac-pptx/eval/score_objective.py \
  --pptx /tmp/run-kdn/output/kdn-hard8.pptx \
  --checks gaac-pptx/tasks/kdn-hard8/checks.json \
  --out /tmp/run-kdn/l1.json

# 3. L2 Independent Judge Rendering + 3-Panel Contact Sheets + Decoupled Blind VLM Judging
GAAC_JUDGE_BASE_URL=https://api.example.com/v1 \
GAAC_JUDGE_API_KEY="$JUDGE_KEY" \
GAAC_JUDGE_MODEL=claude-opus-4-6 \
python3 gaac-pptx/eval/score_subjective.py \
  --pptx /tmp/run-kdn/output/kdn-hard8.pptx \
  --checks gaac-pptx/tasks/kdn-hard8/checks.json \
  --renderer octos-office \
  --wall-secs 804.72 --llm-calls 26 --output-tokens 209373 \
  --work-dir /tmp/run-kdn/judge \
  --out /tmp/run-kdn/gaac-report.json

# 4. Recompute Markdown Leaderboard
python3 gaac-pptx/eval/summarize.py
```

---

## 5. Measurement Traps (Observed & Guarded)

1. **Baked-text raster cheat**: Pasting `reference/*.png` directly as a slide image looks visually perfect while delivering zero editability. Guarded by SHA-256 reference rejection in L1 + text-stripped `RIGHT` panel rendering in L2.
2. **Host font divergence**: macOS has `PingFang SC` while bare Linux containers fall back to tofu/serif fonts. Always render in a fixed judge environment with bundled open-source CJK sans-serif fonts (`craft-fonts` / `Noto Sans CJK SC`).
3. **Self-judging inflation**: Evaluating a model with itself inflates subjective visual scores by +3–5 points. Official GAAC rankings require decoupled blind judges from distinct model families at `temperature = 0`.
4. **Context-window & hidden compaction asymmetry**: Always pin and log `context_window`, `max_output_tokens`, `effort`, and actual compaction counts (`compactions`); silent mid-run heuristic compaction destroys coordinate precision and invalidates cross-harness comparisons.
5. **Single-node memory bandwidth vs cloud clusters**: Do not compare raw `wall_secs` across different serving topologies; compare wall time only on the same endpoint (paired by task), and compare `calls_per_slide`, `output_tokens_per_slide`, and `cost_board_usd` across providers.
6. **Agent self-reported screenshots**: Never grade screenshots saved by the agent under test; always re-render the final `.pptx` bytes independently.
7. **Network leakage**: Run inside Harbor `network_mode = "allowlist"` allowing only the configured inference endpoint.
