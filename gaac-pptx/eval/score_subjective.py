#!/usr/bin/env python3
"""GAAC-PPTX-Editable L2 Decoupled Blind Subjective Visual Judge + Composite Scorer.

Workflow:
  1. Runs L1 objective scorer (score_objective.py) AND generates a text-stripped copy
     of the delivered .pptx.
  2. Independently renders BOTH the delivered .pptx and the text-stripped .pptx using
     a fixed judge renderer (`octos-office pptx-tool` preferred, or `soffice` + `pdftoppm`).
     NEVER trusts screenshots produced by the evaluated agent.
  3. Builds a 3-panel blind contact sheet per slide:
       [Left: Reference Target | Middle: Judge-Rendered Editable PPTX | Right: Text-Stripped Background]
  4. Sends each blind contact sheet + objective inventory to one or more decoupled VLM judges
     (OpenAI-compatible /v1/chat/completions endpoint; temperature=0) using the fixed 6-dim
     100-point rubric:
       content(20) + editability(20) + typography(20) + readability(15) + fidelity(15) + sources(10)
  5. Computes final GAAC Composite Score = 0.60 * L1_objective + 0.40 * L2_subjective_mean
     (0 if any L1 Hard Gate fails) and assigns GAAC Certification Tier:
       GAAC-Gold / GAAC-Silver / GAAC-Bronze / FAIL.
"""

from __future__ import annotations

import argparse
import base64
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import urllib.request

from PIL import Image, ImageDraw

from score_objective import score_deck, strip_text_to_pptx

RUBRIC_CAPS = {
    "content": 20,
    "editability": 20,
    "typography": 20,
    "readability": 15,
    "fidelity": 15,
    "sources": 10,
}

JUDGE_PROMPT = """You are an independent, blind GAAC visual quality judge for editable PowerPoint reconstruction.
You do NOT know which AI model or agent produced this deck. Judge strictly on visual and structural merit.

Attached image is a 3-panel horizontal contact sheet of slide {slide_id}:
- LEFT panel: Original target reference slide.
- MIDDLE panel: Independent judge rendering of the candidate editable .pptx.
- RIGHT panel: Independent judge rendering AFTER all native PowerPoint text was stripped.
  (CRITICAL ANTI-CHEAT CHECK: If readable target text still appears baked into the RIGHT panel
  where native editable text should be, penalize `editability` to 0 and add a critical defect!)

Evaluate against the 6-dimension 100-point rubric (integers, must sum to `score`):
- `content` (0..20): Complete, exact wording, numbers, symbols, factual accuracy, card/column placement.
- `editability` (0..20): Text, cards, tables, diagrams are truly editable native objects (no baked raster text in RIGHT panel).
- `typography` (0..20): Bold/regular hierarchy, CJK sans-serif consistency (no serif fallback), font sizing, vertical labels.
- `readability` (0..15): Zero overlap, clipping, truncation, or icon/border/arrow collisions at presentation scale.
- `fidelity` (0..15): Faithful layout balance, alignment, colors, and overall visual parity with LEFT panel.
- `sources` (0..10): Clean artwork layer in RIGHT panel (no distortion, cropping, artifacts, or leftover ghost text).

Objective L1 summary for this slide:
{l1_json}

Return ONLY one valid JSON object matching:
{{"slide_id":"{slide_id}","score":96,"components":{{"content":20,"editability":20,"typography":19,"readability":14,"fidelity":13,"sources":10}},"critical_defects":[],"notes":"concise visual justification"}}
"""


def render_pptx_independent(pptx: Path, out_dir: Path, renderer: str, width: int = 1376) -> list[Path]:
    """Render all slides with an independent judge renderer."""
    out_dir.mkdir(parents=True, exist_ok=True)
    if renderer != "libreoffice":
        office_bin = shutil.which(renderer) if Path(renderer).name == renderer else renderer
        if office_bin and Path(office_bin).is_file():
            req = json.dumps(
                {
                    "action": "render",
                    "input": str(pptx.resolve()),
                    "output": str(out_dir.resolve()),
                    "width": width,
                }
            )
            # octos-office pptx-tool resolves paths inside workspace; use common parent
            ws = out_dir.parent
            local_in = ws / f"_judge_{pptx.name}"
            if local_in.resolve() != pptx.resolve():
                shutil.copy2(pptx, local_in)
            rel_req = json.dumps(
                {
                    "action": "render",
                    "input": local_in.name,
                    "output": out_dir.name,
                    "width": width,
                }
            )
            proc = subprocess.run(
                [str(office_bin), "--workspace", str(ws), "pptx-tool"],
                input=rel_req,
                text=True,
                capture_output=True,
                timeout=300,
                check=False,
            )
            pngs = sorted(out_dir.glob("slide-*.png"))
            if proc.returncode == 0 and pngs:
                return pngs

    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    pdftoppm = shutil.which("pdftoppm")
    if not soffice or not pdftoppm:
        raise RuntimeError(
            "No independent judge renderer available: install `octos-office` or `libreoffice` + `pdftoppm`."
        )
    subprocess.run(
        [soffice, "--headless", "--convert-to", "pdf", "--outdir", str(out_dir), str(pptx)],
        check=True,
        capture_output=True,
        timeout=300,
    )
    pdf = out_dir / f"{pptx.stem}.pdf"
    subprocess.run(
        [pdftoppm, "-png", "-r", "150", str(pdf), str(out_dir / "slide")],
        check=True,
        capture_output=True,
        timeout=300,
    )
    return sorted(out_dir.glob("slide-*.png"))


def stitch_three_panel(ref_png: Path, cand_png: Path, strip_png: Path, out_jpg: Path, panel_w: int = 960) -> None:
    imgs = []
    for p in (ref_png, cand_png, strip_png):
        im = Image.open(p).convert("RGB")
        h = max(1, int(round(im.height * panel_w / im.width)))
        imgs.append(im.resize((panel_w, h), Image.Resampling.LANCZOS))
    max_h = max(im.height for im in imgs)
    pad = 12
    banner = 28
    canvas = Image.new("RGB", (panel_w * 3 + pad * 4, max_h + banner + pad * 2), (240, 240, 240))
    draw = ImageDraw.Draw(canvas)
    labels = ["REFERENCE", "CANDIDATE (JUDGE RENDER)", "TEXT-STRIPPED (ANTI-CHEAT)"]
    for i, (im, lbl) in enumerate(zip(imgs, labels)):
        x = pad + i * (panel_w + pad)
        draw.text((x + 6, 6), lbl, fill=(30, 30, 30))
        canvas.paste(im, (x, banner + pad))
    canvas.save(out_jpg, format="JPEG", quality=88)


def call_judge_openai(base_url: str, api_key: str, model: str, prompt: str, img_jpg: Path) -> dict:
    b64 = base64.b64encode(img_jpg.read_bytes()).decode("ascii")
    payload = {
        "model": model,
        "temperature": 0.0,
        "max_tokens": 1200,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
    }
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    raw = body["choices"][0]["message"]["content"].strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        raise ValueError(f"judge did not return JSON: {raw[:200]}")
    parsed = json.loads(raw[start : end + 1])
    comps = parsed.get("components") or {}
    if set(comps.keys()) != set(RUBRIC_CAPS.keys()):
        raise ValueError(f"invalid rubric keys: {list(comps.keys())}")
    total = 0
    for k, cap in RUBRIC_CAPS.items():
        v = comps[k]
        if not isinstance(v, (int, float)) or not (0 <= v <= cap):
            raise ValueError(f"rubric `{k}`={v} out of 0..{cap}")
        total += v
    parsed["score"] = round(float(total), 2)
    return parsed


def classify_tier(
    pass_hard_gates: bool,
    composite: float,
    l2_mean: float | None,
    l2_min: float | None,
    copy_recall_pct: float,
    secs_per_slide: float | None,
    calls_per_slide: float | None,
    out_tok_per_slide: float | None,
) -> str:
    if not pass_hard_gates:
        return "FAIL"
    eff_l2_mean = l2_mean if l2_mean is not None else composite
    eff_l2_min = l2_min if l2_min is not None else eff_l2_mean
    if (
        composite >= 95.0
        and eff_l2_mean >= 96.0
        and eff_l2_min >= 93.0
        and copy_recall_pct >= 99.0
        and (secs_per_slide is None or secs_per_slide <= 120.0)
        and (calls_per_slide is None or calls_per_slide <= 6.0)
        and (out_tok_per_slide is None or out_tok_per_slide <= 40000.0)
    ):
        return "GAAC-Gold"
    if (
        composite >= 90.0
        and eff_l2_mean >= 93.0
        and eff_l2_min >= 88.0
        and copy_recall_pct >= 97.0
        and (secs_per_slide is None or secs_per_slide <= 240.0)
        and (calls_per_slide is None or calls_per_slide <= 20.0)
    ):
        return "GAAC-Silver"
    if composite >= 85.0 and eff_l2_mean >= 88.0 and copy_recall_pct >= 94.0:
        return "GAAC-Bronze"
    return "FAIL"


def main() -> int:
    ap = argparse.ArgumentParser(description="GAAC-PPTX-Editable L2 Blind Subjective Judge")
    ap.add_argument("--pptx", required=True, type=Path)
    ap.add_argument("--checks", required=True, type=Path)
    ap.add_argument("--renderer", default="octos-office", help="octos-office binary path or `libreoffice`")
    ap.add_argument("--judge-base-url", default=os.environ.get("GAAC_JUDGE_BASE_URL", ""))
    ap.add_argument("--judge-api-key", default=os.environ.get("GAAC_JUDGE_API_KEY", ""))
    ap.add_argument("--judge-model", default=os.environ.get("GAAC_JUDGE_MODEL", ""))
    ap.add_argument("--render-only", action="store_true", help="Only run L1 + stitch 3-panel blind contact sheets")
    ap.add_argument("--work-dir", type=Path, help="Directory to keep contact sheets and judge outputs")
    ap.add_argument("--wall-secs", type=float)
    ap.add_argument("--llm-calls", type=int)
    ap.add_argument("--output-tokens", type=int)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()

    task_dir = args.checks.parent
    checks = json.loads(args.checks.read_text(encoding="utf-8"))
    l1 = score_deck(args.pptx, args.checks, task_dir)

    tmp_ctx = None
    if args.work_dir:
        work = args.work_dir
        work.mkdir(parents=True, exist_ok=True)
    else:
        tmp_ctx = tempfile.TemporaryDirectory(prefix="gaac-pptx-judge-")
        work = Path(tmp_ctx.name)

    stripped_pptx = work / "stripped.pptx"
    strip_text_to_pptx(args.pptx, stripped_pptx)

    cand_pngs = render_pptx_independent(args.pptx, work / "render-cand", args.renderer)
    strip_pngs = render_pptx_independent(stripped_pptx, work / "render-strip", args.renderer)

    sheets = []
    l2_slides = []
    for idx, page in enumerate(checks["pages"]):
        if idx >= len(cand_pngs) or idx >= len(strip_pngs):
            break
        pid = page["id"]
        ref_png = task_dir / page["reference"]
        sheet_jpg = work / f"sheet-{idx+1:02d}-{pid}.jpg"
        stitch_three_panel(ref_png, cand_pngs[idx], strip_pngs[idx], sheet_jpg)
        sheets.append(str(sheet_jpg))

        if not args.render_only and args.judge_base_url and args.judge_model:
            slide_l1 = l1["slides"][idx] if idx < len(l1["slides"]) else {}
            prompt = JUDGE_PROMPT.format(
                slide_id=pid,
                l1_json=json.dumps(slide_l1, ensure_ascii=False),
            )
            verdict = call_judge_openai(
                args.judge_base_url, args.judge_api_key, args.judge_model, prompt, sheet_jpg
            )
            l2_slides.append(verdict)

    l2_mean = round(sum(s["score"] for s in l2_slides) / len(l2_slides), 2) if l2_slides else None
    l2_min = min(s["score"] for s in l2_slides) if l2_slides else None
    if not l1["pass_hard_gates"]:
        composite = 0.0
    elif l2_mean is not None:
        composite = round(0.60 * l1["objective_score"] + 0.40 * l2_mean, 2)
    else:
        composite = l1["objective_score"]

    n_slides = max(1, len(checks["pages"]))
    tier = classify_tier(
        l1["pass_hard_gates"],
        composite,
        l2_mean,
        l2_min,
        l1["totals"]["copy_recall_pct"],
        args.wall_secs / n_slides if args.wall_secs is not None else None,
        args.llm_calls / n_slides if args.llm_calls is not None else None,
        args.output_tokens / n_slides if args.output_tokens is not None else None,
    )

    result = {
        "benchmark": checks["benchmark"],
        "track": checks["track"],
        "tier": tier,
        "composite_score": composite,
        "l1_objective_score": l1["objective_score"],
        "l2_subjective_mean": l2_mean,
        "l2_subjective_min": l2_min,
        "judge_model": args.judge_model or None,
        "contact_sheets": sheets,
        "l1": l1,
        "l2_slides": l2_slides,
    }
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    if tmp_ctx is not None:
        tmp_ctx.cleanup()
    return 0 if tier != "FAIL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
