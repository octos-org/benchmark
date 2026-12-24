#!/usr/bin/env python3
"""Compile organizer-owned financial cases into contestant inputs and private checks."""

from __future__ import annotations

import argparse
import csv
import random
import re
import shutil
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from rules import (
    EDITION,
    LIMIT,
    ROOT,
    TRACKS,
    UNITS,
    correct,
    finite,
    read_json,
    write_json,
)


def case_for(track):
    if track == TRACKS[0]:
        from cases import acquisition as case
    elif track == TRACKS[1]:
        from cases import valuation as case
    else:
        raise ValueError(f"Unknown track {track}")
    return case


def ensure(condition, message):
    if not condition:
        raise ValueError(message)


def build(track, instance, overrides=None):
    case = case_for(track)
    facts = [list(record) for record in case.FACTS]
    decoys, shocks = case.DISTRACTORS, case.SHOCKS
    if overrides is not None:
        # A private season replaces raw exhibits and numerical keys together.
        changes = overrides["replace"]
        ensure(changes and set(changes) <= {r[0] for r in facts}, "Bad replacement keys")
        for row in facts:
            if row[0] in changes:
                row[1], row[6] = changes[row[0]]
        shocks = overrides["shocks"]
        decoys = overrides.get("distractors", decoys)
    inputs = {key: val for key, val, *_ in facts}
    source_ids = [r[2] for r in facts] + [r[0] for r in decoys]
    ensure(len(set(source_ids)) == len(source_ids), "Duplicate source ID")
    ensure(len(inputs) == len(facts) and all(map(finite, inputs.values())), "Invalid input facts")
    units = {k: unit for k, unit, _ in case.OUTPUTS}
    ensure(len(units) == len(case.OUTPUTS) and set(units.values()) <= UNITS.keys(), "Bad metric")
    ensure(
        all(re.fullmatch("[a-zA-Z][a-zA-Z0-9_]*", k) for k in inputs.keys() | units.keys()),
        "Use ASCII identifiers",
    )
    ensure(
        len(case.HEADLINES) == len(set(case.HEADLINES)) == 3
        and case.POLICY in case.HEADLINES
        and units[case.POLICY] == "code"
        and set(case.HEADLINES) <= units.keys(),
        "Bad headlines",
    )
    ensure(len(shocks) == 10 and len({name for name, _ in shocks}) == 10, "Need 10 unique probes")
    ensure(len({tuple(sorted(changes.items())) for _, changes in shocks}) == 10, "Repeated probe")

    def calculate(values):
        result = case.solve(dict(values))
        ensure(units.keys() == result.keys(), "Reference must cover every result")
        for k, unit in units.items():
            ensure(finite(result[k]), f"{k} not finite")
            if unit == "code":
                ensure(result[k] == int(result[k]), f"{k} must be discrete")
            if unit == "balance":
                ensure(abs(result[k]) <= 1e-7, f"{k} fails to reconcile")
        return result

    baseline = calculate(inputs)
    probes = []
    for i, (name, edits) in enumerate(shocks):
        ensure((len(edits) == 1 if i < 8 else len(edits) >= 2), "Use 8 single and 2 joint probes")
        ensure(all(k in inputs and finite(v) and v != inputs[k] for k, v in edits.items()), name)
        expected = calculate({**inputs, **edits})
        changed = [k for k in units if not correct(expected[k], baseline[k], units[k])]
        ensure(changed, f"No detectable effect for {name}")
        probes.append({"name": name, "replace": edits, "expected": expected, "changed": changed})
    ensure(sum(case.POLICY in p["changed"] for p in probes) >= 2, "Need two policy changes")
    ensure(any(len(p["changed"]) < len(units) for p in probes), "Need stable results for scoring")
    checks = {
        "edition": EDITION,
        "track": track,
        "instance": instance,
        "time_limit_sec": LIMIT,
        "inputs": [{"key": r[0], "value": r[1], "source": r[2]} for r in facts],
        "outputs": [{"key": k, "unit": u} for k, u, _ in case.OUTPUTS],
        "headlines": case.HEADLINES,
        "policy": case.POLICY,
        "baseline": baseline,
        "probes": probes,
    }
    fields = [("Inputs", i, row[0], row[3], row[4]) for i, row in enumerate(facts, 2)]
    fields += [("Results", i, k, unit, desc) for i, (k, unit, desc) in enumerate(case.OUTPUTS, 2)]
    exhibits = [(r[2], r[5], r[6]) for r in facts] + list(decoys)
    random.Random(413).shuffle(exhibits)
    return checks, fields, exhibits


def template(path, fields):
    wb = Workbook()
    wb.remove(wb.active)
    for name in ("Inputs", "Results"):
        ws = wb.create_sheet(name)
        ws.freeze_panes = "B2"
        ws.sheet_view.showGridLines = False
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.print_title_rows = "1:1"
        ws.sheet_properties.tabColor = "147665" if name == "Inputs" else "193450"
        for letter, width in zip("ABCDE", (33, 20, 21, 23, 68)):
            ws.column_dimensions[letter].width = width
        ws.append(
            [
                "Field ID",
                "Input · 数值" if name == "Inputs" else "Formula · 公式",
                "Source ID · 出处" if name == "Inputs" else "Notes · 可选",
                "Unit · 单位",
                "Definition · 定义",
            ]
        )
        for cell in ws[1]:
            cell.font = Font(name="Calibri", size=11, color="FFFFFF", bold=True)
            cell.fill = PatternFill("solid", fgColor="163147")
            cell.alignment = Alignment(vertical="center", indent=1)
        ws.row_dimensions[1].height = 30
        for tab, n, key, unit, desc in fields:
            if tab != name:
                continue
            caption = UNITS[unit] if tab == "Results" else unit
            ws.append([key, None, None, caption, desc])
            ws.row_dimensions[n].height = 40
            numeric = ws[f"B{n}"]
            numeric.number_format = (
                "0.0000%"
                if tab == "Results" and unit == "rate"
                else "0"
                if unit == "code"
                else "#,##0.0000####"
            )
            for c in ws[n]:
                entry = c.column == 2 or (c.column == 3 and name == "Inputs")
                background = (
                    ("E0F2EF" if name == "Inputs" else "E2ECFA")
                    if entry
                    else ("F1F5F9" if n % 2 == 0 else "FFFFFF")
                )
                c.fill = PatternFill("solid", fgColor=background)
                c.font = Font(name="Calibri", size=11, color="124DA0" if entry else "1B3446")
                c.alignment = Alignment(vertical="center", wrap_text=c.column == 5, indent=1)
    wb.save(path)


def table(path, headings, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(headings)
        writer.writerows(rows)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--track", choices=TRACKS, required=True)
    ap.add_argument("--out", type=Path, required=True, help="new organizer-only directory")
    ap.add_argument("--private", type=Path, help="organizer-authored replacement facts and probes JSON")
    ap.add_argument("--brief", type=Path, help="revised task to match the private data")
    args = ap.parse_args()
    config = read_json(args.private) if args.private else None
    if args.private and (not args.brief or not isinstance(config, dict)):
        ap.error("A private release requires a revised --brief and a replacement JSON object")
    instance = config["instance"] if config is not None else "practice"
    if config is not None and (
        not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,49}", instance) or instance == "practice"
    ):
        ap.error("A private release requires a distinct instance ID")
    if args.out.exists():
        ap.error("Destination must be new")
    source = args.brief or ROOT / "tasks" / args.track / "instruction.md"
    if not source.is_file():
        ap.error("Missing instruction.md")
    checks, fields, exhibits = build(args.track, instance, config)
    args.out.mkdir(mode=0o700, parents=True)
    inputs = args.out / "inputs"
    inputs.mkdir()
    shutil.copyfile(source, args.out / "instruction.md")
    table(inputs / "sources.csv", ("source_id", "document", "excerpt"), exhibits)
    table(inputs / "fields.csv", ("sheet", "row", "key", "unit", "description"), fields)
    template(inputs / "template.xlsx", fields)
    write_json(args.out / "checks.json", checks)
    print(
        f"{args.track} / {instance}: {len(checks['inputs'])} inputs, "
        f"{len(checks['outputs'])} outputs, {len(checks['probes'])} probes"
    )


if __name__ == "__main__":
    main()
