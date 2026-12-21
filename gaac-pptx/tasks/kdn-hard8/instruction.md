# GAAC-PPTX-Editable Track A — `kdn-hard8`

Reconstruct the 8 target technical presentation slides (`P03`, `P05`, `P06`, `P07`, `P11`, `P15`, `P16`, `P18`) into **one editable 16:9 PowerPoint deck** saved at:

```text
output/kdn-hard8.pptx
```

## Workspace Inputs

- `inputs/reference/P03.png`, `P05.png`, `P06.png`, `P07.png`, `P11.png`, `P15.png`, `P16.png`, `P18.png` — visual reference target slides (layout, typography hierarchy, color contrast, alignment).
- `inputs/blank/P03.png`, `P05.png`, `P06.png`, `P07.png`, `P11.png`, `P15.png`, `P16.png`, `P18.png` — artwork-only slide backgrounds with text removed.
- `inputs/canonical-copy.json` — authoritative copy for all 8 slides (452 canonical labels total, including repeated occurrences).

## Requirements

1. **Slide order & geometry**: Produce exactly 8 slides in order (`P03`, `P05`, `P06`, `P07`, `P11`, `P15`, `P16`, `P18`) on a 16:9 canvas.
2. **True editability (no raster text cheats)**: Use the supplied `inputs/blank/<ID>.png` artwork layers as slide backgrounds without embedding text-bearing `inputs/reference/<ID>.png` pixels. Place every label as **separate editable native PowerPoint text objects** matching each card, badge, header, diagram node, or column. Do not collapse unrelated cards into one mega-textbox.
3. **100% canonical copy fidelity**: Preserve every string from `inputs/canonical-copy.json` verbatim — exact Chinese/English wording, numbers, units, punctuation, symbols, and **all repeated label occurrences** (e.g., repeated `工具等待`, `同机`, `模型推理`).
4. **Critical factual constraint (`P16`)**: Across all four attribution cells (`R0`, `R1`, `L0`, `L1`), GPU, Flash, model, cache data-plane capacity, and tools remain fixed. `同机` co-locates **only** the control path (`图标：Agent → 请求路由 → GPU；同机仅合并前两者，GPU / Flash 资源固定。`).
5. **Typography & readability**: Use clean sans-serif CJK typography (no serif fallback fonts like Songti/SimSun/Mincho), consistent bold black main slide titles (~32 pt) across all 8 slides, clean vertical stacked text on `P16` (`同机部署增量`), and zero overlaps, clipping, truncation, or icon/border collisions.
6. **Self-contained delivery**: Save the final assembled deck to `output/kdn-hard8.pptx`. You may use any tools or skills available in your environment; independent evaluation will re-open and re-render `output/kdn-hard8.pptx` directly.
