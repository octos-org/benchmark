#!/usr/bin/env python3
"""Combine organizer telemetry and independent, offline blind reviews. No API credentials needed."""

from __future__ import annotations

import argparse
import re
import statistics
import sys
from pathlib import Path

from rules import (
    EDITION,
    ENGINE,
    LIMIT,
    RUBRIC,
    SETTINGS,
    TRACKS,
    board_cost,
    finite,
    read_json,
    write_json,
)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def valid_id(value):
    return isinstance(value, str) and re.fullmatch("[a-z0-9][a-z0-9_-]{0,63}", value)


def panel(reviews, excluded):
    require(isinstance(reviews, list) and len(reviews) in (2, 3), "Need two or three reviews")
    totals = []
    used = set(excluded)
    judges = set()
    labels = []
    unresolved = []
    for r in reviews:
        family = r["family"]
        require(valid_id(family) and family not in used, "Overlapping or invalid judge family")
        used.add(family)
        require(finite(r["temperature"]) and r["temperature"] == 0, "Use temperature zero")
        require(isinstance(r["judge"], str) and r["judge"].strip(), "Missing judge revision")
        revision = r["judge"].strip().casefold()
        require(revision not in judges, "Same judge revision used twice")
        judges.add(revision)
        require(r["position"] in ("follow", "override", "unclear"), "Invalid position")
        require(type(r["material_omission"]) is bool, "Missing omission flag")
        scores, notes = r["scores"], r["notes"]
        require(scores.keys() == notes.keys() == RUBRIC.keys(), "Wrong review dimensions")
        for key, maximum in RUBRIC.items():
            require(
                type(scores[key]) is int and 0 <= scores[key] <= maximum,
                f"{key} must be a whole number in [0,{maximum}]",
            )
            require(isinstance(notes[key], str) and notes[key].strip(), f"Missing basis for {key}")
        labels.append(r["position"])
        unresolved.append(r["material_omission"])
        totals.append(sum(scores.values()))
    conflict = abs(totals[0] - totals[1]) > 6 or labels[0] != labels[1] or unresolved[0] != unresolved[1]
    if conflict and len(reviews) < 3:
        return None
    require(conflict or len(reviews) == 2, "Do not select a third review without a dispute")
    value = statistics.median(totals) if conflict else statistics.mean(totals)
    return {
        "l2_points": value,
        "l2_mean": statistics.mean(totals),
        "l2_spread": max(totals) - min(totals),
        "judge_totals": totals,
        "third_required": conflict,
        "material_omission": sum(unresolved) > len(totals) / 2,
    }


def combine(l1, run, ballots=None):
    require(run["track"] in TRACKS and valid_id(run["instance"]), "Invalid case or instance")
    require(re.fullmatch("[a-zA-Z0-9_.-]{1,80}", run["run_id"]), "Invalid run ID")
    require(run["mode"] in {"fixed_model", "open_system"}, "Invalid comparison mode")
    if l1 is not None:
        require(l1["edition"] == EDITION and l1["engine"] == ENGINE, "Mismatched edition or engine")
        for key in ("run_id", "track", "instance"):
            require(run[key] == l1[key], f"Mismatched {key}")
    families = run["families"]
    require(
        isinstance(families, list)
        and families
        and all(map(valid_id, families))
        and len(set(families)) == len(families),
        "Invalid entrant families",
    )
    for key in ("context_tokens", "concurrency"):
        require(type(run[key]) is int and run[key] > 0, f"Invalid {key}")
    for key in (
        "entry",
        "revision",
        "model",
        "harness",
        "endpoint_class",
        "division",
        "hardware",
        "effort",
        "tools",
    ):
        require(isinstance(run[key], str) and run[key].strip(), f"Missing {key}")
        require(run[key].strip()[0] not in "=+-@" and run[key].isprintable(), f"Unsafe CSV label {key}")
    require(valid_id(run["entry"]) and valid_id(run["division"]), "Use canonical entry/division IDs")
    require(
        run["status"] in ("ok", "timeout", "agent_error", "disqualified", "infra"),
        "Unknown organizer status",
    )
    incident = run["status"] == "infra"
    if run["wall_secs"] is not None or not incident:
        require(finite(run["wall_secs"]) and run["wall_secs"] >= 0, "Invalid time")
    if run["llm_calls"] is not None or not incident:
        require(type(run["llm_calls"]) is int and run["llm_calls"] >= 0, "Invalid calls")
    usage = (run["input_tokens"], run["cached_tokens"], run["output_tokens"])
    cost = None if incident and all(v is None for v in usage) else board_cost(*usage)
    actual = run.get("actual_cost_usd")
    require(actual is None or finite(actual) and actual >= 0, "Invalid actual cost")
    record = {
        k: run[k]
        for k in (
            "entry",
            "division",
            "mode",
            "harness",
            "revision",
            "families",
            *SETTINGS,
            "track",
            "instance",
            "run_id",
            "wall_secs",
            "llm_calls",
            "input_tokens",
            "cached_tokens",
            "output_tokens",
        )
    }
    record.update(
        edition=EDITION,
        cost_board_usd=cost,
        actual_cost_usd=actual,
        judge_secs=l1["judge_secs"] if l1 else None,
        status=run["status"],
        l1_points=l1["l1_points"] if l1 else None,
        hard_gates_pass=l1["hard_gates_pass"] if l1 else None,
    )
    if incident:
        return record
    if run["wall_secs"] > LIMIT and run["status"] == "ok":
        record["status"] = "timeout"
    require(l1 is not None or record["status"] != "ok", "A completed submission requires L1")
    if record["status"] != "ok" or not record["hard_gates_pass"]:
        if record["status"] == "ok":
            record["status"] = "fail"
        record["score"] = 0
        return record
    require(run["llm_calls"] > 0 and run["wall_secs"] > 0, "Missing model or time telemetry")
    require(finite(record["l1_points"]) and 0 <= record["l1_points"] <= 75, "Invalid L1 points")
    if ballots is None:
        record["status"] = "pending_l2"
        return record
    require(ballots["run_id"] == run["run_id"], "Reviews for a different run")
    aggregate = panel(ballots["reviews"], families)
    if aggregate is None:
        record["status"] = "pending_third"
        return record
    record.update(aggregate, score=record["l1_points"] + aggregate["l2_points"], status="scored")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--l1", type=Path, help="required for completed submissions")
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--reviews", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Use a new output path")
    try:
        result = combine(
            read_json(args.l1) if args.l1 else None,
            read_json(args.run),
            read_json(args.reviews) if args.reviews else None,
        )
    except (ValueError, TypeError, KeyError, AttributeError, OSError) as exc:
        parser.error(str(exc))
    write_json(args.out, result)
    print(result["run_id"], result["status"], result.get("score", "unranked"))


if __name__ == "__main__":
    sys.exit(main())
