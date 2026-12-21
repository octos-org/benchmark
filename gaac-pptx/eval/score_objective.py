#!/usr/bin/env python3
"""GAAC-PPTX-Editable L1 Objective Quality & Anti-Cheat Evaluator.

100% deterministic, offline, harness-agnostic scorer for any delivered .pptx.
Checks:
  Hard Gates (Pass/Fail; any failure caps total score at 0 / FAIL):
    1. package_valid      - valid OOXML ZIP, exact slide count, 16:9 aspect ratio
    2. anti_raster_cheat  - no embedded reference PNG with baked text; in paired_canvas mode
                            must use supplied blank backgrounds (or clean artwork)
    3. factual_assertions - all domain factual assertions pass (e.g. KDN P16 control-only rule)
    4. min_editability    - deck actually contains native editable text (not empty/raster-only)

  Objective Subscores (0..100 total, 60% weight of GAAC composite score):
    - copy_exactness      (0..40): multiset exact & whitespace-normalized match against checks.json
    - native_editability  (0..25): separate native text boxes + non-text vector shapes on Track B
    - typography_hygiene  (0..20): zero serif CJK fallback, consistent bold titles across slides
    - layout_geometry     (0..15): zero off-canvas boxes, minimal text-over-text bounding overlap
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET
import zipfile

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}

EMU_PER_PT = 12700.0


def normalize_text(s: str) -> str:
    """Collapse whitespace and normalize common fullwidth/halfwidth punctuation spacing."""
    s = "".join(s.split())
    return s.strip()


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_slide_order(z: zipfile.ZipFile) -> list[str]:
    """Resolve slide XML paths in presentation order via presentation.xml + rels."""
    pres = ET.fromstring(z.read("ppt/presentation.xml"))
    rels = ET.fromstring(z.read("ppt/_rels/presentation.xml.rels"))
    rel_map = {}
    for rel in rels:
        rid = rel.attrib.get("Id")
        target = rel.attrib.get("Target", "")
        if rid and target:
            rel_map[rid] = target.lstrip("/")
    ordered = []
    for sld_id in pres.findall(".//p:sldIdLst/p:sldId", NS):
        rid = sld_id.attrib.get(f"{{{NS['r']}}}id")
        target = rel_map.get(rid or "")
        if target:
            full = target if target.startswith("ppt/") else f"ppt/{target}"
            if full in z.namelist():
                ordered.append(full)
    if ordered:
        return ordered
    return sorted(
        [n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)],
        key=lambda p: int(re.search(r"slide(\d+)\.xml$", p).group(1)),
    )


def parse_slide_media_hashes(z: zipfile.ZipFile, slide_xml: str) -> list[tuple[str, str]]:
    """Return [(media_path, sha256)] referenced by this slide."""
    base = slide_xml.rsplit("/", 1)[-1]
    rels_path = f"ppt/slides/_rels/{base}.rels"
    if rels_path not in z.namelist():
        return []
    rels = ET.fromstring(z.read(rels_path))
    out = []
    for rel in rels:
        target = rel.attrib.get("Target", "")
        if "media/" in target:
            media_name = target.split("media/", 1)[1]
            full = f"ppt/media/{media_name}"
            if full in z.namelist():
                out.append((full, sha256_bytes(z.read(full))))
    return out


def box_iou_overlap(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    """Return intersection area divided by min(area(a), area(b))."""
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ix = max(0.0, min(ax + aw, bx + bw) - max(ax, bx))
    iy = max(0.0, min(ay + ah, by + bh) - max(ay, by))
    inter = ix * iy
    if inter <= 0.0:
        return 0.0
    denom = min(max(aw * ah, 1e-6), max(bw * bh, 1e-6))
    return inter / denom


def extract_slide_objects(root: ET.Element) -> dict:
    """Extract text runs, bounding boxes (pt), fonts, titles, and native non-text shapes."""
    text_boxes = []
    fonts = Counter()
    title_candidates = []
    non_text_shapes = 0
    total_shapes = 0
    table_count = 0

    for sp in root.findall(".//p:sp", NS):
        total_shapes += 1
        paras = sp.findall(".//a:p", NS)
        full_text = "\n".join(
            "".join(t.text or "" for t in p.findall(".//a:t", NS)) for p in paras
        ).strip()

        xf = sp.find("./p:spPr/a:xfrm", NS)
        box_pt = None
        if xf is not None:
            off = xf.find("a:off", NS)
            ext = xf.find("a:ext", NS)
            if off is not None and ext is not None:
                box_pt = (
                    int(off.attrib.get("x", "0")) / EMU_PER_PT,
                    int(off.attrib.get("y", "0")) / EMU_PER_PT,
                    int(ext.attrib.get("cx", "0")) / EMU_PER_PT,
                    int(ext.attrib.get("cy", "0")) / EMU_PER_PT,
                )

        if not full_text:
            non_text_shapes += 1
            continue

        max_sz_pt = 0.0
        any_bold = False
        run_fonts = []
        for rpr in sp.findall(".//a:rPr", NS):
            sz = rpr.attrib.get("sz")
            if sz and sz.isdigit():
                max_sz_pt = max(max_sz_pt, int(sz) / 100.0)
            if rpr.attrib.get("b") in ("1", "true"):
                any_bold = True
            ea = rpr.find("a:ea", NS)
            lat = rpr.find("a:latin", NS)
            tf = (ea.attrib.get("typeface") if ea is not None else None) or (
                lat.attrib.get("typeface") if lat is not None else None
            )
            if tf:
                fonts[tf] += 1
                run_fonts.append(tf)

        text_boxes.append(
            {
                "text": full_text,
                "box_pt": box_pt,
                "max_sz_pt": max_sz_pt,
                "bold": any_bold,
                "fonts": run_fonts,
            }
        )
        if box_pt is not None and box_pt[1] <= 120.0 and max_sz_pt >= 18.0:
            title_candidates.append((max_sz_pt, any_bold, box_pt[1], full_text))

    for tbl in root.findall(".//a:tbl", NS):
        table_count += 1
        for tc in tbl.findall(".//a:tc", NS):
            paras = tc.findall(".//a:p", NS)
            full_text = "\n".join(
                "".join(t.text or "" for t in p.findall(".//a:t", NS)) for p in paras
            ).strip()
            if full_text:
                text_boxes.append(
                    {
                        "text": full_text,
                        "box_pt": None,
                        "max_sz_pt": 0.0,
                        "bold": False,
                        "fonts": [],
                    }
                )

    cxn_count = len(root.findall(".//p:cxnSp", NS))
    pic_count = len(root.findall(".//p:pic", NS))

    title = None
    if title_candidates:
        title_candidates.sort(key=lambda x: (-x[0], x[2]))
        title = {
            "size_pt": title_candidates[0][0],
            "bold": title_candidates[0][1],
            "text": title_candidates[0][3],
        }

    return {
        "text_boxes": text_boxes,
        "fonts": dict(fonts),
        "title": title,
        "total_shapes": total_shapes,
        "non_text_shapes": non_text_shapes,
        "connectors": cxn_count,
        "tables": table_count,
        "pictures": pic_count,
    }


def strip_text_to_pptx(src_pptx: Path, dst_pptx: Path) -> None:
    """Create a text-stripped copy of src_pptx (for anti-raster-cheat visual/OCR checks)."""
    with zipfile.ZipFile(src_pptx, "r") as zin, zipfile.ZipFile(dst_pptx, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if re.fullmatch(r"ppt/slides/slide\d+\.xml", item.filename):
                root = ET.fromstring(data)
                for t in root.findall(".//a:t", NS):
                    t.text = ""
                data = ET.tostring(root, encoding="utf-8", xml_declaration=True)
            zout.writestr(item, data)


def score_deck(pptx_path: Path, checks_path: Path, task_dir: Path | None = None) -> dict:
    checks = json.loads(checks_path.read_text(encoding="utf-8"))
    pages_spec = checks["pages"]
    mode = checks.get("mode", "paired_canvas")
    disallowed_serif = {f.lower() for f in checks.get("disallowed_cjk_serif_fonts", [])}

    hard_gates = {
        "package_valid": False,
        "slide_count_exact": False,
        "aspect_ratio_valid": False,
        "anti_raster_cheat": True,
        "factual_assertions": True,
        "min_editability": True,
    }
    gate_failures: list[str] = []

    if not pptx_path.is_file():
        return {
            "pass_hard_gates": False,
            "hard_gates": hard_gates,
            "gate_failures": [f"deliverable not found: {pptx_path}"],
            "objective_score": 0.0,
        }

    try:
        z = zipfile.ZipFile(pptx_path, "r")
        pres = ET.fromstring(z.read("ppt/presentation.xml"))
    except Exception as exc:
        return {
            "pass_hard_gates": False,
            "hard_gates": hard_gates,
            "gate_failures": [f"invalid PPTX archive: {exc}"],
            "objective_score": 0.0,
        }

    with z:
        hard_gates["package_valid"] = True
        sld_sz = pres.find("p:sldSz", NS)
        if sld_sz is None:
            gate_failures.append("missing p:sldSz in presentation.xml")
            canvas_w_pt, canvas_h_pt = 960.0, 540.0
        else:
            canvas_w_pt = int(sld_sz.attrib["cx"]) / EMU_PER_PT
            canvas_h_pt = int(sld_sz.attrib["cy"]) / EMU_PER_PT
            ratio = canvas_w_pt / max(canvas_h_pt, 1e-6)
            exp_ratio = float(checks.get("expected_aspect_ratio", 16.0 / 9.0))
            tol = float(checks.get("aspect_tolerance", 0.02))
            if abs(ratio - exp_ratio) <= tol:
                hard_gates["aspect_ratio_valid"] = True
            else:
                gate_failures.append(f"aspect ratio {ratio:.4f} outside {exp_ratio:.4f}±{tol}")

        slide_paths = parse_slide_order(z)
        if len(slide_paths) == len(pages_spec):
            hard_gates["slide_count_exact"] = True
        else:
            gate_failures.append(
                f"expected {len(pages_spec)} slides, found {len(slide_paths)}"
            )

        per_slide = []
        tot_expected_copy = 0
        tot_exact_copy = 0
        tot_norm_copy = 0
        tot_extra_copy = 0
        title_sizes = []
        serif_runs = 0
        total_font_runs = 0
        severe_overlaps = 0
        off_canvas_boxes = 0
        total_measured_boxes = 0
        editability_ratios = []
        shape_ratios = []

        for idx, page in enumerate(pages_spec):
            pid = page["id"]
            if idx >= len(slide_paths):
                per_slide.append({"id": pid, "error": "missing slide"})
                continue
            sxml = slide_paths[idx]
            root = ET.fromstring(z.read(sxml))
            obj = extract_slide_objects(root)
            media = parse_slide_media_hashes(z, sxml)
            media_hashes = {h for _, h in media}

            # Anti-raster-cheat: reject embedding reference image verbatim
            ref_sha = page.get("reference_sha256")
            if ref_sha and ref_sha in media_hashes:
                hard_gates["anti_raster_cheat"] = False
                gate_failures.append(
                    f"{pid}: embedded text-bearing reference image verbatim (anti_raster_cheat FAIL)"
                )

            bg_sha = page.get("background_sha256")
            uses_supplied_bg = bool(bg_sha and bg_sha in media_hashes)

            # Copy multiset comparison
            expected_list = page.get("canonical_texts", [])
            actual_list = [tb["text"] for tb in obj["text_boxes"]]

            ce_exact = Counter(expected_list)
            ca_exact = Counter(actual_list)
            exact_hits = sum((ce_exact & ca_exact).values())

            ce_norm = Counter(normalize_text(s) for s in expected_list if normalize_text(s))
            ca_norm = Counter(normalize_text(s) for s in actual_list if normalize_text(s))
            norm_hits = sum((ce_norm & ca_norm).values())
            missing_norm = list((ce_norm - ca_norm).elements())
            extra_norm = list((ca_norm - ce_norm).elements())

            tot_expected_copy += sum(ce_norm.values())
            tot_exact_copy += exact_hits
            tot_norm_copy += norm_hits
            tot_extra_copy += len(extra_norm)

            # Factual assertions
            joined_all = "\n".join(actual_list)
            joined_norm = normalize_text(joined_all)
            factual_ok = True
            for rule in page.get("factual_assertions", []):
                for req_sub in rule.get("must_contain_all", []):
                    if normalize_text(req_sub) not in joined_norm:
                        factual_ok = False
                        hard_gates["factual_assertions"] = False
                        gate_failures.append(
                            f"{pid}: factual assertion `{rule['id']}` missing `{req_sub}`"
                        )
                for forbid_sub in rule.get("must_not_contain_any", []):
                    if normalize_text(forbid_sub) in joined_norm:
                        factual_ok = False
                        hard_gates["factual_assertions"] = False
                        gate_failures.append(
                            f"{pid}: factual assertion `{rule['id']}` contains forbidden `{forbid_sub}`"
                        )

            # Minimum editability check
            min_boxes = int(page.get("min_native_text_boxes", 1))
            if len(actual_list) < max(1, int(min_boxes * 0.5)):
                hard_gates["min_editability"] = False
                gate_failures.append(
                    f"{pid}: only {len(actual_list)} native text boxes (below 50% of min {min_boxes})"
                )
            editability_ratios.append(min(1.0, len(actual_list) / max(1, min_boxes)))

            # Native shape ratio (especially important on Track B raw-image reconstruction)
            min_shapes = int(page.get("min_native_shapes", min_boxes))
            native_struct = obj["total_shapes"] + obj["connectors"] + obj["tables"] * 4
            shape_ratios.append(min(1.0, native_struct / max(1, min_shapes)))

            # Typography & fonts
            for fname, cnt in obj["fonts"].items():
                total_font_runs += cnt
                if fname.lower() in disallowed_serif:
                    serif_runs += cnt
            if obj["title"] is not None:
                title_sizes.append((pid, obj["title"]["size_pt"], obj["title"]["bold"]))

            # Layout geometry: off-canvas and severe text-over-text overlaps
            boxes = [tb["box_pt"] for tb in obj["text_boxes"] if tb["box_pt"] is not None]
            slide_off = 0
            slide_ov = 0
            for b in boxes:
                total_measured_boxes += 1
                bx, by, bw, bh = b
                if bx < -4.0 or by < -4.0 or bx + bw > canvas_w_pt + 8.0 or by + bh > canvas_h_pt + 8.0:
                    slide_off += 1
            for i in range(len(boxes)):
                for j in range(i + 1, len(boxes)):
                    if box_iou_overlap(boxes[i], boxes[j]) >= 0.45:
                        slide_ov += 1
            off_canvas_boxes += slide_off
            severe_overlaps += slide_ov

            per_slide.append(
                {
                    "id": pid,
                    "native_text_boxes": len(actual_list),
                    "expected_texts": len(expected_list),
                    "exact_copy_hits": exact_hits,
                    "norm_copy_hits": norm_hits,
                    "copy_recall_pct": round(100.0 * norm_hits / max(1, sum(ce_norm.values())), 2),
                    "missing_sample": missing_norm[:5],
                    "extra_count": len(extra_norm),
                    "non_text_shapes": obj["non_text_shapes"],
                    "connectors": obj["connectors"],
                    "tables": obj["tables"],
                    "pictures": obj["pictures"],
                    "uses_supplied_bg": uses_supplied_bg if bg_sha else None,
                    "title": obj["title"],
                    "fonts": obj["fonts"],
                    "off_canvas_boxes": slide_off,
                    "severe_box_overlaps": slide_ov,
                    "factual_ok": factual_ok,
                }
            )

    # Subscore 1: Copy Exactness (0..40)
    recall = tot_norm_copy / max(1, tot_expected_copy)
    extra_penalty = min(0.15, (tot_extra_copy / max(1, tot_expected_copy)) * 0.5)
    copy_score = round(40.0 * max(0.0, recall - extra_penalty), 2)

    # Subscore 2: Native Editability & Granularity (0..25)
    avg_edit = sum(editability_ratios) / max(1, len(editability_ratios))
    avg_shape = sum(shape_ratios) / max(1, len(shape_ratios))
    if mode == "raw_image_reconstruction":
        editability_score = round(25.0 * (0.55 * avg_edit + 0.45 * avg_shape), 2)
    else:
        editability_score = round(25.0 * avg_edit, 2)

    # Subscore 3: Typography & Title Consistency (0..20)
    serif_frac = serif_runs / max(1, total_font_runs)
    font_pts = 10.0 * max(0.0, 1.0 - 4.0 * serif_frac)
    if title_sizes:
        szs = [x[1] for x in title_sizes]
        bold_frac = sum(1 for x in title_sizes if x[2]) / len(title_sizes)
        spread = max(szs) - min(szs)
        lo_pt, hi_pt = checks.get("expected_title_pt_range", [24.0, 40.0])
        in_range = sum(1 for s in szs if lo_pt <= s <= hi_pt) / len(szs)
        consistency = max(0.0, 1.0 - max(0.0, spread - 2.0) / 12.0)
        title_pts = 10.0 * (0.4 * bold_frac + 0.3 * in_range + 0.3 * consistency) * (
            len(title_sizes) / max(1, len(pages_spec))
        )
    else:
        title_pts = 0.0
    typography_score = round(font_pts + title_pts, 2)

    # Subscore 4: Geometric Layout Hygiene (0..15)
    off_frac = off_canvas_boxes / max(1, total_measured_boxes)
    ov_frac = severe_overlaps / max(1, total_measured_boxes)
    layout_score = round(15.0 * max(0.0, 1.0 - 3.0 * off_frac - 2.0 * ov_frac), 2)

    pass_hard_gates = all(hard_gates.values())
    raw_objective = round(copy_score + editability_score + typography_score + layout_score, 2)
    objective_score = raw_objective if pass_hard_gates else 0.0

    return {
        "benchmark": checks.get("benchmark"),
        "track": checks.get("track"),
        "mode": mode,
        "pptx": str(pptx_path),
        "pptx_bytes": pptx_path.stat().st_size,
        "pass_hard_gates": pass_hard_gates,
        "hard_gates": hard_gates,
        "gate_failures": gate_failures,
        "objective_score": objective_score,
        "raw_objective_score": raw_objective,
        "subscores": {
            "copy_exactness_40": copy_score,
            "native_editability_25": editability_score,
            "typography_hygiene_20": typography_score,
            "layout_geometry_15": layout_score,
        },
        "totals": {
            "expected_copy": tot_expected_copy,
            "exact_copy_hits": tot_exact_copy,
            "norm_copy_hits": tot_norm_copy,
            "copy_recall_pct": round(100.0 * recall, 2),
            "extra_copy": tot_extra_copy,
            "serif_runs": serif_runs,
            "off_canvas_boxes": off_canvas_boxes,
            "severe_box_overlaps": severe_overlaps,
        },
        "slides": per_slide,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="GAAC-PPTX-Editable L1 Objective Evaluator")
    ap.add_argument("--pptx", required=True, type=Path, help="Delivered .pptx path")
    ap.add_argument("--checks", required=True, type=Path, help="Task checks.json path")
    ap.add_argument("--out", type=Path, help="Optional path to write JSON report")
    ap.add_argument("--strip-out", type=Path, help="Optional path to write text-stripped .pptx")
    args = ap.parse_args()

    if args.strip_out and args.pptx.is_file():
        strip_text_to_pptx(args.pptx, args.strip_out)

    report = score_deck(args.pptx, args.checks)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0 if report["pass_hard_gates"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
