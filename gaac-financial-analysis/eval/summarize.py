#!/usr/bin/env python3
"""Group completed trials within one pre-registered division and season."""

from __future__ import annotations

import argparse
import csv
import statistics
from pathlib import Path

from rules import (
    EDITION,
    FIXED_MODEL_SETTINGS,
    SETTINGS,
    TIERS,
    TRACKS,
    finite,
    read_json,
)

COLUMNS = (
    "edition",
    "division",
    "mode",
    "entry",
    "track",
    "instance",
    "run_id",
    "harness",
    "revision",
    *SETTINGS,
    "status",
    "hard_gates_pass",
    "l1_points",
    "l2_points",
    "l2_mean",
    "l2_spread",
    "material_omission",
    "score",
    "wall_secs",
    "llm_calls",
    "input_tokens",
    "cached_tokens",
    "output_tokens",
    "cost_board_usd",
    "actual_cost_usd",
    "judge_secs",
)


def standings(rows, instances):
    if len(set(instances)) != 3 or "practice" in instances:
        raise ValueError("Require three different private rounds")
    required = {(t, i) for t in TRACKS for i in instances}
    grouped, ids, divisions = {}, set(), set()
    fixed, registrations = set(), {}
    for r in rows:
        key = (r["track"], r["instance"])
        if (
            r["edition"] != EDITION
            or r["run_id"] in ids
            or key not in required
            or r["instance"] == "practice"
        ):
            raise ValueError("Unexpected edition, round, practice result or duplicate run ID")
        if r["mode"] not in ("fixed_model", "open_system"):
            raise ValueError("Unknown comparison mode")
        divisions.add((r["division"], r["mode"]))
        if len(divisions) > 1:
            raise ValueError("Do not compare across divisions or competition modes")
        resources = tuple(r[k] for k in FIXED_MODEL_SETTINGS) + (tuple(sorted(r["families"])),)
        # The runner enforces shared permissions. Each entry chooses its own toolchain.
        profile = (r["harness"], r["revision"], r["tools"], resources)
        if registrations.setdefault(r["entry"], profile) != profile:
            raise ValueError(f"Entrant configuration changed for {r['entry']}")
        if r["mode"] == "fixed_model":
            fixed.add(resources)
            if len(fixed) > 1:
                raise ValueError("Different models or resources in a fixed-model division")
        ids.add(r["run_id"])
        trials = grouped.setdefault(r["entry"], {})
        if r["status"] == "infra":
            continue  # Retain in CSV. Only this status permits a replacement for the same slot.
        if key in trials:
            raise ValueError(f"Multiple competitive attempts for {r['entry']} / {key}")
        trials[key] = r

    table = []
    for entry, trials in grouped.items():
        outcomes = list(trials.values())
        if any(r["status"] == "disqualified" for r in outcomes):
            table.append((entry, "DQ", None))
            continue
        if set(trials) != required or any(r["status"].startswith("pending") for r in outcomes):
            table.append((entry, "PENDING", None))
            continue
        if any(r["status"] not in {"fail", "timeout", "agent_error", "scored"} for r in outcomes):
            raise ValueError("Unknown trial status")
        for r in outcomes:
            if not finite(r["score"]) or not 0 <= r["score"] <= 100:
                raise ValueError("Score outside [0,100]")
            if r["status"] == "scored" and not (
                r["hard_gates_pass"]
                and 0 <= r["l1_points"] <= 75
                and 0 <= r["l2_points"] <= 25
                and r["score"] == r["l1_points"] + r["l2_points"]
            ):
                raise ValueError("Inconsistent scored trial")
            if r["status"] != "scored" and r["score"] != 0:
                raise ValueError("Failed trial with nonzero score")
        quality = statistics.mean(r["score"] for r in outcomes)
        lower = min(r["score"] for r in outcomes)
        min_l2 = min(r.get("l2_points", 0) for r in outcomes)
        tier = "FAIL"
        if all(r["status"] == "scored" and r["hard_gates_pass"] for r in outcomes):
            for name, mean_min, case_min, review_min in TIERS:
                if name == "GAAC-Gold" and any(r["material_omission"] for r in outcomes):
                    continue
                if quality >= mean_min and lower >= case_min and min_l2 >= review_min:
                    tier = name
                    break
        table.append((entry, tier, (quality, lower, min_l2)))
    return sorted(
        table, key=lambda row: (row[1] not in {"PENDING", "DQ", "FAIL"}, row[2] or (-1,)), reverse=True
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs", nargs="+", type=Path, help="organizer records from score_subjective.py")
    p.add_argument("--instances", nargs=3, required=True, help="three precommitted private IDs")
    p.add_argument("--csv", type=Path, help="write per-trial archive, including failed/infra rows")
    args = p.parse_args()
    try:
        rows = [read_json(file) for file in args.runs]
        table = standings(rows, args.instances)
    except (ValueError, TypeError, KeyError, OSError) as exc:
        p.error(str(exc))
    if args.csv:
        with args.csv.open("x", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=COLUMNS, extrasaction="ignore", lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    print("| Rank | Entry | Mean | Worst | Min L2 | Tier |")
    print("|---:|---|---:|---:|---:|---|")
    previous, rank = None, 0
    for n, (entry, tier, values) in enumerate(table, 1):
        eligible = tier.startswith("GAAC-")
        if eligible and values != previous:
            rank, previous = n, values
        nums = " | ".join(f"{x:.2f}" for x in values) if values else "— | — | —"
        print(f"| {rank if eligible else '—'} | {entry} | {nums} | {tier} |")


if __name__ == "__main__":
    main()
