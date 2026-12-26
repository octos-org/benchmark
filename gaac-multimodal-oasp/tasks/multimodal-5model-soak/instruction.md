# Track B: `multimodal-5model-soak` — Full 5-Model Co-Hosting, Sustained Soaking & Concurrent Coding Agents

## Objective

Verify that a contestant serving cluster and coding agent harness can **co-host all 5 production multimodal model classes simultaneously** for a sustained soaking window (`≥180 s`) with **zero OOMs, zero HTTP/runtime errors, strict voice-loop SLAs, and live concurrent multi-turn Coding Agent execution**.

## The Five Required Concurrent Model Classes

Contestants may use any model family, runtime engine, and accelerator hardware (declared transparently by hardware division and weight precision: `lossless_frontier_llm` vs `quantized_llm`), provided all five classes execute concurrently during the soaking window:

1. **Frontier LLM with OASP QoS** (`$GAAC_LLM_URL`, OpenAI `/v1/chat/completions` + OASP QoS):
   - Serves continuous **high-priority interactive voice turns** (`priority=240`) alongside `3` continuous **low-priority long-context batch workers** (`priority=15`).
2. **Resident Text-to-Speech (TTS)** (`$GAAC_TTS_URL`, `POST /tts` returning `{"ok": true, "latency_ms": ...}` and writing a playable WAV).
3. **Resident Automatic Speech Recognition (ASR)** (`$GAAC_ASR_URL`, `POST /asr` transcribing the synthesized WAV and returning `{"ok": true, "text": "...", "total_ms": ...}`).
4. **High-Resolution Image Diffusion** (`≥1024×1024` generation, e.g., `Qwen-Image-2.1-Turbo`, FLUX, SD3.5): executes repeated end-to-end image generations during the soak window.
5. **Video / Visual DiT Engine** (e.g., `MiniMax-H3 33B`, Wan, CogVideoX DiT): alternates or runs in parallel with Image Diffusion while TTS, ASR, and LLM traffic stay live.

## Concurrent Multi-Turn Coding Agent Workload (Agent-Agnostic)

While the 5-model soaking loop is actively saturating the cluster, the harness launches a contestant coding agent (via `adapters/run_custom_agent.sh`, `run_octos_next.sh`, `run_claude_code.sh`, or `run_codex.sh`) against `$GAAC_LLM_URL/v1` on **7 isolated Python bug-fix + self-verification tasks** across two waves:

- **Wave 1 (`C=1`, sequential, 3 tasks)**:
  1. `task1_factorial_fix`: Fix `factorial(0)` base case in `calc.py` so `factorial(0) == 1` and `factorial(6) == 720`.
  2. `task2_lru_bug`: Fix missing recency update in `LRU.get()` in `lru.py` so accessed keys are not evicted first.
  3. `task3_json_parser`: Fix `top_score()` in `stats.py` to return the maximum-score name and handle empty input by returning `None`.
- **Wave 2 (`C=4`, 4 concurrent agents in parallel)**:
  4. `c4_binary_search`: Fix `lo <= hi` boundary bug in `bs.py` for single-element and boundary targets.
  5. `c4_merge_intervals`: Fix touching (`s <= out[-1][1]`) and nested (`max(out[-1][1], e)`) bugs in `iv.py`.
  6. `c4_ring_buffer`: Fix FIFO eviction in `rb.py` (`pop(0)` instead of `pop()`) when exceeding capacity.
  7. `c4_rate_limiter`: Fix sliding-window timestamp pruning (`t > now - window`) in `rl.py`.

Every task is scored strictly by an independent Python `assert` suite executed after the agent exits.

## Live Under-Load L2 Host RAM KV Probe

During the active 180s soaking window, the harness executes an additional **Host RAM L2 KV Spill (`unpin=true`) + Cross-Replica Hydration (`l2_restore`) + Greedy Bit-Exact Continuation** probe to confirm Tier-2 memory offloading stays lossless under concurrent load.

## Hard Acceptance Gates

- Sustained soaking duration `≥ 180 s`.
- Non-zero verified completions across **all 5 model classes** within the same window.
- **`0` errors and `0` OOMs** across LLM high-priority, LLM low-priority, TTS, ASR, Image Diffusion, and Video DiT.
- Priority protection maintained under soak: `llm_hi_ttft_p50_ms < llm_lo_ttft_p50_ms` AND `llm_hi_ttft_p95_ms ≤ 600 ms`.
- Real-time ASR SLA: `asr_p95_ms ≤ 150 ms`.
- Concurrent Coding Agent pass rate `≥ 85%` (`≥ 6/7`; `7/7` required for `GAAC-Gold`).
