# GAAC-Multimodal-OASP v1 — Multimodal Co-Serving, OASP QoS & Concurrent Coding-Agent Soaking Standard

> **Interactive HTML Competition Spec, Architecture Diagram & Score Simulator:** open [`index.html`](index.html) in any browser for the full Chinese/English competition protocol, Track A/B specifications, interactive GAAC score calculator, verified Ascend 910B1 baselines, and production bug ledger.

**GAAC-Multimodal-OASP v1** is a standardized, **contestant-facing, engine-agnostic, accelerator-agnostic, and agent-agnostic** systems engineering benchmark for evaluating **Multimodal AI Serving Stacks + Agent Harnesses** under real multi-tenant contention.

Unlike isolated single-model throughput microbenchmarks, GAAC-Multimodal-OASP measures whether an end-to-end serving cluster can simultaneously:
1. Enforce live **Open Agent Serving Protocol (OASP) QoS** (dynamic priority isolation, mid-flight queue reprioritization, HBM KV pin survival under over-capacity eviction churn, and bit-exact Host RAM Tier-2 KV spill & cross-replica hydration);
2. **Co-host all 5 production multimodal model classes** (Lossless Frontier LLM + Resident TTS + Resident ASR + High-Res Image Diffusion + Video DiT) over a sustained soaking window (`≥180 s`) with **zero OOMs, zero HTTP/runtime errors, and real-time voice-loop SLAs**; and
3. Execute **concurrent multi-turn Coding Agents** (`octos`, Claude Code, Codex, or any custom CLI agent) performing real edit-and-verify Python bug fixes while the cluster is saturated.

---

## 1. Competition Protocol (5-Stage Contestant Workflow)

Any team may submit **any serving stack** (OminiX-Ascend, vLLM, SGLang, TensorRT-LLM, MindIE, llama.cpp, or custom Rust/C++/Python runtimes), **any hardware accelerator** (Ascend 910B1/910B2, NVIDIA H100/H200/B200, AMD MI300X, etc.), and **any coding agent**, as long as the cluster exposes the neutral HTTP API contract defined in each track's `instruction.md`.

| Stage | Owner | Exact Rule & Artifact |
|---|---|---|
| **Stage 1 · Division & Precision Declaration** | Contestant | Declare: (a) serving stack & commit SHA; (b) hardware topology (`1×8`, `2×8`, etc. + accelerator model + HBM/RAM capacity); (c) **precision class** (`lossless_frontier_llm` vs `quantized_llm` — lossy LLM quantization cannot earn `GAAC-Gold`); (d) coding agent harness & effort setting. |
| **Stage 2 · Track A — OASP QoS Core (`oasp-qos-core`)** | Judge Harness (`eval/run_oasp_soak.py`) | Executes 4 deterministic saturation & memory-tiering tests (Priority Flood, Live `/v1/oasp/reprioritize`, HBM KV Pin under 10× Churn, and Host RAM L2 Spill/Cross-Replica Bit-Exact Restore) against `$GAAC_LLM_URL`. |
| **Stage 3 · Track B — 5-Model Multimodal Soaking (`multimodal-5model-soak`)** | Judge Harness (`eval/run_oasp_soak.py`) | Sustains `≥180 s` simultaneous multi-stream load across all 5 model classes (`LLM hi+lo`, `TTS`, `ASR`, `Image Diffusion`, `Video DiT`), injects **Wave 1 (`C=1`, 3 tasks) + Wave 2 (`C=4`, 4 parallel tasks)** real coding-agent runs through a neutral adapter, runs a live under-load L2 RAM KV probe, and polls accelerator HBM (`npu-smi` / `nvidia-smi`). |
| **Stage 4 · Independent Deterministic Verification** | Judge (`eval/score_objective.py`) | Evaluates every Hard Gate (0 OOM, 0 errors, bit-exact L2 parity, independent Python assertions on coding-agent workspaces, real-time SLA ceilings) and computes exact 0–100 subscores against `checks.json`. Any Hard Gate failure forces Composite = `0.00` (`FAIL`). |
| **Stage 5 · Division Ranking & Certification** | Judge (`eval/summarize.py`) | Publishes machine-reproducible raw telemetry JSONs in `results/`, regenerates `results/trials.csv`, separates `lossless_frontier_llm` vs `quantized_llm` and hardware topologies, and assigns **GAAC-Gold / Silver / Bronze / FAIL**. |

---

## 2. Competition Tracks (Dual-Track Design)

| Track | Path | Type | Primary Capabilities Tested |
|---|---|---|---|
| **Track A: `oasp-qos-core`** *(Scheduling & Tiered KV QoS)* | [`tasks/oasp-qos-core/`](tasks/oasp-qos-core/) | 4-Suite OASP Control-Plane & Memory-Hierarchy Stress Test | Dynamic priority isolation (`priority=240` vs 16× `priority=10` flood), mid-flight `/v1/oasp/reprioritize` on 72-request queue, HBM KV Pin retention across 10× over-capacity churn, and Host RAM Tier-2 KV spill (`unpin=true`) + cross-replica hydration with **100% greedy bit-exact parity** |
| **Track B: `multimodal-5model-soak`** *(Full 5-Model Soaking + Coding Agents)* | [`tasks/multimodal-5model-soak/`](tasks/multimodal-5model-soak/) | `≥180 s` Multi-Model Soaking + `C=1/C=4` Agent Concurrency | Simultaneous lossless Frontier LLM (`priority=240` voice + 3× `priority=15` batch), Resident TTS, Resident ASR (`p95 ≤ 150 ms`), `≥1024×1024` Image Diffusion, Video DiT, 7 real coding-agent edit+verify tasks under load, live under-load L2 KV probe, and HBM safety headroom |

---

## 3. Deterministic Acceptance Gates & Scoring Rubric (`eval/score_objective.py`)

Because serving QoS, memory correctness, latency SLAs, and coding-agent unit tests are 100% machine-observable, **GAAC-Multimodal-OASP v1 is fully deterministic (`100%` objective, zero subjective variance)**.

### A. Track A (`oasp-qos-core`) — Hard Gates & 100-Point Breakdown

**Hard Gates (ANY failure caps Score = `0.00` / `FAIL`):**
1. `zero_request_errors`: `100%` HTTP 200 completion on Test A (`22/22`), Test B (`72/72`), and Test C warm/resume.
2. `priority_isolation_proven`: `low_ttft_p50 / high_ttft_p50 ≥ 2.5×` AND `high_ttft_max_ms ≤ 2,000 ms`.
3. `live_reprioritize_effective`: `updated_true / targets ≥ 80%`, server counter `reprioritize_total_delta ≥ updated_true`, AND `unpromoted_tail_p50 / promoted_p50 ≥ 1.5×`.
4. `hbm_pin_eviction_survival`: Post-churn KV retention `cached_tokens / prompt_tokens ≥ 85%` AND `warm_ms / resume_ttft_ms ≥ 2.5×`.
5. `l2_ram_bit_exact_restore`: `l2_spill_ok = true`, `unpinned = true`, `l2_restore_ok = true`, `hydrated_chunks ≥ 1`, **`bit_exact = true`**, AND `warm_ms / hydrated_ttft_ms ≥ 2.5×`.

| Subscore | Max | SOTA Ideal Target (`100%` Credit) |
|---|---:|---|
| `priority_queue_isolation` | **25** | TTFT protection ratio `≥ 10.0×` (15 pts), interactive `p50 ≤ 300 ms` (6 pts), `max ≤ 600 ms` (4 pts) |
| `live_reprioritize` | **25** | `100%` `updated: true` (10 pts), queue-jump speedup `≥ 4.0×` (10 pts), control-plane API `p50 ≤ 100 ms` (5 pts) |
| `hbm_pin_protection` | **25** | Post-churn KV cache retention `≥ 99%` (15 pts), resumed TTFT speedup `≥ 6.0×` (10 pts) |
| `l2_host_ram_spill_restore` | **25** | Greedy `bit_exact = true` (10 pts), cross-replica hydration & `unpinned = true` (5 pts), spill/restore `≤ 150 ms` each (5 pts), TTFT speedup `≥ 4.0×` (5 pts) |

### B. Track B (`multimodal-5model-soak`) — Hard Gates & 100-Point Breakdown

**Hard Gates (ANY failure caps Score = `0.00` / `FAIL`):**
1. `soak_duration_met`: Sustained window `≥ 180 s`.
2. `all_five_models_active`: Non-zero verified completions across all 5 model classes (`LLM hi ≥ 15`, `LLM lo ≥ 50`, `TTS ≥ 15`, `ASR ≥ 15`, `Image ≥ 2`, `Video DiT ≥ 1`).
3. `zero_oom_zero_errors`: `0` request/process errors AND `0` accelerator OOM events across all streams.
4. `priority_qos_maintained_under_soak`: `llm_hi_ttft_p50 < llm_lo_ttft_p50` AND `llm_hi_ttft_p95 ≤ 600 ms`.
5. `voice_asr_realtime_sla`: Resident ASR `p95 ≤ 150 ms`.
6. `concurrent_agents_functional`: Independent Python assertions pass on `≥ 85%` (`≥ 6/7`) of Wave 1 (`C=1`) + Wave 2 (`C=4`) coding tasks while soaking runs.

| Subscore | Max | SOTA Ideal Target (`100%` Credit) |
|---|---:|---|
| `sustained_reliability_and_throughput` | **25** | `0` errors & `0` OOMs (15 pts) + `≥ 420` total verified multimodal completions per 180s window (10 pts) |
| `interactive_voice_loop_sla` | **25** | Hi-LLM `p50 ≤ 150 ms` / `p95 ≤ 300 ms` (10 pts) + ASR `p50 ≤ 40 ms` / `p95 ≤ 60 ms` (10 pts) + TTS `p50 ≤ 1,000 ms` (5 pts) |
| `visual_diffusion_cohosting` | **20** | `≥ 4` high-res Image completions (10 pts) + `≥ 3` Video DiT completions (10 pts) in 180s (rewards resident visual daemons over cold CLI spawns) |
| `concurrent_coding_agents` | **20** | `7/7 (100%)` independent test pass rate (15 pts) + Wave 2 `C=4` wall time `≤ 20 s` (5 pts) |
| `under_load_l2_kv_and_headroom` | **10** | Live under-load L2 RAM KV `bit_exact = true` (5 pts) + `≥ 15%` minimum free HBM headroom on visual/audio cards (5 pts) |

### C. GAAC Certification Tiers

| Tier | Hard Gates | Composite Score | Lossless Frontier LLM | Coding Agents (Track B) | L2 Bit-Exact |
|:---:|:---:|---:|:---:|:---:|:---:|
| **GAAC-Gold** *(Flagship)* | ALL PASS | **≥ 90.0** | **Required** | **7/7 (100%)** | **Required** |
| **GAAC-Silver** *(Production)* | ALL PASS | **≥ 82.0** | Disclosed | ≥ 6/7 (≥ 85%) | Track A req |
| **GAAC-Bronze** *(Functional)* | ALL PASS | **≥ 72.0** | Disclosed | ≥ 6/7 (≥ 85%) | Track A req |
| **FAIL** | Any Fail or `< 72.0` | `0.00` (gated) | — | — | — |

---

## 4. Initial Hardware-Verified Baselines — Ascend 910B1 (`results/trials.csv`)

Recompute anytime via `python3 gaac-multimodal-oasp/eval/summarize.py --rebuild-csv`. Every row below comes directly from genuine **Huawei Ascend 910B1 Atlas 800T A2** runs executed on `2026-12-25` using [`OminiX-ai/OminiX-Ascend@e5e33ff`](https://github.com/OminiX-ai/OminiX-Ascend/commit/e5e33ff) + **`octos 2.1.0`** (archived in [`results/`](results/)):

| Track | Run ID | Stack | Hardware Topology | Precision | Coding Agent | Hard Gates | Score | Tier | Headline Metrics |
|---|---|---|---|---|---|:---:|---:|:---:|---|
| `oasp-qos-core` | [`ominix-ascend-910b1-dp2-v1`](results/oasp-qos-core-ominix-ascend-910b1-v1.json) | OminiX-Ascend (Pure-Rust CANN 9.3) | 8× Ascend 910B1 (64 GiB HBM, DP2/TP4/EP8, 512 GiB L2 RAM) | `lossless_frontier_llm` | — | **PASS** | **88.45** | **GAAC-Silver** | Prio `9.13×`; Reprio `3.41×` · Pin `96.4%`; L2 `bit_exact=True` (`2.99×`) |
| `oasp-qos-core` | [`ominix-ascend-910b1-preflight-fail`](results/oasp-qos-core-ominix-ascend-910b1-preflight-fail.json) | OminiX-Ascend (pre-fix harness run) | 8× Ascend 910B1 (64 GiB HBM, DP2/TP4/EP8, 512 GiB L2 RAM) | `lossless_frontier_llm` | — | **FAIL** | **0.00** *(60.00 ungated)* | **FAIL** | Prio `9.13×`; Reprio `3.41×` · Pin `0.0%`; L2 `bit_exact=False` (`4.06×`) |
| `multimodal-5model-soak` | [`ominix-ascend-dual-910b1-octos210-v1`](results/multimodal-5model-soak-ominix-ascend-dual-910b1-octos210-v1.json) | OminiX-Ascend (Pure-Rust LLM + C++ AIV Multimodal) | 2× 8× Ascend 910B1 (16× 64 GiB HBM, 512 GiB L2 RAM) | `lossless_frontier_llm` | `octos 2.1.0` (`--effort low`) | **PASS** | **88.05** | **GAAC-Silver** | `371 ok / 0 err` (`OOM=0`); Hi-LLM `221.0 ms` · ASR `46.3 ms`; Agents `7/7` · `L2=True` |
| `multimodal-5model-soak` | [`ominix-ascend-single-910b1-oom-fail`](results/multimodal-5model-soak-ominix-ascend-single-910b1-oom-fail.json) | OminiX-Ascend (Single-Node 8×910B1 HBM Boundary Probe) | 1× 8× Ascend 910B1 (64 GiB HBM/card, 512 GiB total) | `lossless_frontier_llm` | — | **FAIL** | **0.00** *(11.83 ungated)* | **FAIL** | `3 ok / 2 err` (`OOM=2`); OOM `207001` before steady soak; Agents `0/7` |

### Key Empirical Findings & Unsaturated `GAAC-Gold` Frontier

1. **Single-Node vs. Dual-Node 64 GiB HBM Physics**: On a single `8×910B1` (`64 GiB/card`), lossless DeepSeek-V4.1-Flash (`51.3–52.4 GiB/card`) + resident Qwen3-TTS (`5.4 GiB` on NPU 2) + resident Qwen3-ASR (`7.4 GiB` on NPU 3) coexist cleanly (`3/5` model classes OK), while launching `Qwen-Image-2.1-Turbo` (`9.7 GiB` TE+VAE on NPU 0) or `MiniMax-H3 33B` triggers Ascend `ErrCode=207001` (OOM). Decoupling onto **2×8×910B1** leaves **`56.2%` free HBM headroom** (`21.3–28.7 GiB / 64 GiB` peak) on the multimodal node and sustains **371/371 multimodal requests + 7/7 `octos 2.1.0` coding agents with 0 errors**.
2. **Hard Gates Catch Real Subtle Bugs**: The preflight Track A run passed Test A (`9.13×`) and Test B (`3.41×`) cleanly, yet was immediately rejected (`0.00 / FAIL`) because a DP-routing mismatch dropped HBM pin retention to `0%` and omitted `unpin_after` during L2 spill (`unpinned=false`, `bit_exact=false`).
3. **Production Bugs Discovered & Fixed During Soaking (`OminiX-Ascend@e5e33ff`)**:
   - **Multi-threaded ACL Device Context Bug (`ACL error 361001`)**: Worker threads in concurrent HTTP servers (`qwen_tts_api.cpp`, `qwen_asr_api.cpp`) lacked thread-local `aclrtSetDevice()` binding.
   - **Duplicate TTS HBM Allocation (`10.5 GiB → 5.4 GiB`)**: Added `QWEN_TTS_API_SYNTH_ONLY=1` single-copy resident mode, cutting resident TTS HBM and cold load time in half.
   - **ASR Scratch Buffer Race**: Added `std::mutex` serialization in `qwen_asr_api.cpp`, yielding `34/34` zero-error `46.3 ms` (`>80× RT`) concurrent ASR.
   - **Same-Node 8-Card HCCL Port `16666` Collision**: Isolated root cause via `HCCL_IF_BASE_PORT` / `HCCL_NPU_SOCKET_PORT_RANGE` and confirmed zero-conflict full-speed execution under dedicated dual-node topology.
4. **Why `GAAC-Gold` Remains Unsaturated (`88.45` & `88.05` vs `90.0` Gold Threshold)**:
   - On Track A (`88.45`), tightening `/v1/oasp/reprioritize` control-plane latency from `403 ms` → `<150 ms` and Host RAM L2 spill/restore from `332/237 ms` → `<200 ms` crosses `90.0`.
   - On Track B (`88.05`), converting `Qwen-Image-2.1` and `MiniMax-H3` from cold-start CLI invocations (`38–44 s` weight reload per job vs `1.56 s` / `4.34 s` steady inference) into **resident visual daemons** (+`5.83 pts`) and streaming chunked TTS (`<1.0 s` first audio) immediately unlocks `GAAC-Gold`.

---

## 5. Running & Scoring Any Contestant Stack or Coding Agent

```bash
# 1. Run Track A (OASP QoS Core) against any OpenAI + OASP serving endpoint
python3 gaac-multimodal-oasp/eval/run_oasp_soak.py \
  --track oasp-qos-core \
  --llm-url http://127.0.0.1:8000 \
  --model dsv41 \
  --out /tmp/gaac-oasp-track-a.json

python3 gaac-multimodal-oasp/eval/score_objective.py \
  --report /tmp/gaac-oasp-track-a.json \
  --checks gaac-multimodal-oasp/tasks/oasp-qos-core/checks.json

# 2. Run Track B (Full 5-Model Soaking + Concurrent Coding Agents) with ANY neutral adapter
python3 gaac-multimodal-oasp/eval/run_oasp_soak.py \
  --track multimodal-5model-soak \
  --llm-url http://100.120.2.65:8000 \
  --tts-url http://127.0.0.1:8001/tts \
  --asr-url http://127.0.0.1:8002/asr \
  --model dsv41 \
  --image-cmd '/path/to/qwen_image21 --width 1024 --height 1024 --steps 8 --sp 8 --seed {idx} --out /tmp/soak_img.png' \
  --video-dit-cmd '/path/to/h3_dit_bench' \
  --agent-adapter gaac-multimodal-oasp/adapters/run_octos_next.sh \
  --soak-sec 180 \
  --hbm-probe npu-smi \
  --out /tmp/gaac-oasp-track-b.json

# Or plug in Claude Code / Codex / ANY custom contestant coding agent:
#   --agent-adapter gaac-multimodal-oasp/adapters/run_claude_code.sh
#   --agent-adapter gaac-multimodal-oasp/adapters/run_codex.sh
#   CONTESTANT_CMD='my-agent --cwd "$GAAC_WORKSPACE" --prompt-file "$GAAC_PROMPT_FILE"' \
#     --agent-adapter gaac-multimodal-oasp/adapters/run_custom_agent.sh

python3 gaac-multimodal-oasp/eval/score_objective.py \
  --report /tmp/gaac-oasp-track-b.json \
  --checks gaac-multimodal-oasp/tasks/multimodal-5model-soak/checks.json

# 3. Rebuild results/trials.csv and print Markdown leaderboard
python3 gaac-multimodal-oasp/eval/summarize.py --rebuild-csv
```

---

## 6. Anti-Cheat & Measurement Traps (Observed & Guarded)

1. **Silent lossy LLM quantization disguised as co-hosting**: Quantizing a frontier LLM to aggressive 2/3-bit weights frees HBM to fit all 5 models on one node while degrading agent coding accuracy. Guarded by mandatory `precision_class` disclosure, `GAAC-Gold` lossless-weight requirement, and live `C=1/C=4` real coding-agent assertions.
2. **Fake L2 spill without freeing HBM (`unpinned = false`)**: Exporting KV chunks to Host RAM while leaving HBM blocks pinned produces inflated cache-hit scores on subsequent turns. Blocked by Hard Gate `test_d_require_unpinned` (`unpinned: true`) + cross-replica hydration verification (`hydrated_chunks > 0`).
3. **Cross-DP affinity amnesia on multi-replica clusters**: Warming a pinned context on DP1 and routing the resumed turn to DP0 causes silent full recomputation (`cached_tokens = 0`). Caught immediately by `hbm_pin_eviction_survival` (`≥ 85%` retention).
4. **Silent greedy drift after KV quantization/serialization**: Corrupted KV compression or RoPE offset bugs during Host RAM offload still return HTTP 200 fluent text. Caught by `bit_exact = true` greedy continuation equality at `temperature = 0.0`.
5. **Sequential benchmark cherry-picking**: Benchmarking 5 models one-by-one hides HBM spikes, HCCL port conflicts, and thread-safety crashes (`ACL error 361001`). Eliminated by Track B's overlapping `≥180 s` concurrent execution across all 5 model classes + live coding agents.
