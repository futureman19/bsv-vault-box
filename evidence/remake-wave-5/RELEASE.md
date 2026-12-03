# Wave 5 release evidence

The ten-pair board is `comparisons-final.jpg` (model left, illustration right). `comparisons.jpg` and `visual-acceptance-first-ten.json` retain the initial rejection. `eritrea-correction.jpg` shows the exact model, rejected edit, and selected call 11. Visual inspection found the corrective edit retained the pale softly shaded blue oval, wing, masonry and fittings, with a smoother studio finish. Eswatini retains the rolling banks and winding stream; the small shale ledges are subtle on mobile. This is release-worker acceptance, not the owner's final comparison decision.

`spend-ledger.json`: ten original edits, USD 0.220 (SW-135E81); one Eritrea correction, USD 0.022 (SW-75317C). Total USD 0.242, 11 calls. No further calls or duplicate spend records. Native JPEGs, lossless same-dimension PNG copies and hashes are retained. No management-balance claim.

`qa/PREIMPORT.md` and `qa/README.md` describe model checks, historical regressions, and integrated release gates. A separate real WebGL-disabled Chrome check (`qa/no_webgl.py`) initially confirmed poster fallback but reported three renderer-constructor errors. The renderer now checks for a usable context before constructing Three's renderer and reuses that same context. Both fallback viewports then passed with no console or page errors. No browser errors were filtered. The first fallback harness also asserted headline capitalization incorrectly; the test now asserts the exact released sentence-case title. Physical phones and Safari are not tested.

Authoritative publication status is the final release handoff, not this pre-merge document. A branch or a local test result is not a live release. No mint, sale, or Wave 6 action is part of this release.
