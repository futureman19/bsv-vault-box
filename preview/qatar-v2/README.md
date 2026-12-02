# Qatar v2 · The Pearl Corniche
Open `qatar-v2.html` directly; no server, network or dependencies needed to view. `poster.png` is a Blender render, not a promotional illustration. This is a models-only pilot: no promotional images were generated or imported.

## Author and verify
Use Python with Pillow, NumPy and Playwright (Edge), Blender 5.2.1 and Node. Run `python maps.py`; `blender -b --factory-startup --python-exit-code 1 --python author.py`; `python build.py`. The archived classic Three bundle is used directly. For JS changes, install the optional pinned npm dependencies and run `npx esbuild viewer.js --bundle --format=iife --minify --outfile=viewer.bundle.js` before running build.py.

Run the same Blender command on `verify_source.py`, `verify_theme.py`, `verify_parity.py`; then `node --test tests.mjs`, `python verify_browser.py`, `python verify_extended.py`, and `python package_source.py`.

The lid scene reads at mobile size: a cluster of seven distinct towers (twisted lattice, torch, overhang, spire, dome, slab and stepped) rising from a sand dune behind a teal corniche, a pearl-diving dhow at rest and a stylized oryx on the sand. The towers are generic skyscraper silhouettes, not specific Doha buildings; the dhow rigging and hull planking are simplified, and the oryx is blocky. The mother-of-pearl inlay is a flat band rather than figurative inlay. Verification samples mechanism clearance rather than proving continuous collision freedom. Mobile tests used touch emulation, not phone hardware. This is an unpublished art candidate, not mint or gallery approval.
