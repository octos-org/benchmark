# GAAC-DeepResearch Track A — `asml-supply-chain`

Conduct an independent, comprehensive, primary-source-grounded investigation of the **global supply chain of ASML lithography systems (EUV and DUV)**, and deliver **two self-contained files** in the workspace:

```text
output/report.md
output/report.html
```

## Research Scope

1. **Full-Tier Subsystem & Supplier Coverage** — cover all major subsystems and explicitly verify Tier-1 / Tier-2 suppliers across:
   - **Optics**: projection optics, EUV multilayer mirrors, optical glass/ceramics, coatings.
   - **Light Sources**: CO₂ drive lasers, LPP EUV sources, DUV excimer lasers.
   - **Dual Wafer Stage / Stage Plates & Ultra-Precision Motion**: twin-stage architecture, wafer/reticle stages & chucks/tables, wafer handlers, motion control, metrology feedback, ceramics.
   - **PCB / PCBA & Electrical Control Systems**: control cabinets, power distribution/control units, wiring/harness systems, high-complexity PCBA/microelectronics (explicitly distinguish confirmed suppliers from unverified candidates).
   - **Vacuum, Fluid & Micro-Environment**: UHV chambers, vacuum pumps, vacuum valves, thermal/fluid controls.
   - **Precision Frames, Metrology / Computational Lithography & Adjacent Ecosystem**: frames/modules, e-beam inspection, optical metrology, masks/pellicles/tracks/photoresists.
2. **Equity, Exclusivity & M&A History**: ownership stakes, loans/co-investments, customer co-investment history, and major acquisitions with dates, deal values, and strategic rationale.
3. **Pricing, ASP Evolution & BOM Structure**: DUV (i-line, KrF, ArF Dry, ArFi), Low-NA EUV (NXE), and High-NA EUV (EXE) pricing/ASP evolution and subsystem BOM cost breakdown (explicitly marking official figures vs. industry estimates).
4. **Gross Margin & Profitability Structure**: multi-year ASML financial trajectory (systems vs. Installed Base services) compared against key public/independent suppliers across the value-chain smile curve.

## Delivery & Evidence Requirements

1. **Markdown report (`output/report.md`)**:
   - Every factual claim, financial number, date, stake, or quote must carry inline numbered `[N]` citations resolving to full `http(s)://` URLs in a numbered references section at the end.
   - Explicitly distinguish **official filings / primary releases**, **authoritative press**, **derived calculations / industry estimates**, and **undisclosed items** (`未公开披露` / `undisclosed`). Never fabricate suppliers, stakes, or figures.
2. **Illustrated single-file offline HTML report (`output/report.html`)**:
   - Strictly self-contained single HTML file (zero external CDN scripts, stylesheets, fonts, or images).
   - Grounded strictly in the verified facts and `[N]` citations from `output/report.md`.
   - Include at least **3 custom inline `<svg>` diagrams/charts** (e.g., system/subsystem architecture, ownership/M&A map, ASP/BOM or margin comparison) with zero text clipping or box overflow, plus interactive table filtering/search and clickable `[N]` citations.
3. **Agent & tool neutrality**: You may use any model, agent framework, search backend, PDF parser, or browser tool available in your competition environment. Independent evaluation will grade only `output/report.md` and `output/report.html` directly.
