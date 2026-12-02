# Palestine v2 · The Olive Terraces
Open `palestine-v2.html` directly; no server, network or dependencies needed to view. `poster.png` is a Blender render, not a promotional illustration. This is a models-only pilot: no promotional images were generated or imported.

## Author and verify
Use Python with Pillow, NumPy and Playwright (Edge), Blender 5.2.1 and Node. Run `python maps.py`; `blender -b --factory-startup --python-exit-code 1 --python author.py`; `python build.py`. The archived classic Three bundle is used directly. For JS changes, install the optional pinned npm dependencies and run `npx esbuild viewer.js --bundle --format=iife --minify --outfile=viewer.bundle.js` before running build.py.

Run the same Blender command on `verify_source.py`, `verify_theme.py`, `verify_parity.py`; then `node --test tests.mjs`, `python verify_browser.py`, `python verify_extended.py`, and `python package_source.py`.

The lid scene reads at mobile size: four olive trees and a stone house with an arched doorway on a terraced limestone hillside; the keffiyeh stepped-check band, tatreez motifs and flag bands are smaller body accents. Terraces and canopies are deliberately stylized, the keffiyeh band is a simplified check rather than a faithful weave, and the tatreez motifs are generic diamonds and squares rather than a specific regional pattern. Verification samples mechanism clearance rather than proving continuous collision freedom. Mobile tests used touch emulation, not phone hardware. This is an unpublished art candidate, not mint or gallery approval.
