#!/usr/bin/env python3
"""Summarize GAAC-Multimodal-OASP v1 results/trials.csv (or rebuild it from archived raw JSONs)."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from score_objective import score_track_a, score_track_b


CSV_COLUMNS = [
    "benchmark",
    "track",
    "run_id",
    "date",
    "stack",
    "stack_rev",
    "hardware_topology",
    "precision_class",
    "coding_agent",
    "hard_gates_pass",
    "composite_score",
    "ungated_score",
    "gaac_tier",
    "headline_metric_1",
    "headline_metric_2",
    "headline_metric_3",
    "notes",
]


def rebuild_csv(root: Path, csv_path: Path) -> list[dict[str, Any]]:
    results_dir = root / "results"
    checks_map = {
        "oasp-qos-core": json.loads((root / "tasks/oasp-qos-core/checks.json").read_text(encoding="utf-8")),
        "multimodal-5model-soak": json.loads((root / "tasks/multimodal-5model-soak/checks.json").read_text(encoding="utf-8")),
    }
    rows: list[dict[str, Any]] = []
    for p in sorted(results_dir.glob("*.json")):
        raw = json.loads(p.read_text(encoding="utf-8"))
        track = raw["track"]
        meta = raw.get("metadata") or {}
        scored = score_track_a(raw, checks_map[track]) if track == "oasp-qos-core" else score_track_b(raw, checks_map[track])
        km = scored["key_metrics"]
        if track == "oasp-qos-core":
            m1 = f"Prio {km['priority_ttft_ratio']:.2f}x"
            m2 = f"Reprio {km['reprioritize_jump_ratio']:.2f}x · Pin {km['hbm_pin_retention_pct']:.1f}%"
            m3 = f"L2 bit_exact={km['l2_bit_exact']} ({km['l2_speedup']:.2f}x)"
        else:
            m1 = f"{km['total_multimodal_ok']} ok / {km['total_errors']} err (OOM={km['oom_events']})"
            hi_p50 = km["llm_hi_ttft_p50_ms"]
            asr_p50 = km["asr_p50_ms"]
            m2 = f"Hi-LLM {hi_p50}ms · ASR {asr_p50}ms" if hi_p50 is not None else "OOM before steady soak"
            m3 = f"Agents {km['agents_passed']} · L2={km['under_load_l2_bit_exact']}"

        rows.append(
            {
                "benchmark": raw.get("benchmark", "gaac-multimodal-oasp-v1"),
                "track": track,
                "run_id": meta.get("run_id", p.stem),
                "date": str(raw.get("timestamp", ""))[:10],
                "stack": meta.get("stack", "unknown"),
                "stack_rev": meta.get("stack_rev", ""),
                "hardware_topology": meta.get("hardware_topology", ""),
                "precision_class": "lossless_frontier_llm" if meta.get("lossless_weights") else "quantized_llm",
                "coding_agent": meta.get("coding_agent", "—"),
                "hard_gates_pass": str(scored["hard_gates_pass"]).lower(),
                "composite_score": f"{scored['composite_score']:.2f}",
                "ungated_score": f"{scored['ungated_score']:.2f}",
                "gaac_tier": scored["gaac_tier"],
                "headline_metric_1": m1,
                "headline_metric_2": m2,
                "headline_metric_3": m3,
                "notes": meta.get("notes", ""),
            }
        )

    rows.sort(key=lambda r: (r["track"], -float(r["composite_score"]), r["run_id"]))
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return rows


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser(description="Summarize GAAC-Multimodal-OASP v1 trials.")
    ap.add_argument("--csv", type=Path, default=root / "results/trials.csv")
    ap.add_argument("--rebuild-csv", action="store_true", help="Re-score archived results/*.json and rewrite trials.csv")
    args = ap.parse_args()

    if args.rebuild_csv or not args.csv.exists():
        rows = rebuild_csv(root, args.csv)
    else:
        rows = list(csv.DictReader(args.csv.open(encoding="utf-8")))

    print(
        "| Track | Run ID | Stack | Hardware Topology | Precision | Coding Agent | Hard Gates | Score | Tier | Headline Metrics |"
    )
    print("|---|---|---|---|---|---|:---:|---:|:---:|---|")
    for r in rows:
        metrics = f"{r['headline_metric_1']}; {r['headline_metric_2']}; {r['headline_metric_3']}"
        gates = "PASS" if r["hard_gates_pass"].lower() == "true" else "FAIL"
        print(
            f"| `{r['track']}` | `{r['run_id']}` | {r['stack']} | {r['hardware_topology']} "
            f"| `{r['precision_class']}` | {r['coding_agent']} | **{gates}** "
            f"| **{r['composite_score']}** | **{r['gaac_tier']}** | {metrics} |"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
