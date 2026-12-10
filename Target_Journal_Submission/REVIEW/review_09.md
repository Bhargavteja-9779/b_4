# Review round 9 — figures, tables and accessibility (simulated reviewer)

Every figure was opened as a rendered PNG and as pages of the converted PDF; the palette was run through the validator of the data-visualisation guide.

| # | Concern | Severity | Verification | Action |
|---|---|---|---|---|
| 9.1 | Legends overlapped data in the accuracy figure (Figure 3), the selection figure (Figure S4), the relatedness-error figure (Figure 8) and the Rice/SoyNAM panels of the trait-distribution figure (Figure S1). | major | Seen in rendered images (legend boxes over lines/bars; fig10 titles overlapping). | **Fixed** in `figures.py`: legends moved below the axes, titles shortened, thinner lines and two-column legends in Figure S1. Re-rendered and re-inspected. |
| 9.2 | Figure 11 (supplement S2): legend overlapped the x-axis label. | moderate | Rendered image. | **Fixed** (legend anchor moved). |
| 9.3 | Figure 1 text touched or overflowed box borders after I changed it to show both procedures. | minor | Rendered image of two iterations. | **Fixed:** shorter box text; checked again. |
| 9.4 | Colour-vision: nine procedure colours. | moderate | Validator: lightness band PASS; adjacent CVD separation PASS (worst ΔE 10.1 deutan); normal-vision floor PASS; **chroma floor FAIL for the deliberately neutral grey** used for the in-sample-scale ablation; **contrast WARN** for orange, teal, yellow, pink (< 3:1 on white). | **Accepted with secondary encoding:** every procedure also has its own marker shape (circle, square, triangle, diamond, plus, star, cross, hexagon), all multi-series plots have legends, and every plotted quantity is available as a table (Tables 2, S1–S14). The grey is intentional (de-emphasised ablation variant). |
| 9.5 | Panel letters and widths required by the journal. | minor | See round 8. | **Fixed.** |
| 9.6 | Are figures generated from data? | — | All figures are produced by `analyze.py` from `results/*.csv|json`; none is hand-drawn except the workflow diagram (Figure 1), which contains no data. | none |
| 9.7 | Dense small multiples (Figure 7, 19 scenarios × 3 metrics) are hard to read. | minor | Readable at 180 mm; full numbers in Supplementary Table S7. | Kept. |
