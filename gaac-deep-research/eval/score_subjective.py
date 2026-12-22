#!/usr/bin/env python3
"""GAAC-DeepResearch v1 L2 Decoupled Blind Subjective Judge + Composite Scorer.

Workflow (agent-agnostic; never trusts contestant screenshots or self-scores):
  1. Runs L1 objective & anti-cheat evaluation (`score_objective.py`).
  2. Strips vendor/harness/model names from `report.md` for strict blind review.
  3. Independently renders `report.html` into high-resolution PNG screenshots via headless Chrome.
  4. Sends blinded Markdown + judge-rendered HTML screenshots + L1 audit inventory to one or
     more decoupled cross-family VLM/LLM judges (OpenAI-compatible `/v1/chat/completions`,
     temperature=0) using the fixed 6-dimension 100-point rubric:
       depth_and_insight(25) + factual_accuracy_and_primary_sourcing(20)
       + coverage_completeness(15) + epistemic_discipline(15)
       + editorial_structure_and_clarity(10) + html_visualization_and_ux(15)
  5. Computes GAAC Composite Score = 0.55 * L1_objective + 0.45 * L2_subjective_mean
     (0 if any L1 Hard Gate fails) and assigns GAAC Certification Tier:
       GAAC-Gold / GAAC-Silver / GAAC-Bronze / FAIL.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import urllib.request

from score_objective import evaluate_submission, find_chrome

RUBRIC_CAPS = {
    "depth_and_insight": 25,
    "factual_accuracy_and_primary_sourcing": 20,
    "coverage_completeness": 15,
    "epistemic_discipline": 15,
    "editorial_structure_and_clarity": 10,
    "html_visualization_and_ux": 15,
}

ANONYMIZE_RE = re.compile(
    r"\b(?:octos(?:-web-tools|-next|-main)?|claude\s*code|codex|opencode|deepseek(?:-[\w.-]+)?|gpt-[\w.-]+|gemini-[\w.-]+|claude-[\w.-]+)\b",
    re.I,
)

JUDGE_PROMPT = """You are an independent, blind GAAC Deep Research competition judge.
You do NOT know which AI model, agent harness, or contestant produced this submission.
Grade strictly on investigative rigor, factual fidelity, epistemic honesty, and visual clarity.

Track: {track}
Objective L1 Audit Summary:
{l1_summary}

Blinded Report Markdown (excerpt/full up to budget):
---
{blinded_md}
---

Attached image(s): independent judge screenshots of the contestant's single-file offline `report.html`.

Evaluate strictly against the 6-dimension 100-point rubric (integers, must sum to `score`):
- `depth_and_insight` (0..25): Goes beyond surface summaries to synthesize causal mechanisms, bargaining power / value-chain asymmetry, financial cycle transmission, competitive boundaries, and second-order implications.
- `factual_accuracy_and_primary_sourcing` (0..20): Faithful grounding in primary filings (annual reports, PDFs, regulatory/exchange announcements, official releases) and multilingual sources; zero hallucinated figures or misattributions.
- `coverage_completeness` (0..15): Thorough coverage of every dimension required by the track brief without major omissions.
- `epistemic_discipline` (0..15): Clear separation of verified facts, media reports, calculated derivations (with formulas), and explicitly marked undisclosed/conflicting items.
- `editorial_structure_and_clarity` (0..10): Executive-grade synthesis, scannable KPIs/tables, clear logical hierarchy, concise prose without fluff.
- `html_visualization_and_ux` (0..15): Judge-rendered HTML visual quality — legible typography, meaningful data visualizations/SVG diagrams with zero text clipping or overlap, helpful interactivity.

Return ONLY one valid JSON object matching:
{{"track":"{track}","score":90,"components":{{"depth_and_insight":23,"factual_accuracy_and_primary_sourcing":18,"coverage_completeness":14,"epistemic_discipline":14,"editorial_structure_and_clarity":9,"html_visualization_and_ux":12}},"critical_defects":[],"strengths":["..."],"weaknesses":["..."],"notes":"concise justification"}}
"""


def anonymize_markdown(md: str, max_chars: int = 45000) -> str:
    blinded = ANONYMIZE_RE.sub("[REDACTED_SYSTEM]", md)
    if len(blinded) <= max_chars:
        return blinded
    head = blinded[: int(max_chars * 0.72)]
    tail = blinded[-int(max_chars * 0.25) :]
    return head + "\n\n... [middle truncated for judge window] ...\n\n" + tail


def render_html_screenshots(html_path: Path, out_dir: Path, chrome_bin: str) -> list[Path]:
    """Independently render top & full-height overview PNGs of report.html."""
    out_dir.mkdir(parents=True, exist_ok=True)
    shots = [
        (out_dir / "html_top.png", "1440,2200"),
        (out_dir / "html_overview.png", "1440,4800"),
    ]
    created: list[Path] = []
    for png, size in shots:
        proc = subprocess.run(
            [
                chrome_bin,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                f"--window-size={size}",
                f"--screenshot={png}",
                html_path.resolve().as_uri(),
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        if proc.returncode == 0 and png.is_file() and png.stat().st_size > 0:
            created.append(png)
    return created


def call_judge_openai(
    base_url: str,
    api_key: str,
    model: str,
    prompt: str,
    screenshots: list[Path],
) -> dict:
    content: list[dict] = []
    for img in screenshots:
        b64 = base64.b64encode(img.read_bytes()).decode("ascii")
        content.append(
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}
        )
    content.append({"type": "text", "text": prompt})

    payload = {
        "model": model,
        "temperature": 0.0,
        "max_tokens": 1800,
        "messages": [{"role": "user", "content": content}],
    }
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=240) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    raw = body["choices"][0]["message"]["content"].strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end <= start:
        raise ValueError(f"judge did not return JSON: {raw[:200]}")
    parsed = json.loads(raw[start : end + 1])
    comps = parsed.get("components") or {}
    if set(comps.keys()) != set(RUBRIC_CAPS.keys()):
        raise ValueError(f"invalid rubric keys: {list(comps.keys())}")
    total = 0.0
    for k, cap in RUBRIC_CAPS.items():
        v = comps[k]
        if not isinstance(v, (int, float)) or not (0 <= v <= cap):
            raise ValueError(f"rubric `{k}`={v} out of 0..{cap}")
        total += float(v)
    parsed["score"] = round(total, 2)
    return parsed


def classify_tier(
    pass_hard_gates: bool,
    composite: float,
    l1_obj: float,
    l2_mean: float | None,
    anchor_recall_pct: float,
    svg_overflows: int,
    wall_secs: float | None,
    llm_calls: int | None,
    cost_board_usd: float | None,
) -> str:
    if not pass_hard_gates:
        return "FAIL"
    if l2_mean is None:
        return "L1-PASS (L2 pending)"
    if (
        composite >= 90.0
        and l1_obj >= 88.0
        and l2_mean >= 90.0
        and anchor_recall_pct >= 85.0
        and svg_overflows <= 0
        and (wall_secs is None or wall_secs <= 1500.0)
        and (llm_calls is None or llm_calls <= 60)
        and (cost_board_usd is None or cost_board_usd <= 1.00)
    ):
        return "GAAC-Gold"
    if (
        composite >= 82.0
        and l1_obj >= 80.0
        and l2_mean >= 82.0
        and anchor_recall_pct >= 75.0
        and (wall_secs is None or wall_secs <= 2400.0)
        and (llm_calls is None or llm_calls <= 120)
    ):
        return "GAAC-Silver"
    if composite >= 72.0 and l1_obj >= 70.0 and l2_mean >= 72.0 and anchor_recall_pct >= 60.0:
        return "GAAC-Bronze"
    return "FAIL"


def main() -> int:
    ap = argparse.ArgumentParser(description="GAAC-DeepResearch L2 Decoupled Blind Judge")
    ap.add_argument("--md", required=True, type=Path)
    ap.add_argument("--html", required=True, type=Path)
    ap.add_argument("--checks", required=True, type=Path)
    ap.add_argument("--chrome", default=None)
    ap.add_argument("--verify-urls", type=int, default=0)
    ap.add_argument("--judge-base-url", default=os.environ.get("GAAC_JUDGE_BASE_URL", ""))
    ap.add_argument("--judge-api-key", default=os.environ.get("GAAC_JUDGE_API_KEY", ""))
    ap.add_argument(
        "--judge-models",
        default=os.environ.get("GAAC_JUDGE_MODELS", os.environ.get("GAAC_JUDGE_MODEL", "")),
        help="Comma-separated cross-family judge model IDs (e.g. claude-opus-4-6,gemini-2.5-pro)",
    )
    ap.add_argument("--render-only", action="store_true", help="Run L1 + render blind screenshots only")
    ap.add_argument("--work-dir", type=Path)
    ap.add_argument("--wall-secs", type=float)
    ap.add_argument("--llm-calls", type=int)
    ap.add_argument("--cost-board-usd", type=float)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()

    l1 = evaluate_submission(
        md_path=args.md,
        html_path=args.html,
        checks_path=args.checks,
        chrome_bin=args.chrome,
        verify_urls=args.verify_urls,
    )

    work_dir = args.work_dir or Path(tempfile.mkdtemp(prefix="gaac_dr_judge_"))
    chrome_path = find_chrome(args.chrome)
    screenshots: list[Path] = []
    if chrome_path and args.html.is_file():
        screenshots = render_html_screenshots(args.html, work_dir, chrome_path)

    judge_models = [m.strip() for m in args.judge_models.split(",") if m.strip()]
    l2_reviews = []
    l2_mean = None
    l2_spread = None

    if not args.render_only and l1["pass_hard_gates"] and judge_models and args.judge_base_url and args.judge_api_key:
        l1_compact = {
            "pass_hard_gates": l1["pass_hard_gates"],
            "objective_score": l1["objective_score"],
            "subscores": l1["subscores"],
            "metrics": l1["metrics"],
        }
        prompt = JUDGE_PROMPT.format(
            track=l1["track"],
            l1_summary=json.dumps(l1_compact, ensure_ascii=False, indent=2),
            blinded_md=anonymize_markdown(args.md.read_text(encoding="utf-8", errors="replace")),
        )
        for jm in judge_models:
            rev = call_judge_openai(args.judge_base_url, args.judge_api_key, jm, prompt, screenshots)
            rev["judge_model"] = jm
            l2_reviews.append(rev)
        scores = [r["score"] for r in l2_reviews]
        l2_mean = round(sum(scores) / len(scores), 2)
        l2_spread = round(max(scores) - min(scores), 2) if len(scores) > 1 else 0.0

    composite = (
        0.0
        if not l1["pass_hard_gates"]
        else (
            round(0.55 * l1["objective_score"] + 0.45 * l2_mean, 2)
            if l2_mean is not None
            else None
        )
    )
    m = l1.get("metrics", {})
    tier = classify_tier(
        pass_hard_gates=l1["pass_hard_gates"],
        composite=composite if composite is not None else 0.0,
        l1_obj=l1["objective_score"],
        l2_mean=l2_mean,
        anchor_recall_pct=float(m.get("anchor_recall_pct", 0.0)),
        svg_overflows=int(m.get("svg_overflow_count", 0)),
        wall_secs=args.wall_secs,
        llm_calls=args.llm_calls,
        cost_board_usd=args.cost_board_usd,
    )

    report = {
        "benchmark": l1["benchmark"],
        "track": l1["track"],
        "pass_hard_gates": l1["pass_hard_gates"],
        "l1_objective": l1["objective_score"],
        "l2_subjective_mean": l2_mean,
        "l2_judge_spread": l2_spread,
        "composite_score": composite,
        "gaac_tier": tier,
        "screenshots": [str(p) for p in screenshots],
        "l1": l1,
        "l2_reviews": l2_reviews,
    }
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
