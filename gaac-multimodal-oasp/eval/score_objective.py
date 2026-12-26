#!/usr/bin/env python3
"""
GAAC-Multimodal-OASP v1 — Deterministic Objective Scorer & Certification Tier Classifier.

Zero external dependencies (Python 3.10+ stdlib only).
Evaluates Track A (`oasp-qos-core`) or Track B (`multimodal-5model-soak`) telemetry JSONs
against each track's `checks.json`, enforcing Hard Gates before computing the 0–100 score
and GAAC certification tier (`GAAC-Gold`, `GAAC-Silver`, `GAAC-Bronze`, or `FAIL`).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def higher_better(val: float, floor: float, target: float, max_pts: float) -> float:
    if target <= floor:
        return max_pts if val >= target else 0.0
    if val >= target:
        return max_pts
    if val <= floor:
        return round(max_pts * 0.4, 2) if val >= floor else 0.0
    frac = (val - floor) / (target - floor)
    return round(max_pts * (0.4 + 0.6 * clamp01(frac)), 2)


def lower_better(val: float, ideal: float, ceil: float, max_pts: float) -> float:
    if val <= ideal:
        return max_pts
    if val >= ceil:
        return round(max_pts * 0.2, 2) if val <= ceil else 0.0
    frac = (ceil - val) / (ceil - ideal)
    return round(max_pts * (0.2 + 0.8 * clamp01(frac)), 2)


def score_track_a(data: dict[str, Any], checks: dict[str, Any]) -> dict[str, Any]:
    hg = checks["hard_gates"]
    sc = checks["scoring"]
    ta = data.get("test_a_priority_qos") or {}
    tb = data.get("test_b_reprioritize") or {}
    tc = data.get("test_c_hbm_pin") or {}
    td = data.get("test_d_l2_ram_kv") or {}
    meta = data.get("metadata") or {}

    hi_ok = int(ta.get("high_ok") or 0)
    hi_tot = max(1, int(ta.get("high_total") or 6))
    lo_ok = int(ta.get("low_ok") or 0)
    lo_tot = max(1, int(ta.get("low_total") or 16))
    hi_p50 = float(ta.get("high_ttft_p50_ms") or 1e9)
    hi_max = float(ta.get("high_ttft_max_ms") or 1e9)
    lo_p50 = float(ta.get("low_ttft_p50_ms") or 0.0)
    prot_ratio = float(ta.get("ttft_protection_ratio") or (lo_p50 / hi_p50 if hi_p50 > 0 else 0.0))

    tb_ok = int(tb.get("total_ok") or 0)
    tb_tot = max(1, int(tb.get("total_requests") or 72))
    tb_targets = max(1, int(tb.get("target_count") or 6))
    tb_upd = int(tb.get("updated_true_count") or 0)
    tb_delta = int(tb.get("reprioritize_total_delta") or 0)
    promo_p50 = float(tb.get("promoted_ttft_p50_ms") or 1e9)
    tail_p50 = float(tb.get("unpromoted_tail_ttft_p50_ms") or 0.0)
    jump_ratio = float(tb.get("queue_jump_ratio") or (tail_p50 / promo_p50 if promo_p50 > 0 else 0.0))
    reprio_api_ms = float(tb.get("api_latency_p50_ms") or 1500.0)

    c_ret = float(tc.get("cache_retention_ratio") or 0.0)
    c_spd = float(tc.get("ttft_speedup") or 0.0)
    c_ok = bool(tc.get("warm_ok")) and bool(tc.get("resume_ok"))

    d_spill_ok = bool(td.get("l2_spill_ok"))
    d_unpinned = bool(td.get("unpinned"))
    d_restore_ok = bool(td.get("l2_restore_ok"))
    d_hyd = int(td.get("hydrated_chunks") or 0)
    d_bit_exact = bool(td.get("bit_exact"))
    d_spd = float(td.get("ttft_speedup") or 0.0)
    d_spill_ms = float(td.get("l2_spill_ms") or 1e9)
    d_restore_ms = float(td.get("l2_restore_ms") or 1e9)

    gates = {
        "zero_request_errors": (
            (hi_ok / hi_tot) >= hg["test_a_high_min_ok_ratio"]
            and (lo_ok / lo_tot) >= hg["test_a_low_min_ok_ratio"]
            and (tb_ok / tb_tot) >= hg["test_b_total_min_ok_ratio"]
            and c_ok
        ),
        "priority_isolation_proven": (
            prot_ratio >= hg["test_a_min_ttft_protection_ratio"]
            and hi_max <= hg["test_a_high_ttft_max_ms"]
        ),
        "live_reprioritize_effective": (
            (tb_upd / tb_targets) >= hg["test_b_min_updated_ratio"]
            and tb_delta >= tb_upd
            and jump_ratio >= hg["test_b_min_queue_jump_ratio"]
        ),
        "hbm_pin_eviction_survival": (
            c_ret >= hg["test_c_min_cache_retention_ratio"]
            and c_spd >= hg["test_c_min_ttft_speedup"]
        ),
        "l2_ram_bit_exact_restore": (
            d_spill_ok
            and (not hg["test_d_require_unpinned"] or d_unpinned)
            and d_restore_ok
            and d_hyd >= hg["test_d_min_hydrated_chunks"]
            and (not hg["test_d_require_bit_exact"] or d_bit_exact)
            and d_spd >= hg["test_d_min_ttft_speedup"]
        ),
    }

    p_cfg = sc["priority_queue_isolation"]
    s_prio = round(
        higher_better(prot_ratio, p_cfg["ratio_floor"], p_cfg["ratio_target"], p_cfg["ratio_full_points"])
        + lower_better(hi_p50, p_cfg["p50_ideal_ms"], p_cfg["p50_ceil_ms"], p_cfg["p50_full_points"])
        + lower_better(hi_max, p_cfg["max_ideal_ms"], p_cfg["max_ceil_ms"], p_cfg["max_full_points"]),
        2,
    )

    r_cfg = sc["live_reprioritize"]
    s_reprio = round(
        round(r_cfg["hit_rate_points"] * clamp01(tb_upd / tb_targets), 2)
        + higher_better(jump_ratio, r_cfg["speedup_floor"], r_cfg["speedup_target"], r_cfg["speedup_full_points"])
        + lower_better(reprio_api_ms, r_cfg["api_ideal_ms"], r_cfg["api_ceil_ms"], r_cfg["api_latency_points"]),
        2,
    )

    c_cfg = sc["hbm_pin_protection"]
    s_pin = round(
        higher_better(c_ret, c_cfg["retention_floor"], c_cfg["retention_target"], c_cfg["retention_full_points"])
        + higher_better(c_spd, c_cfg["speedup_floor"], c_cfg["speedup_target"], c_cfg["speedup_full_points"]),
        2,
    )

    d_cfg = sc["l2_host_ram_spill_restore"]
    xfer_pts = round(
        0.5 * lower_better(d_spill_ms, d_cfg["spill_ideal_ms"], d_cfg["transfer_ceil_ms"], d_cfg["transfer_latency_points"])
        + 0.5 * lower_better(d_restore_ms, d_cfg["restore_ideal_ms"], d_cfg["transfer_ceil_ms"], d_cfg["transfer_latency_points"]),
        2,
    )
    hyd_pts = d_cfg["hydration_integrity_points"] if (d_spill_ok and d_unpinned and d_restore_ok and d_hyd > 0) else 0.0
    s_l2 = round(
        (d_cfg["bit_exact_points"] if d_bit_exact else 0.0)
        + hyd_pts
        + xfer_pts
        + higher_better(d_spd, d_cfg["speedup_floor"], d_cfg["speedup_target"], d_cfg["speedup_full_points"]),
        2,
    )

    ungated = round(s_prio + s_reprio + s_pin + s_l2, 2)
    all_pass = all(gates.values())
    final_score = ungated if all_pass else 0.0

    tiers = checks["tiers"]
    lossless = bool(meta.get("lossless_weights", False))
    if not all_pass or final_score < tiers["bronze"]["min_score"]:
        tier = "FAIL"
    elif final_score >= tiers["gold"]["min_score"] and (not tiers["gold"].get("require_lossless_weights") or lossless):
        tier = "GAAC-Gold"
    elif final_score >= tiers["silver"]["min_score"]:
        tier = "GAAC-Silver"
    else:
        tier = "GAAC-Bronze"

    return {
        "benchmark": checks["benchmark"],
        "track": checks["track"],
        "hard_gates": gates,
        "hard_gates_pass": all_pass,
        "subscores": {
            "priority_queue_isolation": s_prio,
            "live_reprioritize": s_reprio,
            "hbm_pin_protection": s_pin,
            "l2_host_ram_spill_restore": s_l2,
        },
        "ungated_score": ungated,
        "composite_score": final_score,
        "gaac_tier": tier,
        "key_metrics": {
            "priority_ttft_ratio": round(prot_ratio, 2),
            "reprioritize_jump_ratio": round(jump_ratio, 2),
            "hbm_pin_retention_pct": round(c_ret * 100.0, 2),
            "hbm_pin_speedup": round(c_spd, 2),
            "l2_bit_exact": d_bit_exact,
            "l2_speedup": round(d_spd, 2),
        },
    }


def score_track_b(data: dict[str, Any], checks: dict[str, Any]) -> dict[str, Any]:
    hg = checks["hard_gates"]
    sc = checks["scoring"]
    soak = data.get("soak") or {}
    meta = data.get("metadata") or {}

    dur = int(soak.get("duration_sec") or 0)
    oom_events = int(soak.get("oom_events") or 0)
    llm_hi = soak.get("llm_hi") or {}
    llm_lo = soak.get("llm_lo") or {}
    tts = soak.get("tts") or {}
    asr = soak.get("asr") or {}
    img = soak.get("image_diffusion") or {}
    vid = soak.get("video_dit") or {}
    agents = soak.get("coding_agents") or {}
    l2 = soak.get("under_load_l2_kv") or {}

    total_err = sum(int(x.get("err") or 0) for x in (llm_hi, llm_lo, tts, asr, img, vid))
    total_ok = sum(int(x.get("ok") or 0) for x in (llm_hi, llm_lo, tts, asr, img, vid))

    hi_ttft = llm_hi.get("ttft_ms") or {}
    lo_ttft = llm_lo.get("ttft_ms") or {}
    asr_lat = asr.get("total_ms") or {}
    tts_lat = tts.get("latency_ms") or {}

    hi_p50 = float(hi_ttft.get("p50") or 1e9)
    hi_p95 = float(hi_ttft.get("p95") or 1e9)
    lo_p50 = float(lo_ttft.get("p50") or 0.0)
    asr_p50 = float(asr_lat.get("p50") or 1e9)
    asr_p95 = float(asr_lat.get("p95") or 1e9)
    tts_p50 = float(tts_lat.get("p50") or 1e9)

    ag_pass = int(agents.get("passed") or 0)
    ag_tot = int(agents.get("total") or 0)
    ag_ratio = (ag_pass / ag_tot) if ag_tot > 0 else 0.0
    c4_wall = float(((agents.get("wave2_c4") or {}).get("total_wall_s")) or 1e9)

    l2_exact = bool(l2.get("bit_exact"))
    cap_mib = float(soak.get("device_hbm_capacity_mib") or 65536.0)
    peaks = [float(v) for v in (soak.get("hbm_peak_mib") or {}).values()]
    min_free_pct = round((1.0 - max(peaks) / cap_mib) * 100.0, 1) if peaks and cap_mib > 0 else 0.0

    gates = {
        "soak_duration_met": dur >= hg["min_duration_sec"],
        "all_five_models_active": (
            int(llm_hi.get("ok") or 0) >= hg["min_llm_hi_ok"]
            and int(llm_lo.get("ok") or 0) >= hg["min_llm_lo_ok"]
            and int(tts.get("ok") or 0) >= hg["min_tts_ok"]
            and int(asr.get("ok") or 0) >= hg["min_asr_ok"]
            and int(img.get("ok") or 0) >= hg["min_image_ok"]
            and int(vid.get("ok") or 0) >= hg["min_video_dit_ok"]
        ),
        "zero_oom_zero_errors": (total_err == 0 if hg["require_zero_errors"] else True) and (oom_events == 0 if hg["require_zero_oom"] else True),
        "priority_qos_maintained_under_soak": (
            (hi_p50 < lo_p50 if hg["require_hi_faster_than_lo_p50"] else True)
            and hi_p95 <= hg["max_llm_hi_ttft_p95_ms"]
        ),
        "voice_asr_realtime_sla": asr_p95 <= hg["max_asr_p95_ms"],
        "concurrent_agents_functional": ag_tot > 0 and ag_ratio >= hg["min_agent_pass_ratio"],
    }

    r_cfg = sc["sustained_reliability_and_throughput"]
    s_rel = round(
        (r_cfg["zero_error_points"] if (total_err == 0 and oom_events == 0) else 0.0)
        + round(r_cfg["throughput_points"] * clamp01(total_ok / r_cfg["target_total_requests_per_180s"]), 2),
        2,
    )

    v_cfg = sc["interactive_voice_loop_sla"]
    s_voice = round(
        lower_better(hi_p50, v_cfg["llm_hi_p50_ideal_ms"], v_cfg["llm_hi_p50_ceil_ms"], v_cfg["llm_hi_p50_points"])
        + lower_better(hi_p95, v_cfg["llm_hi_p95_ideal_ms"], v_cfg["llm_hi_p95_ceil_ms"], v_cfg["llm_hi_p95_points"])
        + lower_better(asr_p50, v_cfg["asr_p50_ideal_ms"], v_cfg["asr_p50_ceil_ms"], v_cfg["asr_p50_points"])
        + lower_better(asr_p95, v_cfg["asr_p95_ideal_ms"], v_cfg["asr_p95_ceil_ms"], v_cfg["asr_p95_points"])
        + lower_better(tts_p50, v_cfg["tts_p50_ideal_ms"], v_cfg["tts_p50_ceil_ms"], v_cfg["tts_p50_points"]),
        2,
    )

    d_cfg = sc["visual_diffusion_cohosting"]
    s_vis = round(
        round(d_cfg["image_points"] * clamp01(int(img.get("ok") or 0) / d_cfg["image_target_completions"]), 2)
        + round(d_cfg["video_dit_points"] * clamp01(int(vid.get("ok") or 0) / d_cfg["video_dit_target_completions"]), 2),
        2,
    )

    a_cfg = sc["concurrent_coding_agents"]
    s_ag = round(
        round(a_cfg["pass_rate_points"] * clamp01(ag_ratio), 2)
        + (lower_better(c4_wall, a_cfg["c4_wall_ideal_s"], a_cfg["c4_wall_ceil_s"], a_cfg["c4_wall_points"]) if ag_pass > 0 else 0.0),
        2,
    )

    l_cfg = sc["under_load_l2_kv_and_headroom"]
    s_l2h = round(
        (l_cfg["l2_bit_exact_points"] if l2_exact else 0.0)
        + round(l_cfg["hbm_headroom_points"] * clamp01(min_free_pct / l_cfg["min_free_hbm_pct_for_full"]), 2),
        2,
    )

    ungated = round(s_rel + s_voice + s_vis + s_ag + s_l2h, 2)
    all_pass = all(gates.values())
    final_score = ungated if all_pass else 0.0

    tiers = checks["tiers"]
    lossless = bool(meta.get("lossless_weights", False))
    if not all_pass or final_score < tiers["bronze"]["min_score"]:
        tier = "FAIL"
    elif (
        final_score >= tiers["gold"]["min_score"]
        and (not tiers["gold"].get("require_lossless_weights") or lossless)
        and (not tiers["gold"].get("require_full_agent_pass") or (ag_tot > 0 and ag_pass == ag_tot))
        and (not tiers["gold"].get("require_l2_bit_exact") or l2_exact)
    ):
        tier = "GAAC-Gold"
    elif final_score >= tiers["silver"]["min_score"]:
        tier = "GAAC-Silver"
    else:
        tier = "GAAC-Bronze"

    return {
        "benchmark": checks["benchmark"],
        "track": checks["track"],
        "hard_gates": gates,
        "hard_gates_pass": all_pass,
        "subscores": {
            "sustained_reliability_and_throughput": s_rel,
            "interactive_voice_loop_sla": s_voice,
            "visual_diffusion_cohosting": s_vis,
            "concurrent_coding_agents": s_ag,
            "under_load_l2_kv_and_headroom": s_l2h,
        },
        "ungated_score": ungated,
        "composite_score": final_score,
        "gaac_tier": tier,
        "key_metrics": {
            "total_multimodal_ok": total_ok,
            "total_errors": total_err,
            "oom_events": oom_events,
            "llm_hi_ttft_p50_ms": None if hi_p50 >= 1e8 else hi_p50,
            "llm_hi_ttft_p95_ms": None if hi_p95 >= 1e8 else hi_p95,
            "asr_p50_ms": None if asr_p50 >= 1e8 else asr_p50,
            "asr_p95_ms": None if asr_p95 >= 1e8 else asr_p95,
            "agents_passed": f"{ag_pass}/{ag_tot}",
            "under_load_l2_bit_exact": l2_exact,
            "min_free_hbm_pct": min_free_pct,
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Score a GAAC-Multimodal-OASP v1 run deterministically.")
    ap.add_argument("--report", type=Path, required=True, help="Raw telemetry JSON produced by run_oasp_soak.py")
    ap.add_argument("--checks", type=Path, required=True, help="Track checks.json")
    ap.add_argument("--out", type=Path, default=None, help="Optional output path for scored JSON")
    args = ap.parse_args()

    data = json.loads(args.report.read_text(encoding="utf-8"))
    checks = json.loads(args.checks.read_text(encoding="utf-8"))
    track = checks["track"]

    if track == "oasp-qos-core":
        result = score_track_a(data, checks)
    elif track == "multimodal-5model-soak":
        result = score_track_b(data, checks)
    else:
        raise SystemExit(f"Unsupported track: {track}")

    payload = json.dumps(result, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload, encoding="utf-8")
    print(payload, end="")
    return 0 if result["hard_gates_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
