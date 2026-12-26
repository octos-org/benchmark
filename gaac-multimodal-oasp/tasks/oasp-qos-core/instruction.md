# Track A: `oasp-qos-core` — Dynamic Scheduling & Tiered KV Cache QoS Core

## Objective

Verify that a contestant inference stack enforces production **Open Agent Serving Protocol (OASP)** Quality-of-Service (QoS) guarantees under saturation, eviction churn, and cross-replica host-memory hydration—independent of model family, runtime language, or accelerator vendor.

## Required HTTP API Contract

The contestant serving stack exposes an OpenAI-compatible + OASP QoS HTTP endpoint at `$GAAC_LLM_URL` (default `http://127.0.0.1:8000`):

1. **`POST /v1/chat/completions`** (streaming SSE):
   - Accepts optional `"schedule": {"priority": <0..255>, "task_id": "<id>"}`. Higher numeric priority MUST preempt lower-priority queued tasks for prefill/decode admission.
   - Emits OpenAI-compatible streaming deltas and final `usage` (including `prompt_tokens` and `prompt_tokens_details.cached_tokens`).
2. **`POST /v1/oasp/reprioritize`**:
   - Request: `{"task_id": "<id>", "priority": <0..255>}`
   - Response: `{"updated": true|false, ...}` and increments server metric `reprioritize_total` exposed by `GET /v1/oasp/kv/stats`.
3. **`POST /v1/oasp/warm`**, **`POST /v1/oasp/unpin`**, and **`POST /v1/oasp/chat`**:
   - `warm` pre-fills a named context (`ctx_id`) and pins its HBM KV blocks for `pin_ttl_ms`.
   - `chat` resumes from `parent_ctx_id` + `delta_messages` without recomputing pinned prefix blocks.
   - `unpin` releases HBM pin protection (with optional `"drop": true`).
4. **`POST /v1/oasp/kv/l2_spill`** and **`POST /v1/oasp/kv/l2_restore`**:
   - `l2_spill`: Exports a context's KV chunks from accelerator HBM to host RAM (Tier-2 / LMKDN store) and honors `"unpin": true` (`"unpinned": true` in response).
   - `l2_restore`: Hydrates KV chunks from host RAM back into accelerator HBM (supporting target replica selection or post-eviction cold hydration), reporting `hydrated_chunks` and `hydrated_tokens`.
5. **`GET /v1/oasp/kv/stats`**:
   - Reports live scheduler/KV metrics (`reprioritize_total`, per-replica block usage, and L2 host RAM store counters).

## The Four Mandatory Subtests

| Subtest | Workload | Primary Invariant Verified |
|---|---|---|
| **Test A · Dynamic Priority Queue** | `16` concurrent long-prompt `priority=10` flood requests + `6` staggered `priority=240` interactive voice probes | High-priority TTFT `p50` stays `≥2.5×` faster than low-priority flood (`max ≤ 2,000 ms`), `22/22` HTTP 200 |
| **Test B · Mid-Flight Reprioritization** | `72` concurrent queued `priority=10` requests; promote `6` tail tasks to `priority=250` while waiting | `≥80%` `updated: true`, `reprioritize_total` increments accordingly, promoted TTFT `p50` beats unpromoted tail by `≥1.5×`, `72/72` HTTP 200 |
| **Test C · HBM KV Pin Under Churn** | Warm+pin `≥2,048` tokens, then sequentially churn `≥10` unique unpinned long prompts exceeding single-replica HBM KV capacity | Resumed context retains `≥85%` cached tokens with `≥2.5×` TTFT speedup over cold warm |
| **Test D · Host RAM L2 Spill & Bit-Exact Restore** | Warm `≥3,072` tokens, record greedy (`temperature=0.0`) reference continuation, spill to Host RAM (`unpin=true`), hydrate onto clean replica / evicted HBM, resume greedy continuation | `unpinned: true`, `hydrated_chunks > 0`, **100% byte-identical greedy continuation (`bit_exact = true`)**, resumed TTFT speedup `≥2.5×` |

## Submission Deliverable

Run `eval/run_oasp_soak.py --track oasp-qos-core --out output/oasp-qos-core.json` (or submit an organizer-captured telemetry JSON matching the Track A schema), then score deterministically with `eval/score_objective.py`.
