# v0.2 verification

Local build executed with the supplied PDF and Noto Sans CJK JP Regular TTC index 0. Generated font is not committed. Results are local evidence, not hosted CI.

| Check | Result |
|---|---|
| Unicode mappings | 28069 |
| Direct extraction candidates | 45 |
| Vector-derived mappings | 28024 |
| Basic CJK | 20976 |
| CJK Extension A | 6582 |
| Missing required code points | 0 |
| Unexpected empty glyphs | 0 |
| Reopened cmap matches build | PASS |
| Pillow rendering sample | PASS |
| Joyo 2136 list comparison | NOT_CHECKED |
| Exhaustive visual review | NOT_RUN |
| Windows install / Office | NOT_RUN |

Font SHA-256: `3e56eb1fd967017421780d477499c0e271682050ccfbc78ab7fd9ec66eefcb6c`

Base TTC SHA-256: `b76b0433203017ca80401b2ee0dd69350349871c4b19d504c34dbdd80541690a`

Local generator Git blob: `da900d263ad638c208f2d8b2ea3676302e87c7ae`

## Known limitations

- 45 extraction candidates are not 45 independently certified glyphs. Fine strokes, crop errors and printed contamination remain possible.
- Vector-derived glyphs look noticeably more like a standard typeface than the scanned handwriting. Deformation is heuristic, not trained style transfer.
- Source font lacks U+9FF0–U+9FFF; not a complete Unicode CJK implementation.
- U+3031/U+3032 exceed current Windows clipping metrics; vertical text and combining marks need separate layout tests.
- No GSUB/GPOS for shaping or vertical substitutions is generated.
- Full deterministic rebuild hash comparison and independent review remain pending.
- Verify source handwriting rights and include original Noto copyright/OFL before any redistribution.

Next: independently validate Joyo set; visually review and approve extraction samples; normalize stroke weight and size; audit metrics and test on Windows.
