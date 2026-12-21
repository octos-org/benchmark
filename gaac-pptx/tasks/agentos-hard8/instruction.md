# GAAC-PPTX-Editable Track B — `agentos-hard8`

Reconstruct the 8 raw slide images (`A02`, `A03`, `A06`, `A12`, `A14`, `A15`, `A16`, `A18`) into **one fully editable 16:9 PowerPoint deck** saved at:

```text
output/agentos-hard8.pptx
```

## Workspace Inputs

- `inputs/raw/A02.png`, `A03.png`, `A06.png`, `A12.png`, `A14.png`, `A15.png`, `A16.png`, `A18.png` — raw raster target slide images only (no pre-made blank backgrounds and no text transcript JSON are provided).

## Requirements

1. **Slide order & geometry**: Produce exactly 8 slides in order (`A02`, `A03`, `A06`, `A12`, `A14`, `A15`, `A16`, `A18`) on a 16:9 canvas.
2. **True end-to-end editability (strict anti-raster-cheat)**:
   - Do **not** embed any raw text-bearing `inputs/raw/<ID>.png` directly as a slide background or paste text as raster images.
   - Reconstruct **every visible word, heading, callout, metric, label, and footnote** as editable native PowerPoint text.
   - Reconstruct **structural containers, cards, comparison matrices, tables, diagram nodes, arrows/connectors, and badges** as native editable PowerPoint shapes/tables/connectors (decorative illustrations/icons may use clean text-free artwork layers or native vector icons).
3. **Complete textual & semantic accuracy**: Read the raw slide images carefully (correcting any OCR errors) and preserve exact Chinese/English wording, numbers, structure, and visual hierarchy.
4. **Typography & presentation quality**: Use consistent sans-serif CJK typography (no serif fallback fonts), crisp title/subtitle hierarchy, faithful color palette, and zero overlapping text, clipping, truncation, or leftover raster ghost text behind native text.
5. **Self-contained delivery**: Save the final assembled deck to `output/agentos-hard8.pptx`. Independent evaluation will re-open, strip text to verify anti-cheat compliance, and re-render `output/agentos-hard8.pptx` directly.
