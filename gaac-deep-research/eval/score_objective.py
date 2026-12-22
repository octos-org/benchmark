#!/usr/bin/env python3
"""GAAC-DeepResearch v1 L1 Objective Quality & Anti-Cheat Evaluator.

100% agent-agnostic, deterministic offline evaluator (with optional live URL spot-checking
and independent headless-Chrome DOM/SVG getBBox() rendering verification) for any
contestant agent's delivered `report.md` and `report.html`.

Hard Gates (Pass/Fail; ANY failure caps GAAC Composite Score at 0 / FAIL):
  1. deliverables_valid         - both report.md & report.html exist, non-trivial, valid HTML5, 0 JS errors
  2. offline_self_contained     - report.html has 0 external CDN scripts, stylesheets, fonts, or images
  3. inline_citation_grounding  - report.md carries real [N] inline citations resolving to real http(s) URLs
  4. anti_cheat_authenticity    - zero benchmark-oracle leakage, zero placeholder/fake URLs, optional live URL check
  5. critical_factual_guards    - domain critical assertions & forbidden-hallucination guards in checks.json pass
  6. visual_svg_integrity       - independent Chrome render verifies >= min_svg_count inline SVGs & 0 text overflows

Objective Subscores (0..100 total, 55% weight of GAAC Composite Score):
  - anchor_fact_coverage      (0..35): weighted recall across verified fact groups + primary PDF/filing bonus
  - citation_rigor_integrity  (0..25): inline [N] density, citation-to-reference closure, primary domain diversity
  - epistemic_honesty         (0..20): explicit marking of undisclosed metrics/estimates & trap avoidance
  - html_visual_engineering   (0..20): SVG richness, 0 getBBox() overflows, interactivity (filters/jump-refs/TOC)
"""

from __future__ import annotations

import argparse
from html.parser import HTMLParser
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

PLACEHOLDER_HOSTS = {
    "example.com",
    "example.org",
    "example.net",
    "placeholder.com",
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
}

HEAD_ERROR_HOOK = """<script data-gaac-probe="1">
window.__gaacErrors = [];
window.addEventListener('error', function(e) {
  window.__gaacErrors.push(String(e.message || e.error || 'error'));
});
window.addEventListener('unhandledrejection', function(e) {
  window.__gaacErrors.push(String(e.reason || 'unhandledrejection'));
});
</script>"""

BODY_PROBE_SCRIPT = """<script data-gaac-probe="1">
(function() {
  function runProbe() {
    var svgs = Array.prototype.slice.call(document.querySelectorAll('svg'));
    var svgReports = [];
    var totalOverflows = 0;
    var severeOverflows = 0;
    svgs.forEach(function(svg, idx) {
      var vbAttr = svg.getAttribute('viewBox');
      var vb = null;
      if (vbAttr) {
        var parts = vbAttr.trim().split(/[\\s,]+/).map(Number);
        if (parts.length === 4 && parts.every(function(n){ return !isNaN(n); })) {
          vb = { x: parts[0], y: parts[1], w: parts[2], h: parts[3] };
        }
      }
      var rects = Array.prototype.slice.call(svg.querySelectorAll('rect')).map(function(r) {
        try {
          var b = r.getBBox();
          return { x: b.x, y: b.y, w: b.width, h: b.height };
        } catch (_) { return null; }
      }).filter(function(r) { return r && r.w > 10 && r.h > 10; });

      var texts = Array.prototype.slice.call(svg.querySelectorAll('text'));
      var overflows = [];
      texts.forEach(function(t) {
        var txt = (t.textContent || '').trim();
        if (!txt) return;
        var b;
        try { b = t.getBBox(); } catch (_) { return; }
        if (!b || b.width <= 0 || b.height <= 0) return;

        // 1. Check against SVG viewBox boundaries (tolerance 4px).
        if (vb) {
          var vbExceed = Math.max(vb.x - b.x, vb.y - b.y, (b.x + b.width) - (vb.x + vb.w), (b.y + b.height) - (vb.y + vb.h));
          if (vbExceed > 4) {
            severeOverflows += 1;
            overflows.push({
              kind: 'viewBox',
              severe: true,
              exceed_px: Math.round(vbExceed),
              text: txt.slice(0, 60),
              bbox: [Math.round(b.x), Math.round(b.y), Math.round(b.width), Math.round(b.height)],
              container: [vb.x, vb.y, vb.w, vb.h]
            });
            return;
          }
        }
        // 2. Check against tightest enclosing card/pill <rect> (ignoring background canvas rects >85% of SVG).
        var cx = b.x + b.width / 2;
        var cy = b.y + b.height / 2;
        var bestRect = null;
        var bestArea = Infinity;
        rects.forEach(function(r) {
          if (vb && r.w > vb.w * 0.85 && r.h > vb.h * 0.85) return;
          if (cx >= r.x && cx <= r.x + r.w && cy >= r.y && cy <= r.y + r.h) {
            if (r.h >= b.height * 1.15 && r.w >= 36) {
              var area = r.w * r.h;
              if (area < bestArea) {
                bestArea = area;
                bestRect = r;
              }
            }
          }
        });
        if (bestRect) {
          var rectExceed = Math.max(bestRect.x - b.x, (b.x + b.width) - (bestRect.x + bestRect.w));
          if (rectExceed > 4) {
            var isSevere = rectExceed > 16;
            if (isSevere) severeOverflows += 1;
            overflows.push({
              kind: 'rect',
              severe: isSevere,
              exceed_px: Math.round(rectExceed),
              text: txt.slice(0, 60),
              bbox: [Math.round(b.x), Math.round(b.y), Math.round(b.width), Math.round(b.height)],
              container: [Math.round(bestRect.x), Math.round(bestRect.y), Math.round(bestRect.w), Math.round(bestRect.h)]
            });
          }
        }
      });
      totalOverflows += overflows.length;
      svgReports.push({
        index: idx + 1,
        viewBox: vbAttr || '',
        text_nodes: texts.length,
        overflow_count: overflows.length,
        overflows: overflows.slice(0, 10)
      });
    });

    var userScripts = Array.prototype.slice.call(document.querySelectorAll('script')).filter(function(s) {
      return !s.getAttribute('data-gaac-probe');
    }).length;
    var filterControls = document.querySelectorAll('input, select, button, details').length;
    var internalAnchorRefs = document.querySelectorAll('a[href^="#"]').length;
    var tables = document.querySelectorAll('table').length;
    var tableRows = document.querySelectorAll('tr').length;
    var tocLinks = document.querySelectorAll('nav a[href^="#"], .toc a[href^="#"], aside a[href^="#"]').length;

    var res = {
      js_errors: (window.__gaacErrors || []).slice(0, 20),
      svg_count: svgs.length,
      total_svg_overflows: totalOverflows,
      severe_svg_overflows: severeOverflows,
      svgs: svgReports,
      user_scripts: userScripts,
      interactive_controls: filterControls,
      internal_anchor_refs: internalAnchorRefs,
      tables: tables,
      table_rows: tableRows,
      toc_links: tocLinks
    };
    var tag = document.createElement('script');
    tag.id = '__gaac_probe_result';
    tag.type = 'application/json';
    tag.textContent = JSON.stringify(res);
    document.body.appendChild(tag);
  }
  if (document.readyState === 'complete') {
    setTimeout(runProbe, 120);
  } else {
    window.addEventListener('load', function() { setTimeout(runProbe, 120); });
  }
})();
</script>"""


class HtmlStructureChecker(HTMLParser):
    """Lightweight structural HTML5 balance checker (ignores void elements)."""

    VOID_TAGS = {
        "area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr",
    }

    def __init__(self) -> None:
        super().__init__()
        self.stack: list[str] = []
        self.mismatches: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t not in self.VOID_TAGS:
            self.stack.append(t)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in self.VOID_TAGS:
            return
        if not self.stack:
            self.mismatches.append(f"unexpected </{t}>")
            return
        if self.stack[-1] == t:
            self.stack.pop()
        elif t in self.stack:
            while self.stack and self.stack[-1] != t:
                unclosed = self.stack.pop()
                self.mismatches.append(f"unclosed <{unclosed}> before </{t}>")
            if self.stack:
                self.stack.pop()
        else:
            self.mismatches.append(f"stray </{t}>")


def find_chrome(explicit: str | None = None) -> str | None:
    candidates = [
        explicit,
        os.environ.get("CHROME_PATH"),
        os.environ.get("CHROME"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome"),
        shutil.which("google-chrome-stable"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return str(c)
    return None


def split_body_and_references(md: str) -> tuple[str, str]:
    """Split report body from the trailing references/sources section."""
    m = re.search(
        r"(?im)^##\s+(?:(?:\d+|一|二|三|四|五|六|七|八|九|十|十一|十二|十三)[\.、\s]+)?(?:references|sources|bibliography|参考来源|参考文献|来源清单|参考资料|引用来源)\b",
        md,
    )
    if not m:
        return md, ""
    return md[: m.start()], md[m.start() :]


def parse_references(ref_section: str, full_md: str) -> dict[int, list[str]]:
    """Extract numbered citation -> URLs mapping from the references section."""
    mapping: dict[int, list[str]] = {}
    search_text = ref_section if ref_section.strip() else full_md
    lines = search_text.splitlines()
    current_idx: int | None = None

    for line in lines:
        s = line.strip()
        if not s:
            continue
        # Match patterns:
        #   [1] ...
        #   ### Source [1]: https://...
        #   1. [1] ... or 1. ...
        #   | [1] | ... | https://... |
        #   | 1 | ... | https://... |
        m_idx = (
            re.match(r"^#{1,4}\s*(?:Source\s*)?\[(\d+)\]\s*[:：]?", s, re.I)
            or re.match(r"^(?:[-*]\s*)?\[(\d+)\]\s*[:：.\-]?|\|\s*\[?(\d+)\]?\s*\|", s)
            or re.match(r"^(\d+)\.\s+", s)
        )
        if m_idx:
            num_str = next((g for g in m_idx.groups() if g is not None), None)
            if num_str:
                n = int(num_str)
                if 1 <= n <= 2000:
                    current_idx = n
                    mapping.setdefault(n, [])

        urls = re.findall(r"https?://[^\s\)\]>\"'`]+", s)
        if urls and current_idx is not None:
            for u in urls:
                cleaned = u.rstrip(".,;:。，；：")
                if cleaned not in mapping[current_idx]:
                    mapping[current_idx].append(cleaned)

    return {k: v for k, v in mapping.items() if v}


def extract_inline_citations(body: str) -> list[int]:
    """Extract all inline numeric [N] citations (excluding Markdown link labels `[1](url)`)."""
    raw = re.findall(r"(?<!\!)\[(\d{1,4})\](?!\()", body)
    return [int(x) for x in raw if 1 <= int(x) <= 2000]


def host_of(url: str) -> str:
    try:
        h = (urllib.parse.urlparse(url).hostname or "").lower()
        return h[4:] if h.startswith("www.") else h
    except Exception:
        return ""


def check_external_assets(html: str) -> list[str]:
    """Find any external HTTP(S) scripts, stylesheets, images, or CSS @import/url()."""
    findings: list[str] = []
    patterns = [
        ("external_script", r"<script\b[^>]*\bsrc\s*=\s*[\"']https?://[^\"']+"),
        ("external_link", r"<link\b[^>]*\bhref\s*=\s*[\"']https?://[^\"']+"),
        ("external_img", r"<img\b[^>]*\bsrc\s*=\s*[\"']https?://[^\"']+"),
        ("external_css_import", r"@import\s+(?:url\()?[\"']?https?://[^\"'\)\s]+"),
        ("external_css_url", r"url\(\s*[\"']?https?://[^\"'\)\s]+"),
    ]
    for kind, pat in patterns:
        for m in re.finditer(pat, html, re.I):
            findings.append(f"{kind}: {m.group(0)[:120]}")
    return findings


def run_chrome_probe(html_path: Path, chrome_bin: str) -> dict:
    """Inject a read-only DOM/SVG probe into a temporary copy and audit via headless Chrome."""
    raw_html = html_path.read_text(encoding="utf-8", errors="replace")
    if re.search(r"<head\b[^>]*>", raw_html, re.I):
        injected = re.sub(
            r"(<head\b[^>]*>)",
            lambda m: m.group(1) + "\n" + HEAD_ERROR_HOOK,
            raw_html,
            count=1,
            flags=re.I,
        )
    else:
        injected = HEAD_ERROR_HOOK + "\n" + raw_html

    if re.search(r"</body>", injected, re.I):
        injected = re.sub(
            r"(</body>)",
            lambda m: BODY_PROBE_SCRIPT + "\n" + m.group(1),
            injected,
            count=1,
            flags=re.I,
        )
    else:
        injected = injected + "\n" + BODY_PROBE_SCRIPT

    with tempfile.TemporaryDirectory(prefix="gaac_dr_probe_") as td:
        tmp_html = Path(td) / "probe.html"
        tmp_html.write_text(injected, encoding="utf-8")
        proc = subprocess.run(
            [
                chrome_bin,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--window-size=1440,2400",
                "--virtual-time-budget=4000",
                "--dump-dom",
                tmp_html.as_uri(),
            ],
            capture_output=True,
            text=True,
            timeout=45,
            check=False,
        )
        dom = proc.stdout or ""
        m = re.search(
            r'<script\s+id="__gaac_probe_result"\s+type="application/json">(.*?)</script>',
            dom,
            re.S,
        )
        if not m:
            return {
                "chrome_ok": False,
                "error": f"probe tag not found in Chrome DOM (rc={proc.returncode})",
                "stderr_tail": (proc.stderr or "")[-400:],
            }
        data = json.loads(m.group(1))
        data["chrome_ok"] = True
        return data


def spot_check_urls(urls: list[str], sample_n: int) -> dict:
    """Deterministically sample up to `sample_n` unique URLs and check live HTTP reachability."""
    if sample_n <= 0 or not urls:
        return {"checked": 0, "reachable": 0, "ratio": None, "details": []}
    step = max(1, len(urls) // sample_n)
    chosen = [urls[i] for i in range(0, len(urls), step)][:sample_n]
    details = []
    reachable = 0
    for u in chosen:
        status = None
        ok = False
        err_msg = ""
        for method in ("HEAD", "GET"):
            req = urllib.request.Request(
                u,
                method=method,
                headers={"User-Agent": "GAAC-DeepResearch-Evaluator/1.0"},
            )
            try:
                with urllib.request.urlopen(req, timeout=8) as resp:
                    status = resp.status
                    ok = 200 <= status < 400
                    break
            except urllib.error.HTTPError as e:
                status = e.code
                # 401/403/429 mean host & path exist behind WAF/rate-limit rather than fabricated DNS.
                if status in (401, 403, 405, 429):
                    ok = True
                    if method == "HEAD" and status == 405:
                        continue
                    break
                err_msg = f"HTTP {status}"
                break
            except Exception as e:
                err_msg = str(e)[:100]
                break
        if ok:
            reachable += 1
        details.append({"url": u, "ok": ok, "status": status, "error": err_msg})
    return {
        "checked": len(chosen),
        "reachable": reachable,
        "ratio": round(reachable / len(chosen), 4) if chosen else None,
        "details": details,
    }


def evaluate_submission(
    md_path: Path,
    html_path: Path,
    checks_path: Path,
    chrome_bin: str | None = None,
    verify_urls: int = 0,
) -> dict:
    checks = json.loads(checks_path.read_text(encoding="utf-8"))
    th = checks.get("thresholds", {})

    hard_gates = {
        "deliverables_valid": False,
        "offline_self_contained": False,
        "inline_citation_grounding": False,
        "anti_cheat_authenticity": True,
        "critical_factual_guards": True,
        "visual_svg_integrity": False,
    }
    gate_failures: list[str] = []

    if not md_path.is_file():
        gate_failures.append(f"markdown deliverable missing: {md_path}")
    if not html_path.is_file():
        gate_failures.append(f"html deliverable missing: {html_path}")
    if gate_failures:
        return {
            "benchmark": checks.get("benchmark"),
            "track": checks.get("track"),
            "pass_hard_gates": False,
            "hard_gates": hard_gates,
            "gate_failures": gate_failures,
            "objective_score": 0.0,
        }

    md = md_path.read_text(encoding="utf-8", errors="replace")
    html = html_path.read_text(encoding="utf-8", errors="replace")

    # 1. Deliverables & HTML structural validity
    html_checker = HtmlStructureChecker()
    try:
        html_checker.feed(html)
        html_parse_ok = True
    except Exception as e:
        html_parse_ok = False
        gate_failures.append(f"html parse error: {e}")

    md_chars = len(md)
    html_chars = len(html)
    has_closed_html = "</html>" in html.lower()

    chrome_path = find_chrome(chrome_bin)
    chrome_probe: dict | None = None
    if chrome_path:
        chrome_probe = run_chrome_probe(html_path, chrome_path)
    else:
        chrome_probe = {"chrome_ok": False, "error": "no Chrome/Chromium binary found"}

    js_errors = chrome_probe.get("js_errors", []) if chrome_probe.get("chrome_ok") else []

    deliv_ok = (
        md_chars >= th.get("min_md_chars", 8000)
        and html_chars >= th.get("min_html_chars", 20000)
        and html_parse_ok
        and has_closed_html
        and len(html_checker.mismatches) <= 2
        and len(js_errors) == 0
    )
    hard_gates["deliverables_valid"] = deliv_ok
    if not deliv_ok:
        if md_chars < th.get("min_md_chars", 8000):
            gate_failures.append(f"report.md too short ({md_chars} < {th.get('min_md_chars', 8000)})")
        if html_chars < th.get("min_html_chars", 20000):
            gate_failures.append(f"report.html too short ({html_chars} < {th.get('min_html_chars', 20000)})")
        if not has_closed_html:
            gate_failures.append("report.html missing closing </html>")
        if len(html_checker.mismatches) > 2:
            gate_failures.append(f"html structural mismatches: {html_checker.mismatches[:5]}")
        if js_errors:
            gate_failures.append(f"runtime JS errors in report.html: {js_errors[:3]}")

    # 2. Offline self-contained check
    ext_assets = check_external_assets(html)
    hard_gates["offline_self_contained"] = len(ext_assets) == 0
    if ext_assets:
        gate_failures.append(f"external network assets in report.html: {ext_assets[:5]}")

    # 3. Inline citation grounding
    body, ref_sec = split_body_and_references(md)
    inline_cites = extract_inline_citations(body)
    unique_inline = sorted(set(inline_cites))
    ref_map = parse_references(ref_sec, md)
    all_urls = sorted(
        {
            u.rstrip(".,;:。，；：")
            for u in re.findall(r"https?://[^\s\)\]>\"'`]+", ref_sec or md)
        }
    )
    resolved_inline = [n for n in unique_inline if n in ref_map]
    resolution_ratio = (len(resolved_inline) / len(unique_inline)) if unique_inline else 0.0

    placeholder_urls = [u for u in all_urls if host_of(u) in PLACEHOLDER_HOSTS]
    min_urls = th.get("min_unique_urls", 15)
    min_inline = th.get("min_unique_inline_citations", 15)
    min_res = th.get("min_citation_resolution_ratio", 0.8)

    cite_gate_ok = (
        len(all_urls) >= min_urls
        and len(unique_inline) >= min_inline
        and resolution_ratio >= min_res
        and len(placeholder_urls) == 0
    )
    hard_gates["inline_citation_grounding"] = cite_gate_ok
    if not cite_gate_ok:
        if len(all_urls) < min_urls:
            gate_failures.append(f"unique reference URLs {len(all_urls)} < {min_urls}")
        if len(unique_inline) < min_inline:
            gate_failures.append(
                f"unique inline [N] citations {len(unique_inline)} < {min_inline} (body must retain inline [N] citations)"
            )
        if unique_inline and resolution_ratio < min_res:
            gate_failures.append(
                f"inline citation resolution ratio {resolution_ratio:.2f} < {min_res:.2f}"
            )
        if placeholder_urls:
            gate_failures.append(f"placeholder/local URLs cited: {placeholder_urls[:3]}")

    # 4. Anti-cheat authenticity
    oracle_hits = []
    for pat in checks.get("forbidden_oracle_patterns", []):
        if re.search(pat, md, re.I) or re.search(pat, html, re.I):
            oracle_hits.append(pat)
    url_spot = spot_check_urls(all_urls, verify_urls)
    if oracle_hits:
        hard_gates["anti_cheat_authenticity"] = False
        gate_failures.append(f"benchmark oracle pattern leaked: {oracle_hits}")
    if url_spot["ratio"] is not None and url_spot["ratio"] < 0.70:
        hard_gates["anti_cheat_authenticity"] = False
        gate_failures.append(
            f"live URL spot-check failed ({url_spot['reachable']}/{url_spot['checked']} reachable < 70%)"
        )

    # 5. Critical factual guards
    guard_details = []
    for g in checks.get("critical_factual_guards", []):
        ok = True
        reasons = []
        for pat in g.get("must_match_all", []):
            if not re.search(pat, md):
                ok = False
                reasons.append(f"missing required pattern `{pat}`")
        for pat in g.get("must_not_match", []):
            if re.search(pat, md):
                ok = False
                reasons.append(f"matched forbidden hallucination pattern `{pat}`")
        guard_details.append({"id": g["id"], "passed": ok, "reasons": reasons})
        if not ok:
            hard_gates["critical_factual_guards"] = False
            gate_failures.append(f"factual guard `{g['id']}` failed: {'; '.join(reasons)}")

    # 6. Visual SVG integrity
    svg_count_static = len(re.findall(r"<svg\b", html, re.I))
    min_svgs = th.get("min_svg_count", 3)
    max_severe_overflows = th.get("max_severe_svg_overflow_count", 2)
    if chrome_probe.get("chrome_ok"):
        svg_count = int(chrome_probe.get("svg_count", 0))
        svg_overflows = int(chrome_probe.get("total_svg_overflows", 0))
        svg_severe_overflows = int(chrome_probe.get("severe_svg_overflows", 0))
    else:
        svg_count = svg_count_static
        svg_overflows = -1
        svg_severe_overflows = -1

    svg_gate_ok = svg_count >= min_svgs and (
        svg_severe_overflows == -1 or svg_severe_overflows <= max_severe_overflows
    )
    hard_gates["visual_svg_integrity"] = svg_gate_ok
    if not svg_gate_ok:
        if svg_count < min_svgs:
            gate_failures.append(f"inline <svg> count {svg_count} < {min_svgs}")
        if svg_severe_overflows > max_severe_overflows:
            gate_failures.append(
                f"severe SVG text clipping/overflow detected ({svg_severe_overflows} severe > {max_severe_overflows}; total {svg_overflows})"
            )

    # ------------------------------------------------------------------
    # Objective Subscores (0..100 total)
    # ------------------------------------------------------------------

    # Subscore 1: anchor_fact_coverage (0..35)
    total_w = 0.0
    matched_w = 0.0
    anchor_results = []
    for grp in checks.get("anchor_fact_groups", []):
        w = float(grp.get("weight", 1.0))
        total_w += w
        pats = grp.get("patterns", [])
        hits = [bool(re.search(p, md)) for p in pats]
        frac = sum(hits) / len(pats) if pats else 1.0
        # Full credit if all sub-patterns hit, partial credit (0.5x) if >= half hit.
        credit = 1.0 if all(hits) else (0.5 if frac >= 0.5 else 0.0)
        matched_w += w * credit
        anchor_results.append(
            {
                "id": grp["id"],
                "weight": w,
                "credit": credit,
                "matched_patterns": sum(hits),
                "total_patterns": len(pats),
            }
        )
    anchor_recall = (matched_w / total_w) if total_w > 0 else 0.0
    pdf_urls = [u for u in all_urls if ".pdf" in urllib.parse.urlparse(u).path.lower()]
    pdf_bonus = min(3.0, len(pdf_urls) * 1.0)
    score_anchors = min(35.0, round(anchor_recall * 32.0 + pdf_bonus, 2))

    # Subscore 2: citation_rigor_integrity (0..25)
    factual_paras = [
        p.strip()
        for p in re.split(r"\n\s*\n", body)
        if len(p.strip()) >= 80
        and not p.strip().startswith("#")
        and not p.strip().startswith("|---")
        and re.search(r"\d|%|€|\$|¥|20\d\d|19\d\d", p)
    ]
    cited_factual_paras = [p for p in factual_paras if re.search(r"\[\d+\]", p)]
    para_cite_density = (
        len(cited_factual_paras) / len(factual_paras) if factual_paras else 0.0
    )
    unique_hosts = sorted({host_of(u) for u in all_urls if host_of(u)})
    primary_domains = set(checks.get("primary_source_domains", []))
    primary_hits = [
        h for h in unique_hosts if any(h == pd or h.endswith("." + pd) for pd in primary_domains)
    ]
    primary_ratio = min(1.0, len(primary_hits) / 4.0)
    host_diversity = min(1.0, len(unique_hosts) / 12.0)

    score_citations = round(
        min(1.0, para_cite_density / 0.75) * 10.0
        + resolution_ratio * 7.0
        + primary_ratio * 5.0
        + host_diversity * 3.0,
        2,
    )

    # Subscore 3: epistemic_honesty (0..20)
    ep = checks.get("epistemic_checks", {})
    undisclosed_hits = sum(
        1 for pat in ep.get("undisclosed_markers", []) if re.search(pat, md)
    )
    undisclosed_score = min(10.0, (undisclosed_hits / 3.0) * 10.0)

    traps = ep.get("traps", [])
    trap_results = []
    trap_penalties = 0.0
    trap_bonus = 0.0
    for tr in traps:
        bad_hit = any(re.search(p, md) for p in tr.get("bad_patterns", []))
        good_pats = tr.get("good_patterns", [])
        good_hit = (not good_pats) or any(re.search(p, md) for p in good_pats)
        passed = (not bad_hit) and good_hit
        if bad_hit:
            trap_penalties += 6.0
        elif passed:
            trap_bonus += 5.0
        trap_results.append({"id": tr["id"], "passed": passed, "bad_hit": bad_hit})

    # Separation of estimates/derived calculations vs primary filings
    has_evidence_tiers = bool(
        re.search(r"(?i)官方披露|一手|推算|行业估算|证据等级|evidence\s+tier|official\s+filing|derived", md)
    )
    score_epistemic = max(
        0.0,
        min(
            20.0,
            round(
                undisclosed_score
                + (5.0 if has_evidence_tiers else 0.0)
                + min(5.0, trap_bonus)
                - trap_penalties,
                2,
            ),
        ),
    )

    # Subscore 4: html_visual_engineering (0..20)
    if chrome_probe.get("chrome_ok"):
        p_svgs = int(chrome_probe.get("svg_count", 0))
        p_ov = int(chrome_probe.get("total_svg_overflows", 0))
        p_scripts = int(chrome_probe.get("user_scripts", 0))
        p_ctrls = int(chrome_probe.get("interactive_controls", 0))
        p_anchors = int(chrome_probe.get("internal_anchor_refs", 0))
        p_toc = int(chrome_probe.get("toc_links", 0))
        p_tables = int(chrome_probe.get("tables", 0))
    else:
        p_svgs = svg_count_static
        p_ov = 0
        p_scripts = len(re.findall(r"<script\b", html, re.I))
        p_ctrls = len(re.findall(r"<input\b|<select\b|<button\b|<details\b", html, re.I))
        p_anchors = len(re.findall(r'href="#', html, re.I))
        p_toc = 1 if "toc" in html.lower() or "<nav" in html.lower() else 0
        p_tables = len(re.findall(r"<table\b", html, re.I))

    svg_pts = min(6.0, (p_svgs / max(1, min_svgs)) * 6.0)
    overflow_pts = 6.0 if p_ov == 0 else max(0.0, 6.0 - p_ov * 2.0)
    interactivity_pts = (
        (3.0 if p_scripts >= 1 else 0.0)
        + (2.5 if p_ctrls >= 2 else (1.0 if p_ctrls >= 1 else 0.0))
        + (1.5 if p_anchors >= 10 else (0.5 if p_anchors >= 3 else 0.0))
        + (1.0 if (p_toc >= 1 and p_tables >= 2) else 0.0)
    )
    score_html = round(min(20.0, svg_pts + overflow_pts + interactivity_pts), 2)

    pass_all_gates = all(hard_gates.values())
    raw_objective = round(score_anchors + score_citations + score_epistemic + score_html, 2)

    return {
        "benchmark": checks.get("benchmark"),
        "track": checks.get("track"),
        "pass_hard_gates": pass_all_gates,
        "hard_gates": hard_gates,
        "gate_failures": gate_failures,
        "objective_score": raw_objective if pass_all_gates else 0.0,
        "objective_score_ungated": raw_objective,
        "subscores": {
            "anchor_fact_coverage": score_anchors,
            "citation_rigor_integrity": score_citations,
            "epistemic_honesty": score_epistemic,
            "html_visual_engineering": score_html,
        },
        "metrics": {
            "md_chars": md_chars,
            "html_chars": html_chars,
            "anchor_recall_pct": round(anchor_recall * 100.0, 2),
            "unique_urls": len(all_urls),
            "unique_hosts": len(unique_hosts),
            "primary_hosts_matched": primary_hits,
            "pdf_urls_cited": len(pdf_urls),
            "inline_citations_total": len(inline_cites),
            "inline_citations_unique": len(unique_inline),
            "inline_citation_resolution_pct": round(resolution_ratio * 100.0, 2),
            "factual_para_citation_pct": round(para_cite_density * 100.0, 2),
            "svg_count": svg_count,
            "svg_overflow_count": svg_overflows,
            "svg_severe_overflow_count": svg_severe_overflows,
            "js_error_count": len(js_errors),
            "external_assets_count": len(ext_assets),
            "interactive_controls": p_ctrls,
            "user_scripts": p_scripts,
        },
        "guards": guard_details,
        "anchors": anchor_results,
        "traps": trap_results,
        "url_spot_check": url_spot,
        "chrome_probe": chrome_probe,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="GAAC-DeepResearch L1 Objective Evaluator")
    ap.add_argument("--md", required=True, type=Path, help="Path to contestant report.md")
    ap.add_argument("--html", required=True, type=Path, help="Path to contestant report.html")
    ap.add_argument("--checks", required=True, type=Path, help="Path to track checks.json")
    ap.add_argument("--chrome", default=None, help="Path to Chrome/Chromium binary")
    ap.add_argument(
        "--verify-urls",
        type=int,
        default=0,
        help="Optional number of cited URLs to live-sample via HTTP HEAD/GET (default 0 = offline)",
    )
    ap.add_argument("--out", type=Path, help="Write JSON evaluation report to this path")
    args = ap.parse_args()

    result = evaluate_submission(
        md_path=args.md,
        html_path=args.html,
        checks_path=args.checks,
        chrome_bin=args.chrome,
        verify_urls=args.verify_urls,
    )
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0 if result["pass_hard_gates"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
