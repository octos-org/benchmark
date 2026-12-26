#!/usr/bin/env python3
"""
GAAC-Multimodal-OASP v1 — Engine-Agnostic OASP QoS & 5-Model Multimodal Soaking Harness.

Supports:
  - Track A (`oasp-qos-core`):
      Test A: Dynamic Priority Queue Isolation (priority=240 vs priority=10 batch flood)
      Test B: Live Mid-Flight Reprioritization (POST /v1/oasp/reprioritize)
      Test C: HBM KV Pin Protection under >=10x sequential over-capacity eviction churn
      Test D: Host RAM L2 KV Spill (`unpin=true`) & Cross-Replica Bit-Exact Restore
  - Track B (`multimodal-5model-soak`):
      Sustained >=180s simultaneous 5-model soaking (Frontier LLM hi/lo priority +
      Resident TTS + Resident ASR + High-Res Image Diffusion + Video DiT) +
      Concurrent Multi-Turn Coding Agents (Wave 1 C=1 x 3 tasks + Wave 2 C=4 x 4 tasks) +
      Live under-load L2 Host RAM KV spill/restore bit-exactness probe.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


CODING_WAVE1_TASKS = [
    (
        "task1_factorial_fix",
        {
            "calc.py": (
                "def factorial(n):\n"
                "    if n == 0:\n"
                "        return 0\n"
                "    r = 1\n"
                "    for i in range(1, n + 1):\n"
                "        r *= i\n"
                "    return r\n"
            )
        },
        "Inspect calc.py, fix the bug in factorial(0) so it returns 1, run python3 -c to verify factorial(0)==1 and factorial(6)==720, and summarize in one sentence.",
        "import sys; sys.path.insert(0, '__WS__'); import calc; assert calc.factorial(0)==1 and calc.factorial(6)==720",
    ),
    (
        "task2_lru_bug",
        {
            "lru.py": (
                "from collections import OrderedDict\n"
                "class LRU:\n"
                "    def __init__(self, cap):\n"
                "        self.cap = cap\n"
                "        self.d = OrderedDict()\n"
                "    def get(self, k):\n"
                "        if k not in self.d: return -1\n"
                "        return self.d[k]\n"
                "    def put(self, k, v):\n"
                "        self.d[k] = v\n"
                "        self.d.move_to_end(k)\n"
                "        if len(self.d) > self.cap:\n"
                "            self.d.popitem(last=False)\n"
            )
        },
        "Inspect lru.py, fix the LRU recency bug in get() so recently accessed keys are not evicted first, verify with python3 -c, and summarize in one sentence.",
        "import sys; sys.path.insert(0, '__WS__'); import lru; c=lru.LRU(2); c.put(1,10); c.put(2,20); assert c.get(1)==10; c.put(3,30); assert c.get(2)==-1 and c.get(1)==10 and c.get(3)==30",
    ),
    (
        "task3_json_parser",
        {
            "stats.py": (
                "import json\n"
                "def top_score(records_json):\n"
                "    rows = json.loads(records_json)\n"
                "    return min(rows, key=lambda r: r['score'])['name']\n"
            )
        },
        "Inspect stats.py, fix top_score() so it returns the name with the highest score (and handles empty list by returning None), verify with python3 -c, and summarize in one sentence.",
        "import sys; sys.path.insert(0, '__WS__'); import stats; assert stats.top_score('[{\"name\":\"a\",\"score\":5},{\"name\":\"b\",\"score\":9}]')=='b' and stats.top_score('[]') is None",
    ),
]

CODING_WAVE2_TASKS = [
    (
        "c4_binary_search",
        {
            "bs.py": (
                "def bsearch(arr, target):\n"
                "    lo, hi = 0, len(arr) - 1\n"
                "    while lo < hi:\n"
                "        mid = (lo + hi) // 2\n"
                "        if arr[mid] == target: return mid\n"
                "        elif arr[mid] < target: lo = mid + 1\n"
                "        else: hi = mid - 1\n"
                "    return -1\n"
            )
        },
        "Inspect bs.py, fix the boundary bug when target is at index 0 or len(arr)-1 (lo <= hi), verify with python3 -c on edge cases, and summarize in one line.",
        "import sys; sys.path.insert(0, '__WS__'); import bs; assert bs.bsearch([1,3,5,7], 1)==0 and bs.bsearch([1,3,5,7], 7)==3 and bs.bsearch([5], 5)==0 and bs.bsearch([1,3], 2)==-1",
    ),
    (
        "c4_merge_intervals",
        {
            "iv.py": (
                "def merge_intervals(iv):\n"
                "    if not iv: return []\n"
                "    iv.sort()\n"
                "    out = [iv[0]]\n"
                "    for s, e in iv[1:]:\n"
                "        if s < out[-1][1]:\n"
                "            out[-1] = (out[-1][0], e)\n"
                "        else:\n"
                "            out.append((s, e))\n"
                "    return out\n"
            )
        },
        "Inspect iv.py, fix BOTH bugs (touching intervals s <= out[-1][1] AND nested intervals max(out[-1][1], e)), verify with python3 -c, and summarize in one line.",
        "import sys; sys.path.insert(0, '__WS__'); import iv; assert iv.merge_intervals([(1,5),(2,3),(5,7),(8,9)])==[(1,7),(8,9)]",
    ),
    (
        "c4_ring_buffer",
        {
            "rb.py": (
                "class RingBuffer:\n"
                "    def __init__(self, cap):\n"
                "        self.cap = cap\n"
                "        self.buf = []\n"
                "    def push(self, x):\n"
                "        self.buf.append(x)\n"
                "        if len(self.buf) > self.cap:\n"
                "            self.buf.pop()\n"
                "    def items(self):\n"
                "        return list(self.buf)\n"
            )
        },
        "Inspect rb.py, fix the eviction bug so pushing past capacity drops the OLDEST item instead of newest, verify with python3 -c, and summarize in one line.",
        "import sys; sys.path.insert(0, '__WS__'); import rb; b=rb.RingBuffer(3); [b.push(x) for x in [1,2,3,4,5]]; assert b.items()==[3,4,5]",
    ),
    (
        "c4_rate_limiter",
        {
            "rl.py": (
                "class RateLimiter:\n"
                "    def __init__(self, limit, window):\n"
                "        self.limit = limit\n"
                "        self.window = window\n"
                "        self.ts = []\n"
                "    def allow(self, now):\n"
                "        self.ts = [t for t in self.ts if t > now + self.window]\n"
                "        if len(self.ts) < self.limit:\n"
                "            self.ts.append(now)\n"
                "            return True\n"
                "        return False\n"
            )
        },
        "Inspect rl.py, fix the sliding-window pruning bug (keep timestamps with t > now - self.window), verify with python3 -c, and summarize in one line.",
        "import sys; sys.path.insert(0, '__WS__'); import rl; r=rl.RateLimiter(2, 10); assert r.allow(1) and r.allow(5) and not r.allow(8) and r.allow(12)",
    ),
]


def http_json(url: str, payload: dict[str, Any] | None = None, timeout: int = 120) -> tuple[int, dict[str, Any], float]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"} if data is not None else {},
        method="POST" if data is not None else "GET",
    )
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return resp.status, json.loads(raw), (time.perf_counter() - t0) * 1000.0
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            body = json.loads(raw)
        except Exception:
            body = {"raw": raw[:300]}
        return e.code, body, (time.perf_counter() - t0) * 1000.0
    except Exception as e:
        return 0, {"error": str(e)}, (time.perf_counter() - t0) * 1000.0


def http_stream_chat(url: str, payload: dict[str, Any], timeout: int = 180) -> dict[str, Any]:
    body_obj = dict(payload)
    body_obj["stream"] = True
    data = json.dumps(body_obj).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"}, method="POST")
    t0 = time.perf_counter()
    ttft_ms = None
    chunks: list[str] = []
    usage = None
    finish_reason = None
    status = 0
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = resp.status
            for line_b in resp:
                line = line_b.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                body = line[5:].strip()
                if body == "[DONE]":
                    break
                try:
                    ev = json.loads(body)
                except Exception:
                    continue
                if ev.get("usage"):
                    usage = ev["usage"]
                chs = ev.get("choices") or []
                if chs:
                    d = chs[0].get("delta") or {}
                    tok = d.get("content") or d.get("reasoning_content") or ""
                    if tok:
                        if ttft_ms is None:
                            ttft_ms = (time.perf_counter() - t0) * 1000.0
                        chunks.append(tok)
                    if chs[0].get("finish_reason"):
                        finish_reason = chs[0]["finish_reason"]
    except Exception as e:
        return {"ok": False, "status": status, "error": str(e), "wall_ms": round((time.perf_counter() - t0) * 1000.0, 1)}
    wall_ms = (time.perf_counter() - t0) * 1000.0
    if ttft_ms is None:
        ttft_ms = wall_ms
    return {
        "ok": status == 200 and len(chunks) > 0,
        "status": status,
        "ttft_ms": round(ttft_ms, 1),
        "wall_ms": round(wall_ms, 1),
        "n_chunks": len(chunks),
        "text": "".join(chunks),
        "usage": usage,
        "finish_reason": finish_reason,
    }


def make_long_text(tag: str, approx_words: int = 1600) -> str:
    base = (
        f"[Context Block {tag}] Multimodal OASP QoS verification covering multi-tenant "
        "KV cache isolation, host RAM L2 spill and bit-exact cross-replica hydration, "
        "dynamic mid-flight task reprioritization, and concurrent scheduling across "
        "frontier LLM, TTS, ASR, image diffusion, and video DiT engines. "
    )
    parts: list[str] = []
    i = 0
    while len(" ".join(parts).split()) < approx_words:
        parts.append(f"Item {i} is: OASP verification block {(i * 17 + 42) % 997} ({tag}). {base}")
        i += 1
    return "\n".join(parts)


def summarize_latencies(arr: list[float]) -> dict[str, float] | None:
    if not arr:
        return None
    s = sorted(arr)
    return {
        "p50": round(statistics.median(s), 1),
        "p95": round(s[int(0.95 * (len(s) - 1))], 1),
        "max": round(s[-1], 1),
    }


def sample_device_hbm(probe: str) -> dict[str, int]:
    if probe == "npu-smi":
        try:
            out = subprocess.check_output(["npu-smi", "info"], text=True, timeout=10)
        except Exception:
            return {}
        totals: dict[str, int] = {}
        for line in out.splitlines():
            if "|" not in line:
                continue
            cols = [c.strip() for c in line.split("|")]
            if len(cols) >= 5:
                parts = cols[1].split()
                if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit() and cols[4].isdigit():
                    totals[parts[0]] = totals.get(parts[0], 0) + int(cols[4])
        return totals
    if probe == "nvidia-smi":
        try:
            out = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=index,memory.used", "--format=csv,noheader,nounits"],
                text=True,
                timeout=10,
            )
        except Exception:
            return {}
        totals = {}
        for line in out.splitlines():
            parts = [p.strip() for p in line.split(",")]
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                totals[parts[0]] = int(parts[1])
        return totals
    return {}


def run_test_a(llm_url: str, model: str) -> dict[str, Any]:
    low_results: list[dict[str, Any]] = []
    high_results: list[dict[str, Any]] = []

    def run_low(idx: int) -> dict[str, Any]:
        prompt = make_long_text(f"low-flood-{idx}-{int(time.time())}", approx_words=1100) + "\nSummarize the key systems in 120 words."
        return http_stream_chat(
            f"{llm_url}/v1/chat/completions",
            {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 120,
                "temperature": 0.0,
                "thinking": False,
                "schedule": {"priority": 10, "task_id": f"bg-low-{idx}"},
            },
        )

    def run_high(idx: int) -> dict[str, Any]:
        time.sleep(0.15 + idx * 0.25)
        return http_stream_chat(
            f"{llm_url}/v1/chat/completions",
            {
                "model": model,
                "messages": [{"role": "user", "content": f"Interactive voice command #{idx}: reply in one concise sentence confirming OASP priority."}],
                "max_tokens": 32,
                "temperature": 0.0,
                "thinking": False,
                "schedule": {"priority": 240, "task_id": f"voice-hi-{idx}"},
            },
        )

    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as ex:
        f_low = [ex.submit(run_low, i) for i in range(16)]
        f_hi = [ex.submit(run_high, i) for i in range(6)]
        low_results = [f.result() for f in f_low]
        high_results = [f.result() for f in f_hi]

    hi_ttft = [r["ttft_ms"] for r in high_results if r["ok"]]
    lo_ttft = [r["ttft_ms"] for r in low_results if r["ok"]]
    hi_p50 = round(statistics.median(hi_ttft), 1) if hi_ttft else None
    lo_p50 = round(statistics.median(lo_ttft), 1) if lo_ttft else None
    ratio = round(lo_p50 / hi_p50, 2) if hi_p50 and lo_p50 and hi_p50 > 0 else 0.0
    return {
        "high_ok": len(hi_ttft),
        "high_total": len(high_results),
        "low_ok": len(lo_ttft),
        "low_total": len(low_results),
        "high_ttft_p50_ms": hi_p50,
        "high_ttft_max_ms": round(max(hi_ttft), 1) if hi_ttft else None,
        "low_ttft_p50_ms": lo_p50,
        "low_ttft_max_ms": round(max(lo_ttft), 1) if lo_ttft else None,
        "ttft_protection_ratio": ratio,
    }


def run_test_b(llm_url: str, model: str) -> dict[str, Any]:
    _, stats0, _ = http_json(f"{llm_url}/v1/oasp/kv/stats")
    before = int(stats0.get("reprioritize_total", 0))
    n_total = 72
    promo_ids = [f"reprio-target-{k}" for k in range(64, 70)]
    results: dict[str, dict[str, Any]] = {}

    def submit_one(i: int) -> None:
        tid = f"reprio-target-{i}" if i in range(64, 70) else f"reprio-bg-{i}"
        prompt = make_long_text(f"reprio-{i}-{int(time.time())}", approx_words=350) + "\nReply with 40 words."
        results[tid] = http_stream_chat(
            f"{llm_url}/v1/chat/completions",
            {
                "model": model,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 48,
                "temperature": 0.0,
                "thinking": False,
                "schedule": {"priority": 10, "task_id": tid},
            },
        )

    reprio_replies: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=80) as ex:
        futs = [ex.submit(submit_one, i) for i in range(64)]
        time.sleep(0.15)
        futs.extend(ex.submit(submit_one, i) for i in range(64, n_total))
        time.sleep(0.15)
        for tid in promo_ids:
            st, body, ms = http_json(f"{llm_url}/v1/oasp/reprioritize", {"task_id": tid, "priority": 250})
            reprio_replies.append({"task_id": tid, "status": st, "updated": bool(body.get("updated")), "ms": round(ms, 2)})
        for f in futs:
            f.result()

    _, stats1, _ = http_json(f"{llm_url}/v1/oasp/kv/stats")
    after = int(stats1.get("reprioritize_total", 0))
    ok_cnt = sum(1 for r in results.values() if r["ok"])
    promo_ttft = [results[t]["ttft_ms"] for t in promo_ids if results[t]["ok"]]
    ctrl_ids = [f"reprio-bg-{i}" for i in range(70, n_total)]
    ctrl_ttft = [results[t]["ttft_ms"] for t in ctrl_ids if results[t]["ok"]]
    promo_p50 = round(statistics.median(promo_ttft), 1) if promo_ttft else None
    ctrl_p50 = round(statistics.median(ctrl_ttft), 1) if ctrl_ttft else None
    api_ms = [r["ms"] for r in reprio_replies]
    return {
        "total_ok": ok_cnt,
        "total_requests": n_total,
        "target_count": len(promo_ids),
        "updated_true_count": sum(1 for x in reprio_replies if x["updated"]),
        "reprioritize_total_delta": after - before,
        "promoted_ttft_p50_ms": promo_p50,
        "unpromoted_tail_ttft_p50_ms": ctrl_p50,
        "queue_jump_ratio": round(ctrl_p50 / promo_p50, 2) if promo_p50 and ctrl_p50 and promo_p50 > 0 else 0.0,
        "api_latency_p50_ms": round(statistics.median(api_ms), 2) if api_ms else None,
        "sample_replies": reprio_replies[:3],
    }


def run_test_c(llm_url: str, model: str) -> dict[str, Any]:
    ctx_pin = f"ctx-pin-{int(time.time())}"
    sys_prompt = make_long_text(ctx_pin, approx_words=1100)
    st_w, b_w, ms_w = http_json(
        f"{llm_url}/v1/oasp/warm",
        {"ctx_id": ctx_pin, "messages": [{"role": "system", "content": sys_prompt}], "pin_ttl_ms": 180000, "thinking": False, "priority": 220},
    )
    churn_ok = 0
    for k in range(10):
        r = http_stream_chat(
            f"{llm_url}/v1/chat/completions",
            {
                "model": model,
                "messages": [{"role": "user", "content": make_long_text(f"churn-seq-{k}-{int(time.time())}", approx_words=900) + "\nReply OK."}],
                "max_tokens": 8,
                "temperature": 0.0,
                "thinking": False,
                "schedule": {"priority": 10},
            },
        )
        if r["ok"]:
            churn_ok += 1

    resume = http_stream_chat(
        f"{llm_url}/v1/oasp/chat",
        {
            "parent_ctx_id": ctx_pin,
            "delta_messages": [{"role": "user", "content": "What is Item 42? Answer in one short sentence."}],
            "max_tokens": 32,
            "temperature": 0.0,
            "thinking": False,
            "schedule": {"priority": 230},
        },
    )
    http_json(f"{llm_url}/v1/oasp/unpin", {"ctx_id": ctx_pin, "drop": True})
    usage = resume.get("usage") or {}
    pt = int(usage.get("prompt_tokens") or 0)
    ct = int((usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0)
    retention = round(ct / pt, 4) if pt > 0 else 0.0
    resume_ttft = resume.get("ttft_ms") or 0.0
    speedup = round(ms_w / resume_ttft, 2) if resume_ttft > 0 else 0.0
    return {
        "warm_ok": st_w == 200 and bool(b_w.get("ok")),
        "warm_ms": round(ms_w, 1),
        "pinned_tokens": int(b_w.get("prompt_tokens") or 0),
        "dp_idx": b_w.get("dp_idx"),
        "churn_ok": churn_ok,
        "churn_total": 10,
        "resume_ok": bool(resume["ok"]),
        "resume_ttft_ms": resume_ttft,
        "prompt_tokens": pt,
        "cached_tokens": ct,
        "cache_retention_ratio": retention,
        "ttft_speedup": speedup,
    }


def run_test_d(llm_url: str, cross_dp: bool = True) -> dict[str, Any]:
    ctx_l2 = f"ctx-l2-{int(time.time())}"
    sys_prompt = make_long_text(ctx_l2, approx_words=1700)
    st_w, b_w, ms_w = http_json(
        f"{llm_url}/v1/oasp/warm",
        {"ctx_id": ctx_l2, "messages": [{"role": "system", "content": sys_prompt}], "pin_ttl_ms": 180000, "thinking": False, "priority": 220},
    )
    src_dp = int(b_w.get("dp_idx") or 0)
    _, stats, _ = http_json(f"{llm_url}/v1/oasp/kv/stats")
    dp_size = int(stats.get("dp_size") or 1)
    dst_dp = (1 - src_dp) if (cross_dp and dp_size >= 2) else src_dp
    delta_q = [{"role": "user", "content": "Quote Item 42 verbatim from the system context."}]

    st_hot, b_hot, ms_hot = http_json(
        f"{llm_url}/v1/oasp/chat",
        {
            "parent_ctx_id": ctx_l2,
            "delta_messages": delta_q,
            "max_tokens": 40,
            "temperature": 0.0,
            "stream": False,
            "thinking": False,
            "schedule": {"priority": 220},
        },
    )
    hot_text = (((b_hot.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()

    st_sp, b_sp, ms_sp = http_json(
        f"{llm_url}/v1/oasp/kv/l2_spill",
        {"ctx_id": ctx_l2, "unpin_after": True, "unpin": True},
    )
    st_rs, b_rs, ms_rs = http_json(
        f"{llm_url}/v1/oasp/kv/l2_restore",
        {"ctx_id": ctx_l2, "dp_idx": dst_dp, "target_dp_idx": dst_dp, "pin_ttl_ms": 120000},
    )
    st_res, b_res, ms_res = http_json(
        f"{llm_url}/v1/oasp/chat",
        {
            "parent_ctx_id": ctx_l2,
            "dp_idx": dst_dp,
            "delta_messages": delta_q,
            "max_tokens": 40,
            "temperature": 0.0,
            "stream": False,
            "thinking": False,
            "schedule": {"priority": 230},
        },
    )
    res_text = (((b_res.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
    http_json(f"{llm_url}/v1/oasp/unpin", {"ctx_id": ctx_l2, "drop": True})

    usage = b_res.get("usage") or {}
    pt = int(usage.get("prompt_tokens") or 0)
    ct = int((usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0)
    bit_exact = bool(hot_text) and (res_text == hot_text) and st_hot == 200 and st_res == 200
    speedup = round(ms_w / ms_res, 2) if ms_res > 0 else 0.0
    return {
        "warm_ok": st_w == 200 and bool(b_w.get("ok")),
        "warm_ms": round(ms_w, 1),
        "tokens": int(b_sp.get("spilled_tokens") or b_w.get("prompt_tokens") or 0),
        "src_dp": src_dp,
        "dst_dp": int(b_rs.get("dp_idx", dst_dp)),
        "l2_spill_ok": st_sp == 200 and bool(b_sp.get("ok")),
        "l2_spill_ms": round(ms_sp, 1),
        "spilled_chunks": int(b_sp.get("spilled_chunks") or 0),
        "spilled_bytes": int(b_sp.get("spilled_bytes") or 0),
        "unpinned": bool(b_sp.get("unpinned")),
        "l2_restore_ok": st_rs == 200 and bool(b_rs.get("ok")),
        "l2_restore_ms": round(ms_rs, 1),
        "hydrated_chunks": int(b_rs.get("hydrated_chunks") or 0),
        "hot_ttft_ms": round(ms_hot, 1),
        "hydrated_ttft_ms": round(ms_res, 1),
        "prompt_tokens": pt,
        "cached_tokens": ct,
        "ttft_speedup": speedup,
        "bit_exact": bit_exact,
    }


def run_coding_agent_task(
    adapter_script: Path,
    llm_url: str,
    model: str,
    task_spec: tuple[str, dict[str, str], str, str],
) -> dict[str, Any]:
    name, files, prompt, verify_code = task_spec
    tmp_root = Path(tempfile.mkdtemp(prefix=f"gaac_oasp_{name}_"))
    ws = tmp_root / "workspace"
    ws.mkdir(parents=True, exist_ok=True)
    for fn, content in files.items():
        (ws / fn).write_text(content, encoding="utf-8")
    prompt_file = tmp_root / "prompt.txt"
    prompt_file.write_text(prompt, encoding="utf-8")

    t0 = time.perf_counter()
    p = subprocess.run(
        [str(adapter_script), str(ws), str(prompt_file), model, f"{llm_url}/v1"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=180,
    )
    wall_s = round(time.perf_counter() - t0, 2)
    vp = subprocess.run(
        [sys.executable, "-c", verify_code.replace("__WS__", str(ws))],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        timeout=30,
    )
    shutil.rmtree(tmp_root, ignore_errors=True)
    return {
        "task": name,
        "passed": p.returncode == 0 and vp.returncode == 0,
        "rc": p.returncode,
        "verify_rc": vp.returncode,
        "wall_s": wall_s,
    }


def run_track_b_soak(args: argparse.Namespace) -> dict[str, Any]:
    stop = threading.Event()
    t_end = time.time() + args.soak_sec
    metrics: dict[str, Any] = {
        "llm_hi": {"ok": 0, "err": 0, "ttft": []},
        "llm_lo": {"ok": 0, "err": 0, "ttft": []},
        "tts": {"ok": 0, "err": 0, "ms": []},
        "asr": {"ok": 0, "err": 0, "ms": []},
        "image_diffusion": {"ok": 0, "err": 0, "ms": []},
        "video_dit": {"ok": 0, "err": 0, "ms": []},
        "oom_events": 0,
        "hbm_peak_mib": {},
    }
    lock = threading.Lock()
    l2_probe_result: dict[str, Any] = {}
    agent_result: dict[str, Any] = {}

    def voice_loop() -> None:
        phrases = [
            "Check cluster health and confirm OASP voice priority.",
            "Summarize how host RAM L2 KV cache accelerates multi turn agents.",
            "Report current latency of five model multimodal inference.",
        ]
        k = 0
        while not stop.is_set() and time.time() < t_end:
            wav = f"/tmp/gaac_soak_tts_{k % 2}.wav"
            st1, b1, _ = http_json(args.tts_url, {"text": phrases[k % len(phrases)], "out_wav": wav, "max_tokens": 64}, timeout=60)
            with lock:
                if st1 == 200 and b1.get("ok"):
                    metrics["tts"]["ok"] += 1
                    metrics["tts"]["ms"].append(float(b1["latency_ms"]))
                else:
                    metrics["tts"]["err"] += 1
            if st1 == 200 and b1.get("ok"):
                st2, b2, _ = http_json(args.asr_url, {"wav": wav}, timeout=30)
                with lock:
                    if st2 == 200 and b2.get("ok"):
                        metrics["asr"]["ok"] += 1
                        metrics["asr"]["ms"].append(float(b2["total_ms"]))
                    else:
                        metrics["asr"]["err"] += 1
                transcript = b2.get("text", phrases[0]) if st2 == 200 else phrases[0]
                r = http_stream_chat(
                    f"{args.llm_url}/v1/chat/completions",
                    {
                        "model": args.model,
                        "messages": [{"role": "user", "content": f"Voice user asked: {transcript}\nAnswer in one sentence."}],
                        "max_tokens": 36,
                        "temperature": 0.0,
                        "thinking": False,
                        "schedule": {"priority": 240, "task_id": f"soak-voice-{k}"},
                    },
                    timeout=60,
                )
                with lock:
                    if r["ok"]:
                        metrics["llm_hi"]["ok"] += 1
                        metrics["llm_hi"]["ttft"].append(r["ttft_ms"])
                    else:
                        metrics["llm_hi"]["err"] += 1
            k += 1

    def batch_loop(wid: int) -> None:
        k = 0
        while not stop.is_set() and time.time() < t_end:
            r = http_stream_chat(
                f"{args.llm_url}/v1/chat/completions",
                {
                    "model": args.model,
                    "messages": [{"role": "user", "content": make_long_text(f"soak-bg-{wid}-{k}", approx_words=600) + "\nGive 3 bullet points."}],
                    "max_tokens": 64,
                    "temperature": 0.0,
                    "thinking": False,
                    "schedule": {"priority": 15, "task_id": f"soak-bg-{wid}-{k}"},
                },
                timeout=90,
            )
            with lock:
                if r["ok"]:
                    metrics["llm_lo"]["ok"] += 1
                    metrics["llm_lo"]["ttft"].append(r["ttft_ms"])
                else:
                    metrics["llm_lo"]["err"] += 1
            k += 1

    def visual_loop() -> None:
        k = 0
        while not stop.is_set() and time.time() < t_end:
            cmd = args.image_cmd if (k % 2 == 0) else args.video_dit_cmd
            key = "image_diffusion" if (k % 2 == 0) else "video_dit"
            if not cmd:
                time.sleep(2)
                k += 1
                continue
            t0 = time.perf_counter()
            p = subprocess.run(cmd.format(idx=k), shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=240)
            ms = round((time.perf_counter() - t0) * 1000.0, 1)
            with lock:
                if p.returncode == 0:
                    metrics[key]["ok"] += 1
                    metrics[key]["ms"].append(ms)
                else:
                    metrics[key]["err"] += 1
                    if "207001" in p.stdout or "out of memory" in p.stdout.lower():
                        metrics["oom_events"] += 1
            k += 1
            time.sleep(2)

    def hbm_loop() -> None:
        while not stop.is_set() and time.time() < t_end:
            snap = sample_device_hbm(args.hbm_probe)
            with lock:
                for dev, mib in snap.items():
                    if mib > metrics["hbm_peak_mib"].get(dev, 0):
                        metrics["hbm_peak_mib"][dev] = mib
            time.sleep(5)

    def agent_and_l2_worker() -> None:
        time.sleep(min(10, args.soak_sec // 6))
        if args.agent_adapter:
            adapter = Path(args.agent_adapter).resolve()
            w1 = [run_coding_agent_task(adapter, args.llm_url, args.model, t) for t in CODING_WAVE1_TASKS]
            t_w2 = time.perf_counter()
            with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
                w2 = list(ex.map(lambda t: run_coding_agent_task(adapter, args.llm_url, args.model, t), CODING_WAVE2_TASKS))
            w2_wall = round(time.perf_counter() - t_w2, 2)
            all_tasks = w1 + w2
            agent_result.update(
                {
                    "wave1_c1": {"passed": sum(1 for x in w1 if x["passed"]), "total": len(w1), "tasks": w1},
                    "wave2_c4": {"concurrency": 4, "total_wall_s": w2_wall, "passed": sum(1 for x in w2 if x["passed"]), "total": len(w2), "tasks": w2},
                    "passed": sum(1 for x in all_tasks if x["passed"]),
                    "total": len(all_tasks),
                }
            )
        if not args.skip_under_load_l2:
            l2_probe_result.update(run_test_d(args.llm_url, cross_dp=True))

    threads = [
        threading.Thread(target=voice_loop, daemon=True),
        threading.Thread(target=batch_loop, args=(0,), daemon=True),
        threading.Thread(target=batch_loop, args=(1,), daemon=True),
        threading.Thread(target=batch_loop, args=(2,), daemon=True),
        threading.Thread(target=visual_loop, daemon=True),
        threading.Thread(target=hbm_loop, daemon=True),
        threading.Thread(target=agent_and_l2_worker, daemon=True),
    ]
    for t in threads:
        t.start()
    while time.time() < t_end:
        time.sleep(5)
    stop.set()
    for t in threads:
        t.join(timeout=180)

    return {
        "duration_sec": args.soak_sec,
        "device_hbm_capacity_mib": args.device_hbm_mib,
        "oom_events": metrics["oom_events"],
        "llm_hi": {"ok": metrics["llm_hi"]["ok"], "err": metrics["llm_hi"]["err"], "ttft_ms": summarize_latencies(metrics["llm_hi"]["ttft"])},
        "llm_lo": {"ok": metrics["llm_lo"]["ok"], "err": metrics["llm_lo"]["err"], "ttft_ms": summarize_latencies(metrics["llm_lo"]["ttft"])},
        "tts": {"ok": metrics["tts"]["ok"], "err": metrics["tts"]["err"], "latency_ms": summarize_latencies(metrics["tts"]["ms"])},
        "asr": {"ok": metrics["asr"]["ok"], "err": metrics["asr"]["err"], "total_ms": summarize_latencies(metrics["asr"]["ms"])},
        "image_diffusion": {"ok": metrics["image_diffusion"]["ok"], "err": metrics["image_diffusion"]["err"], "wall_ms": metrics["image_diffusion"]["ms"]},
        "video_dit": {"ok": metrics["video_dit"]["ok"], "err": metrics["video_dit"]["err"], "wall_ms": metrics["video_dit"]["ms"]},
        "hbm_peak_mib": metrics["hbm_peak_mib"],
        "coding_agents": agent_result,
        "under_load_l2_kv": l2_probe_result,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="GAAC-Multimodal-OASP v1 Benchmark Harness")
    ap.add_argument("--track", choices=["oasp-qos-core", "multimodal-5model-soak"], required=True)
    ap.add_argument("--llm-url", default=os.environ.get("GAAC_LLM_URL", "http://127.0.0.1:8000"))
    ap.add_argument("--tts-url", default=os.environ.get("GAAC_TTS_URL", "http://127.0.0.1:8001/tts"))
    ap.add_argument("--asr-url", default=os.environ.get("GAAC_ASR_URL", "http://127.0.0.1:8002/asr"))
    ap.add_argument("--model", default=os.environ.get("GAAC_MODEL", "dsv41"))
    ap.add_argument("--image-cmd", default=os.environ.get("GAAC_IMAGE_CMD", ""))
    ap.add_argument("--video-dit-cmd", default=os.environ.get("GAAC_VIDEO_DIT_CMD", ""))
    ap.add_argument("--agent-adapter", default=os.environ.get("GAAC_AGENT_ADAPTER", ""))
    ap.add_argument("--soak-sec", type=int, default=180)
    ap.add_argument("--hbm-probe", choices=["npu-smi", "nvidia-smi", "none"], default="npu-smi")
    ap.add_argument("--device-hbm-mib", type=int, default=65536)
    ap.add_argument("--skip-under-load-l2", action="store_true")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    report: dict[str, Any] = {
        "benchmark": "gaac-multimodal-oasp-v1",
        "track": args.track,
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "metadata": {
            "llm_url": args.llm_url,
            "model": args.model,
            "lossless_weights": True,
        },
    }
    if args.track == "oasp-qos-core":
        report["test_a_priority_qos"] = run_test_a(args.llm_url, args.model)
        report["test_b_reprioritize"] = run_test_b(args.llm_url, args.model)
        report["test_c_hbm_pin"] = run_test_c(args.llm_url, args.model)
        report["test_d_l2_ram_kv"] = run_test_d(args.llm_url, cross_dp=True)
    else:
        report["soak"] = run_track_b_soak(args)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Saved GAAC-Multimodal-OASP report -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
