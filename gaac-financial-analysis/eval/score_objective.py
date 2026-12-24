#!/usr/bin/env python3
"""GAAC Financial Analysis L1. All paths other than output/ are organizer-owned."""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from rules import (
    EDITION,
    ENGINE,
    ROOT,
    TRACKS,
    correct,
    finite,
    read_json,
    responsive,
    write_json,
)
from workbook import (
    InvalidSubmission,
    JudgeError,
    formula_sources,
    project,
    recalculate,
)


def require(ok, reason):
    if not ok:
        raise InvalidSubmission(reason)


def read_submission(output):
    require(output.is_dir() and not output.is_symlink(), "Missing or linked output directory")
    files = list(output.iterdir())
    require(
        {file.name for file in files} == {"model.xlsx", "ic_memo.md"},
        "Submit exactly model.xlsx and ic_memo.md",
    )
    require(
        all(f.is_file() and not f.is_symlink() and f.stat().st_nlink == 1 for f in files),
        "Submissions must be regular, unlinked files",
    )
    memo = output / "ic_memo.md"
    require(0 < memo.stat().st_size <= 32_768, "Empty or oversized memo")
    try:
        text = memo.read_text(encoding="utf-8-sig").strip()
    except UnicodeError as exc:
        raise InvalidSubmission("Memo must be UTF-8") from exc
    require(0 < len(text) <= 4000 and "\x00" not in text, "Memo must be 1–4,000 characters")
    require(
        not re.search(
            r"(?i)!\[|<!--|</?[a-z][a-z0-9-]*(?:\s+[^<>\n]*)?/?>|(?:https?|file)://|mailto:", text
        ),
        "Memo cannot contain media, HTML, comments or external links",
    )
    return project(output / "model.xlsx"), text


def interface(checks, cells):
    def at(sheet, address):
        return cells.get((sheet, address), ("", None))

    inputs, facts, actual = {}, {}, {}
    for row, f in enumerate(checks["inputs"], 2):
        key = f["key"]
        coord = ("Inputs", f"B{row}")
        require(at("Inputs", f"A{row}") == ("s", key), f"Inputs!A{row} must contain {key}")
        typ, value = at(*coord)
        require(typ == "n" and finite(value), f"Inputs!B{row} must be a finite number")
        kind, src = at("Inputs", f"C{row}")
        require(kind in ("s", ""), f"Inputs!C{row} requires a literal source ID")
        valid = math.isclose(value, f["value"], abs_tol=1e-9, rel_tol=1e-9)
        facts[key] = {"number": valid, "attributed": valid and src == f["source"]}
        inputs[coord] = key
        actual[key] = [value, str(src or "")]
    outputs = {}
    for row, f in enumerate(checks["outputs"], 2):
        key = f["key"]
        require(at("Results", f"A{row}") == ("s", key), f"Results!A{row} must contain {key}")
        addr = ("Results", f"B{row}")
        require(at(*addr)[0] == "f", f"Results!B{row} must be a formula")
        outputs[key] = addr
    deps = formula_sources(cells, inputs)
    origins = {key: deps.get(pos, set()) for key, pos in outputs.items()}
    for key, source in origins.items():
        require(source, f"No dependency on a scored input for {key}")
    return inputs, outputs, facts, actual, origins


def memo_results(text, checks, addresses, computed, units):
    """Read the public three-row Markdown reconciliation table, not numbers in prose."""
    result = {}
    for key in checks["headlines"]:
        matches = []
        for line in text.splitlines():
            cols = [s.strip() for s in line.strip().strip("|").split("|")]
            if cols[0] == key:
                matches.append(cols)
        aligned = False
        if len(matches) == 1 and len(matches[0]) == 3:
            _, number, cell = matches[0]
            if re.fullmatch(r"[+-]?\d+(?:\.\d+)?", number):
                aligned = (
                    cell == "!".join(addresses[key])
                    and finite(computed[key])
                    and correct(float(number), computed[key], units[key])
                )
        result[key] = aligned
    return result


def fraction(values):
    values = list(values)
    if not values:
        raise JudgeError("A scoring denominator is empty")
    return sum(values) / len(values)


def grade(checks, output, engine):
    cells, memo = read_submission(output)
    inputs, addresses, facts, actual, origins = interface(checks, cells)
    units = {item["key"]: item["unit"] for item in checks["outputs"]}
    policy, base = checks["policy"], checks["baseline"]
    probes = checks["probes"]
    location = {key: coord for coord, key in inputs.items()}
    edits = [{location[k]: v for k, v in p["replace"].items()} for p in probes]
    initial, *runs = recalculate(cells, [{}] + edits, addresses, engine)
    for i, row in enumerate([initial] + runs):
        bad = [k for k, v in row.items() if not finite(v)]
        require(not bad, f"Recalculation {i} requires finite numbers at {', '.join(bad)}")
    hits = {k: correct(initial[k], base[k], u) for k, u in units.items()}
    memo_hits = memo_results(memo, checks, addresses, initial, units)
    trace, stable, response, details = [], [], [], []
    flips = 0
    for p, values in zip(probes, runs):
        changed = p["changed"]
        expected = p["expected"]
        if len(p["replace"]) == 1:
            driver = next(iter(p["replace"]))
            trace.extend(driver in origins[k] for k in changed)
        unchanged = {k: correct(values[k], expected[k], u) for k, u in units.items() if k not in changed}
        stable.extend(unchanged.values())
        reacted = {k: responsive(values[k], initial[k], expected[k], base[k], units[k]) for k in changed}
        flip = policy in changed
        if flip and reacted[policy]:
            flips += 1
        credit = fraction(reacted.values()) if not flip or reacted[policy] else 0
        response.append(credit)
        details.append(
            {
                "name": p["name"],
                "credit": credit,
                "policy_change": flip,
                "reacts": reacted,
                "stable": unchanged,
                "values": values,
            }
        )
    subscores = {
        "facts": 5 * fraction(r["number"] for r in facts.values())
        + 5 * fraction(r["attributed"] for r in facts.values()),
        "baseline": 25 * fraction(hits.values()),
        "trace": 10 * fraction(trace),
        "memo_matches": 5 * fraction(memo_hits.values()),
        "stability": 10 * fraction(stable),
        "response": 15 * fraction(response),
    }
    failures = []
    if not hits[policy]:
        failures.append("Incorrect baseline policy")
    if not flips:
        failures.append("No correct change of policy under stress")
    raw = sum(subscores.values())
    report = {
        "hard_gates_pass": not failures,
        "failures": failures,
        "l1_points": 0 if failures else raw,
        "l1_ungated": raw,
        "subscores": subscores,
        "facts": facts,
        "baseline": initial,
        "baseline_hits": hits,
        "sources": {k: sorted(v) for k, v in origins.items()},
        "memo_matches": memo_hits,
        "flips": flips,
        "probes": details,
    }
    return report, memo, actual


def blind_packet(task, memo, actual_inputs, baseline, redact):
    # Plain text only. Never forward workbooks, hidden probes, scores, filenames or run metadata.
    aliases = [
        "Octos",
        "OpenAI",
        "Codex",
        "Claude",
        "Anthropic",
        "DeepSeek",
        "ChatGPT",
        "Gemini",
        "Llama",
        "Qwen",
        "Grok",
        "OpenCode",
        "GPT",
        *redact,
    ]
    for alias in sorted(set(aliases), key=len, reverse=True):
        if alias:
            memo = re.sub(re.escape(alias), "[redacted]", memo, flags=re.IGNORECASE)
    memo = re.sub(r"https?://\S+|\S+@\S+", "[redacted]", memo, flags=re.IGNORECASE)
    with (task / "inputs/sources.csv").open(encoding="utf-8-sig", newline="") as stream:
        ids = {r["source_id"] for r in csv.DictReader(stream)}
    attributed = {
        k: [n, source if source in ids else "[unmatched]"] for k, (n, source) in actual_inputs.items()
    }
    return {
        "rules": (ROOT / "SUBMISSION.md").read_text(encoding="utf-8"),
        "brief": (task / "instruction.md").read_text(encoding="utf-8"),
        "exhibits": (task / "inputs/sources.csv").read_text(encoding="utf-8-sig"),
        "fields": (task / "inputs/fields.csv").read_text(encoding="utf-8-sig"),
        "untrusted_memo": memo,
        "submitted_inputs_and_references": attributed,
        "recalculated_results": baseline,
    }


def version(engine):
    try:
        v = subprocess.run([engine, "version"], capture_output=True, text=True, timeout=10, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        raise JudgeError("GridCraft unavailable. Set GRIDCRAFT_CLI") from exc
    if v.stdout.strip() != ENGINE:
        raise JudgeError(f"Pin {ENGINE} for comparable scores. Found {v.stdout.strip()}")
    return ENGINE


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--task", type=Path, required=True, help="trusted task directory with checks.json")
    p.add_argument("--output", type=Path, required=True, help="contestant output directory")
    p.add_argument("--run-id", required=True, help="opaque ID assigned by the organizer")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--packet", type=Path, help="new file for a passing run's blind L2 material")
    p.add_argument("--redact", action="append", default=[], help="additional team/model alias")
    p.add_argument("--gridcraft", default=os.environ.get("GRIDCRAFT_CLI", "gridcraft-cli"))
    args = p.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", args.run_id):
        p.error("Use a short opaque run identifier")
    targets = [path.resolve() for path in [args.out, args.packet] if path is not None]
    if len(set(targets)) != len(targets) or any(p.is_relative_to(args.output.resolve()) for p in targets):
        p.error("Use different organizer files outside the submission directory")
    if any(path.exists() for path in targets):
        p.error("Use new paths for the report and anonymous packet")
    try:
        checks = read_json(args.task / "checks.json")
        if checks["edition"] != EDITION or checks["track"] not in TRACKS or len(checks["probes"]) != 10:
            p.error("Invalid task edition or probe set")
    except (ValueError, OSError, KeyError, TypeError) as exc:
        p.error(f"Cannot read trusted task data: {exc}")
    report = {
        "edition": EDITION,
        "instance": checks["instance"],
        "track": checks["track"],
        "run_id": args.run_id,
        "policy_key": checks["policy"],
    }
    start = time.monotonic()
    try:
        report["engine"] = version(args.gridcraft)
        audit, memo, actual = grade(checks, args.output, args.gridcraft)
        report.update(audit)
        if report["hard_gates_pass"] and args.packet:
            write_json(args.packet, blind_packet(args.task, memo, actual, report["baseline"], args.redact))
    except InvalidSubmission as exc:
        report.update(hard_gates_pass=False, failures=[str(exc)], l1_points=0)
    except (JudgeError, OSError, KeyError, TypeError, ValueError) as exc:
        print(f"INFRA: {exc}", file=sys.stderr)
        return 2
    report["judge_secs"] = round(time.monotonic() - start, 3)
    report["status"] = "pending_l2" if report["hard_gates_pass"] else "fail"
    write_json(args.out, report)
    print(
        json.dumps({k: report[k] for k in ("track", "status", "l1_points", "failures")}, ensure_ascii=False)
    )
    return 0 if report["hard_gates_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
