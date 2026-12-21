#!/usr/bin/env python3
"""Summarize GAAC-PPTX-Editable trials.csv into a Markdown leaderboard & Pareto table.

Uses the exact same Harness Leaderboard pricing table as octos-org/benchmark:
  - DeepSeek V4.1 Flash board rates: $0.20/M uncached input, $0.006/M cached input, $0.60/M output
  - DeepSeek official off-peak rates: $0.15/M uncached input, $0.003/M cached input, $0.60/M output
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


def board_cost_usd(uncached_in: int, cached_in: int, out_tok: int) -> float:
    return (uncached_in * 0.20 + cached_in * 0.006 + out_tok * 0.60) / 1_000_000.0


def main() -> int:
    ap = argparse.ArgumentParser(description="Summarize GAAC-PPTX trials.csv")
    ap.add_argument(
        "--csv",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "results/trials.csv",
    )
    args = ap.parse_args()
    rows = list(csv.DictReader(args.csv.open(encoding="utf-8")))

    print("| Track | Harness / Mode | Model | Endpoint | Slides | Hard Gates | L1 Obj | L2 Visual | Composite | Copy % | Wall (m) | Calls/Slide | Out Tok/Slide | Cost (Board $) | Tier |")
    print("|---|---|---|---|---:|:---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|")
    for r in rows:
        n = max(1, int(r["total_slides"]))
        wall_m = float(r["wall_secs"]) / 60.0
        calls_s = float(r["llm_calls"]) / n
        out_s = float(r["output_tokens"]) / n / 1000.0
        in_u = int(r["input_tokens"])
        in_c = int(r["cached_tokens"])
        out_t = int(r["output_tokens"])
        cost = float(r["cost_board_usd"]) if r.get("cost_board_usd") else board_cost_usd(in_u, in_c, out_t)
        print(
            f"| {r['track']} | {r['harness']} ({r['mode']}) | {r['model']} | {r['endpoint_class']} "
            f"| {r['passed_slides']}/{r['total_slides']} | {r['hard_gates_pass']} "
            f"| {r['l1_objective']} | {r['l2_visual_mean']} | **{r['composite_score']}** "
            f"| {r['copy_recall_pct']}% | {wall_m:.2f} | {calls_s:.2f} | {out_s:.1f}K | ${cost:.3f} | **{r['gaac_tier']}** |"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
