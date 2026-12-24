"""Read a bounded financial model and recalculate clean cell-only copies with GridCraft."""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile

from defusedxml import ElementTree as xml
from openpyxl import Workbook, load_workbook
from openpyxl.formula.tokenizer import Tokenizer, TokenizerError
from openpyxl.utils.cell import coordinate_to_tuple, get_column_letter, range_boundaries


class InvalidSubmission(ValueError):
    """The submitted model is outside the public contest profile."""


class JudgeError(RuntimeError):
    """The organizer must investigate before assigning a score."""


FUNCTIONS = {
    "ABS",
    "AND",
    "AVERAGE",
    "COUNT",
    "IF",
    "IFERROR",
    "MAX",
    "MIN",
    "NOT",
    "NPV",
    "OR",
    "POWER",
    "ROUND",
    "ROUNDDOWN",
    "ROUNDUP",
    "SIGN",
    "SQRT",
    "SUM",
    "SUMPRODUCT",
}
TAB = r"[A-Za-z0-9_ \-\u3400-\u9fff]{1,31}"
REF = re.compile(
    rf"(?:(?:'({TAB})'|({TAB}))!)?"
    r"(\$?[A-Za-z]{1,2}\$?[1-9]\d{0,3})(?::(\$?[A-Za-z]{1,2}\$?[1-9]\d{0,3}))?"
)
MAX_ROWS, MAX_COLS = 1000, 104


def check_package(path):
    """Reject active, linked and oversized packages before reading any workbook."""
    if path.stat().st_size > 5 * 1024**2:
        raise InvalidSubmission("XLSX exceeds 5 MiB")
    with ZipFile(path) as archive:
        members = archive.infolist()
        if len(members) > 256 or sum(m.file_size for m in members) > 24 * 1024**2:
            raise InvalidSubmission("Too many ZIP parts or uncompressed size exceeds 24 MiB")
        seen = set()
        for m in members:
            name = m.filename.casefold()
            if (
                name in seen
                or name.startswith("/")
                or "\\" in name
                or ".." in name.split("/")
                or m.flag_bits & 1
            ):
                raise InvalidSubmission("Duplicate, encrypted or invalid package entry")
            seen.add(name)
            if m.is_dir():
                continue
            if not name.endswith((".xml", ".rels", ".png", ".jpeg", ".jpg")) or name.startswith(
                (
                    "xl/externallinks/",
                    "xl/embeddings/",
                    "xl/activex/",
                    "xl/connections",
                    "xl/querytables/",
                    "xl/macrosheets/",
                )
            ):
                raise InvalidSubmission(f"Unsupported part {name}")
            if name.endswith((".xml", ".rels")):
                root = xml.fromstring(archive.read(m), forbid_dtd=True)
                if name.endswith(".rels") and any(
                    rel.get("TargetMode", "").lower() == "external" for rel in root
                ):
                    raise InvalidSubmission("External relationships are not permitted")
                if name == "[content_types].xml" and any(
                    "macroenabled" in x.get("ContentType", "").lower() for x in root
                ):
                    raise InvalidSubmission("Macro-enabled content")
                ns = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
                if root.tag == ns + "worksheet":
                    merged_area = 0
                    for region in root.iter(ns + "mergeCell"):
                        left, top, right, bottom = range_boundaries(region.get("ref", ""))
                        merged_area += (right - left + 1) * (bottom - top + 1)
                        if (
                            not (1 <= left <= right <= MAX_COLS and 1 <= top <= bottom <= MAX_ROWS)
                            or merged_area > MAX_ROWS * MAX_COLS
                        ):
                            raise InvalidSubmission("Out-of-bounds or overlapping merged areas")
                    occupied = set()
                    for c in root.iter(ns + "c"):
                        addr = c.get("r", "")
                        if addr in occupied or not re.fullmatch(r"[A-Z]{1,2}[1-9]\d{0,3}", addr):
                            raise InvalidSubmission("Invalid cell address")
                        occupied.add(addr)
                        col, row, _, _ = range_boundaries(addr)
                        if row > MAX_ROWS or col > MAX_COLS:
                            raise InvalidSubmission(f"Outside A1:CZ1000 at {addr}")


def check_formula(expr, sheets):
    if not isinstance(expr, str) or not expr.startswith("=") or len(expr) > 1024:
        raise InvalidSubmission("Expected a normal formula of at most 1024 characters")
    if any(ch in expr for ch in '[]{}|;"#\\\r\n\t'):
        raise InvalidSubmission("Strings, arrays, file and dynamic references are not allowed")
    try:
        parsed = Tokenizer(expr)
    except IndexError as exc:
        raise InvalidSubmission("Closing parenthesis without an opening parenthesis") from exc
    except TokenizerError as exc:
        raise InvalidSubmission("Invalid formula syntax") from exc
    if parsed.token_stack:
        raise InvalidSubmission("Missing closing parenthesis")
    for tok in parsed.items:
        if tok.type == "FUNC" and tok.subtype == "OPEN":
            if tok.value[:-1].upper() not in FUNCTIONS:
                raise InvalidSubmission(f"Unsupported function {tok.value[:-1]}")
        elif tok.type == "OPERAND":
            if tok.subtype == "NUMBER" and math.isfinite(float(tok.value)):
                continue
            if tok.subtype == "LOGICAL":
                continue
            ref = REF.fullmatch(tok.value)
            if not ref:
                raise InvalidSubmission(f"Expected a direct A1 reference, got {tok.value}")
            sheet = ref[1] or ref[2]
            if sheet and sheet.lower() not in sheets:
                raise InvalidSubmission(f"Unknown sheet {sheet}")
            for pos in (ref[3], ref[4]):
                if pos:
                    col, row, _, _ = range_boundaries(pos)
                    if col > MAX_COLS or row > MAX_ROWS:
                        raise InvalidSubmission(f"Out-of-bounds reference {pos}")
        elif tok.type not in {
            "FUNC",
            "OPERATOR-INFIX",
            "OPERATOR-POSTFIX",
            "OPERATOR-PREFIX",
            "PAREN",
            "SEP",
            "WHITE-SPACE",
        }:
            raise InvalidSubmission("Unsupported formula syntax")
        elif tok.type == "OPERATOR-INFIX" and tok.value == "&":
            raise InvalidSubmission("No text concatenation")


def project(path):
    """Return (sheet, coordinate) -> (data type, value) without trusting formula caches."""
    try:
        check_package(path)
        source = load_workbook(path, keep_links=False)
        if source.security and (source.security.lockStructure or source.security.lockWindows):
            raise InvalidSubmission("Protected workbook")
        sheets = {s.lower() for s in source.sheetnames}
        if len(sheets) > 12 or len(source.worksheets) != len(source.sheetnames):
            raise InvalidSubmission("Use at most 12 ordinary worksheets")
        if any(not re.fullmatch(TAB, s) for s in source.sheetnames):
            raise InvalidSubmission("Unsupported sheet name")
        cells = {}
        for sheet in source:
            if (
                sheet.sheet_state != "visible"
                or sheet.sheet_format.zeroHeight
                or sheet.protection.sheet
                or any(item.hidden for item in sheet.row_dimensions.values())
                or any(item.hidden for item in sheet.column_dimensions.values())
            ):
                raise InvalidSubmission(f"Hidden or locked content in {sheet.title}")
            for row in sheet:
                for cell in row:
                    if cell.value is None:
                        continue
                    if len(cells) >= 12000:
                        raise InvalidSubmission("More than 12,000 populated cells")
                    value = cell.value
                    if cell.data_type == "f":
                        try:
                            check_formula(value, sheets)
                        except InvalidSubmission as exc:
                            raise InvalidSubmission(f"{sheet.title}!{cell.coordinate}: {exc}") from exc
                    elif cell.data_type == "e":
                        raise InvalidSubmission(f"Error literal at {sheet.title}!{cell.coordinate}")
                    elif isinstance(value, str) and len(value) > 4000:
                        raise InvalidSubmission("Label or text exceeds 4,000 characters")
                    cells[(sheet.title, cell.coordinate)] = cell.data_type, value
        return cells
    except (InvalidSubmission, MemoryError):
        raise
    except Exception as exc:
        raise InvalidSubmission(f"Unreadable XLSX ({type(exc).__name__})") from exc


def save_projection(cells, replacements, path):
    book = Workbook()
    book.remove(book.active)
    for (sheet, pos), (kind, value) in cells.items():
        if sheet not in book:
            book.create_sheet(sheet)
        c = book[sheet][pos]
        if (sheet, pos) in replacements:
            c.value = replacements[sheet, pos]
        else:
            c.value = value
            # A text label beginning with "=" must remain text in the judge copy.
            if isinstance(value, str) and kind != "f":
                c.data_type = "s"
    book.save(path)


def read_values(exe, source, addresses):
    groups = {}
    for key, (sheet, pos) in addresses.items():
        groups.setdefault(sheet, {})[key] = coordinate_to_tuple(pos)
    args = [exe, "run", "--in", str(source)]
    for sheet, coords in groups.items():
        bottom = max(row for row, _ in coords.values())
        right = max(column for _, column in coords.values())
        region = {"sheet": sheet, "range": f"A1:{get_column_letter(right)}{bottom}"}
        args.extend(["--cmd", "sheet.read=" + json.dumps(region, ensure_ascii=False)])
    try:
        proc = subprocess.run(args, cwd=source.parent, capture_output=True, timeout=20, check=True)
        results = [json.loads(line)["result"] for line in proc.stdout.splitlines()]
        if [r["sheet"] for r in results] != list(groups):
            raise JudgeError("Unexpected GridCraft sheet order")
        values = {}
        for r in results:
            for key, (row, col) in groups[r["sheet"]].items():
                values[key] = r["values"][row - 1][col - 1]
        return values
    except (OSError, subprocess.SubprocessError, KeyError, IndexError, ValueError, TypeError) as exc:
        raise JudgeError(f"GridCraft did not return usable results ({type(exc).__name__})") from exc


def recalculate(cells, variants, addresses, gridcraft):
    """Fresh workbook and engine per variant. sheet.read returns unformatted numeric values."""
    exe = shutil.which(gridcraft)
    if not exe:
        raise JudgeError("Set GRIDCRAFT_CLI to the organizer's gridcraft-cli executable")
    exe = str(Path(exe).resolve())
    with tempfile.TemporaryDirectory(prefix="gaac-fin-") as directory:
        source = Path(directory) / "model.xlsx"
        result = []
        for edits in variants:
            save_projection(cells, edits, source)
            result.append(read_values(exe, source, addresses))
        return result


def formula_sources(cells, input_keys):
    """Resolve direct A1 references, including intermediate sheets and ranges."""
    populated = {}
    for sheet, pos in cells:
        col, row, _, _ = range_boundaries(pos)
        populated.setdefault(sheet.lower(), {})[(row, col)] = (sheet, pos)
    found = {coord: {key} for coord, key in input_keys.items()}
    depth = {}
    resolving = set()
    remaining = 1_000_000

    def trace(coord):
        nonlocal remaining
        if coord in found:
            return found[coord]
        if coord not in cells or cells[coord][0] != "f":
            return set()
        if coord in resolving or len(resolving) >= 199:
            raise InvalidSubmission("Circular dependency or formula depth of 200 or more")
        resolving.add(coord)
        sources = set()
        longest = 0
        for token in Tokenizer(cells[coord][1]).items:
            if token.subtype != "RANGE":
                continue
            ref = REF.fullmatch(token.value)
            sheet = (ref[1] or ref[2] or coord[0]).lower()
            if sheet not in populated:
                raise InvalidSubmission(f"Reference to empty sheet {sheet}")
            grid = populated[sheet]
            c1, r1, c2, r2 = range_boundaries(ref[3] + ":" + (ref[4] or ref[3]))
            if r1 > r2 or c1 > c2:
                raise InvalidSubmission("Write ranges from the top left to the bottom right")
            remaining -= (r2 - r1 + 1) * (c2 - c1 + 1)
            if remaining < 0:
                raise InvalidSubmission("More than one million reference visits")
            for row in range(r1, r2 + 1):
                for col in range(c1, c2 + 1):
                    child = grid.get((row, col))
                    if child:
                        sources.update(trace(child))
                        longest = max(longest, depth.get(child, 0))
        resolving.remove(coord)
        depth[coord] = 1 + longest
        if depth[coord] >= 200:
            raise InvalidSubmission("Formula depth must be less than 200")
        found[coord] = sources
        return sources

    for coord, (kind, _) in cells.items():
        if kind == "f":
            trace(coord)
    return found
