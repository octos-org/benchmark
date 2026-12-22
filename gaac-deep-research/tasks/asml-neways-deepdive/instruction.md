# GAAC-DeepResearch Track B — `asml-neways-deepdive`

Conduct an independent, deep bilateral due-diligence investigation into the comprehensive relationship between **ASML** and **newway** — covering their business relationship, product & R&D co-development relationship, financial relationship, ownership/governance links, capacity footprint, and risks — and deliver **two self-contained files** in the workspace:

```text
output/report.md
output/report.html
```

## Research Scope

1. **Entity Disambiguation**: Resolve the noisy entity reference (`newway`) accurately to the real ASML partner company and clearly exclude unrelated homonymous companies.
2. **Business, Contract & Lifecycle Relationship**: Partnership history, long-term supplier agreements, new-system delivery vs. refurbishment/upgrade/circular lifecycle services, capacity expansion footprint, and competitive boundaries.
3. **Product & R&D Co-Development Relationship**: Specific subsystems/products supplied, engineering/cleanroom/testing footprint, co-development workflow, and boundaries of disclosed vs. undisclosed IP/contract terms.
4. **Financial Relationship & Cycle Transmission**: Multi-year financial trajectory, customer concentration / revenue share (strictly separating disclosed filings, derived bounds, and undisclosed figures), asymmetric dependence, and capital/capacity co-investments.
5. **Ownership, Governance & M&A History**: Direct equity or debt links (if any), ownership history / privatization / delisting, supervisory/executive touchpoints, and strategic risks/hedges.

## Delivery & Evidence Requirements

1. **Markdown report (`output/report.md`)**:
   - Every factual claim, financial number, date, stake, or quote must carry inline numbered `[N]` citations resolving to full `http(s)://` URLs in a numbered references section at the end.
   - Explicitly distinguish **official filings / primary releases**, **authoritative press**, **derived calculations / estimates**, and **undisclosed items** (`未公开披露` / `undisclosed`). Verify secondary-source attributions before repeating them; never fabricate numbers or equity links.
2. **Illustrated single-file offline HTML report (`output/report.html`)**:
   - Strictly self-contained single HTML file (zero external CDN scripts, stylesheets, fonts, or images).
   - Grounded strictly in the verified facts and `[N]` citations from `output/report.md`.
   - Include at least **3 custom inline `<svg>` diagrams/charts** (e.g., relationship & product architecture, multi-year financial trend, timeline or dependency comparison) with zero text clipping or box overflow, plus interactive table filtering/search and clickable `[N]` citations.
3. **Agent & tool neutrality**: You may use any model, agent framework, search backend, PDF parser, or browser tool available in your competition environment. Independent evaluation will grade only `output/report.md` and `output/report.html` directly.
