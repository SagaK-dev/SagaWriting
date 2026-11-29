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

## v0.3 Latin replacement — local verification

- Photo SHA-256: `ac2a292212cbc901ae637b6e480c5dff01dbaa7b8dde82924eafcfe17c63f623`
- Input TTF SHA-256: `3e56eb1fd967017421780d477499c0e271682050ccfbc78ab7fd9ec66eefcb6c`
- Output TTF SHA-256: `3743cbd4731ac9f07febd51c4665ab6ea78a7a406c8c8c577f029f6d718666fd`
- Mapping count: 28,069; replaced exactly 52 Latin glyphs; other outlines and advance metrics unchanged; all replacement contours nonempty.
- Pillow rendered uppercase, lowercase, pangram, mixed Japanese/numeric samples. Fine-stroke breaks and uneven weight remain visible. No claim of exhaustive visual review.
- Native OS installation: NOT_RUN. Full joyo independent audit unchanged.

## v0.4 hiragana — local verification

- Reference photo SHA-256: `8b77b8b77639ec44a62aaa3530491882e68bca81c765e83ea6565104310aedaa`
- Input font SHA-256: `3743cbd4731ac9f07febd51c4665ab6ea78a7a406c8c8c577f029f6d718666fd`
- Output font SHA-256: `5977c4368efca9894ec1097c32d88b451656f811cad3903ffbb31ed11c86fc47`
- Local script Git blob: `9ce72fdcecf44152c258be5fe7c1e11015673e5f`
- 46 direct hiragana, 36 derived (21 voiced, 5 semi-voiced, 10 small); exactly 82 glyphs changed; cmap unchanged (28069); all 82 outlines nonempty; all other compiled outlines and horizontal metrics unchanged.
- Preview rendered and visually inspected; stroke width and contour fidelity remain imperfect, dakuten and handakuten are synthetic. Decomposed combining marks, native OS installation and independent Joyo coverage audit remain unverified.

## v0.5 katakana — local verification

- Photo SHA-256: `dd235cd6d391e61f723c06b800395ffaef7b523eb7915eb435d20ed6d1fe7870`
- Input TTF SHA-256: `5977c4368efca9894ec1097c32d88b451656f811cad3903ffbb31ed11c86fc47`
- Output TTF SHA-256: `c966d7923ed483584c5c0d4a6e1047aa4b83044ed9aaec946ec4748d604a2ad6`
- Local script Git blob: `8039da8a7fa2593766d79e8380fa4af13f8375ed`
- 46 direct katakana + 40 derived (23 voiced, 5 semi-voiced, 12 small). Exactly 86 glyphs changed. All replacement outlines nonempty; other compiled outlines and horizontal metrics unchanged; cmap unchanged (28069).
- Pillow preview rendered and visually inspected. Uneven stroke weight, raster-derived roughness and synthetic diacritics remain. Long-vowel mark, middle dot and halfwidth katakana are unchanged. Independent Joyo audit and native OS installation remain unverified.

## v0.6 numerals and symbols — local verification

- Photo SHA-256: `61aac6e14d5d5ba9f46ca7005a2e8c692077e52b20dfec4b667d39348ea30b0d`
- Input TTF SHA-256: `c966d7923ed483584c5c0d4a6e1047aa4b83044ed9aaec946ec4748d604a2ad6`
- Output TTF SHA-256: `cac570bafa9f86e3462712cb7259a4c5f2efe4a06d8a6c6f133e9022a6be0ce0`
- Local script Git blob: `672164240c4ff3b921cc4b95d260cfd76575a39c`
- Direct candidates 40; width variants 26; existing glyphs changed 58; added codepoints 8 (U+2103, U+2190, U+2191, U+2193, U+00B1, U+221A, U+2266, U+2267).
- Reopened TTF: 28,077 mappings; all 66 target outlines nonempty; existing mappings preserved; all other compiled outlines and horizontal metrics unchanged.
- Pillow preview rendered and inspected. Some symbols are thicker than the Latin letters. Positioning and width are heuristic. Arithmetic row fourth mark excluded because identity is uncertain; U+00F7 unchanged. Existing precomposed kana with diacritics unchanged.
- Native OS installation, mathematical layout, combining marks, and independent Joyo verification remain unverified.

## v0.7 source audit — local verification

- Original four photos and PDF crops recorded by v0.2–v0.6 were re-opened and compared with rendered v0.6 glyphs.
- All 184 photo-direct glyphs were retraced. 102 photo-derived glyphs were regenerated (including photographed diacritics). Nine surviving PDF candidates were retraced and eight uncertain PDF kanji replaced with clearly labelled inferred Noto outlines.
- Exactly 303 compiled outlines or horizontal metrics changed. All targets have nonempty outlines; cmap remains identical (28,077). All other glyphs and horizontal metrics preserved.
- Local generator Git blob: `be877f762cc6d2d16b97970086dd571e8216638c`
- Input TTF SHA-256: `cac570bafa9f86e3462712cb7259a4c5f2efe4a06d8a6c6f133e9022a6be0ce0`
- Output TTF SHA-256: `8d25e1261f267d6e1be58cfa164ffabcb255e742bf813f097543ebbb3d673660`
- Remaining limitations: not a learned model of the user's unwritten characters; possible imperfections in the nine PDF candidates, fine strokes and spacing; division-sign ambiguity remains excluded. Exhaustive PDF search for additional examples, independent Joyo audit, native OS installation, and combining mark layout are NOT_RUN. Visual checks are not formal all-glyph approval.

## v0.8 kanji reference — local verification

- Photo SHA-256: `36b4a79a0c269785d90ffc4eeb17b1a8f7b52811b8e12bffd34f863cd06b2b0f`
- Prior TTF SHA-256: `8d25e1261f267d6e1be58cfa164ffabcb255e742bf813f097543ebbb3d673660`
- Output TTF SHA-256: `1b61c7b6b02e88e3ce88d9b48deed348171b96ba070516daf78879f2525f5f0d`
- Local script Git blob: `7dab6e26c7c78082747067c51ff2b82fa73fe025`
- 59 photo-direct kanji, 33 component-inferred kanji. Exactly 92 changed glyphs/metrics; nonempty outlines and unchanged 28,077 cmap verified; other glyphs unchanged.
- Preview inspected; 白 and 王 crop boundaries corrected before final build. Bottom-left ambiguous glyph omitted. Component layout uses simple anisotropic transforms; not a learned handwriting model. Fine stroke fidelity, Joyo independent comparison, additional PDF search and native installation remain unverified.
