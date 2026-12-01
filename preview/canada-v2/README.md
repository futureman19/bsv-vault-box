# Canada v2 · The Boreal Crossing
Open `canada-v2.html` directly; no server, network or dependencies needed to view. `poster.png` is a Blender render, not a promotional illustration. The native xAI promotional edit and its source/generated board are blocked: the provider returned HTTP 429 with a zero requests-per-minute quota. `promo-status.json` pins the exact input. No substitute or comparison against a missing image.

## Author and verify
Use Python with Pillow, NumPy and Playwright (Edge), Blender 5.2.1 and Node. Run `python maps.py`; `blender -b --factory-startup --python-exit-code 1 --python author.py`; `python build.py`. The archived classic Three bundle is used directly. For JS changes, install the optional pinned npm dependencies and run `npx esbuild viewer.js --bundle --format=iife --minify --outfile=viewer.bundle.js` before running build.py.

Run the same Blender command on `verify_source.py`, `verify_theme.py`, `verify_parity.py`; then `node --test tests.mjs`, `python verify_browser.py`, `python verify_extended.py`, and `python package_source.py`. A v1 parity oracle originally counted unused endgrain maps; v2 now asserts the exact two packed images and unchanged geometric tolerance. The old failure is preserved.

The red-coated fictional rider and antlered moose read at mobile size; the lake, maple leaves and bark detail are smaller accents. Conifers and the ridge are deliberately stylized, the corner leaves are plates on top rather than wrapping down the side, and ribs are simplified bands. Verification samples mechanism clearance rather than proving continuous collision freedom. Mobile tests used touch emulation, not phone hardware. This is an unpublished art candidate, not mint or gallery approval.
