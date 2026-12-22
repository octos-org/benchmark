#!/usr/bin/env python3
"""Summarize GAAC-DeepResearch trials.csv into a Markdown leaderboard & Pareto table.

Uses the exact same Harness Leaderboard pricing table as octos-org/benchmark:
  - DeepSeek V4.1 Flash board rates: $0.20/M uncached input, $0.006/M cached input, $0.60/M output
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


def board_cost_usd(uncached_in: int, cached_in: int, out_tok: int) -> float:
    return (uncached_in * 0.20 + cached_in * 0.006 + out_tok * 0.60) / 1_000_000.0


def main() -> int:
    ap = argparse.ArgumentParser(description="Summarize GAAC-DeepResearch trials.csv")
    ap.add_argument(
        "--csv",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "results/trials.csv",
    )
    args = ap.parse_args()
    rows = list(csv.DictReader(args.csv.open(encoding="utf-8")))

    print(
        "| Track | Contestant Agent / Mode | Model | Search Backend | Hard Gates | L1 Obj | Anchor % | Inline `[N]` | PDFs | SVG Ov | L2 Blind | Composite | Wall (m) | Calls | Cost (Board $) | Tier |"
    )
    print(
        "|---|---|---|---|:---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|"
    )
    for r in rows:
        wall_m = float(r["wall_secs"]) / 60.0
        in_u = int(r["input_tokens"])
        in_c = int(r["cached_tokens"])
        out_t = int(r["output_tokens"])
        cost = (
            float(r["cost_board_usd"])
            if r.get("cost_board_usd")
            else board_cost_usd(in_u, in_c, out_t)
        )
        if r.get("l2_subjective_mean"):
            spread = r.get("l2_judge_spread", "")
            l2 = f"{r['l2_subjective_mean']} *(Δ{spread})*" if spread else r["l2_subjective_mean"]
        elif r.get("hard_gates_pass", "").lower() == "false":
            l2 = "—"
        else:
            l2 = "pending"
        comp = f"**{r['composite_score']}**" if r.get("composite_score") else "—"
        print(
            f"| `{r['track']}` | {r['harness']} ({r['mode']}) | {r['model']} | {r['search_backend']} "
            f"| {r['hard_gates_pass']} | **{r['l1_objective']}** | {r['anchor_recall_pct']}% "
            f"| {r['inline_citations_total']} | {r['pdf_urls_cited']} | {r['svg_overflow_count']} "
            f"| {l2} | {comp} | {wall_m:.1f} | {r['llm_calls']} | ${cost:.3f} | **{r['gaac_tier']}** |"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
