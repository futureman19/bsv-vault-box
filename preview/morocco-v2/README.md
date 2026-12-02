# Morocco — The Tiled Court
Open `morocco-v2.html` directly in a WebGL-capable browser. The viewer, geometry and fallback poster are embedded. The buttons release the latch, open/close the lid, and restore the starting view; drag to orbit. Cosmetic study only.

`morocco.blend` is the editable source; `morocco.glb` is the standalone mesh export. See `design-brief.md` for research and design decisions. The Blender poster is not a promotional illustration.

## Rebuild in a new working copy
Run `python maps.py` (Pillow, NumPy); `blender -b -t 1 --factory-startup --python-exit-code 1 -P author.py`; then `python build.py`. Uses the included `mechanism.blend` and precompiled Canadian pilot viewer with localized accessible name. Blender 5.2.1 used. For changes to viewer.js, `npm ci` and `npx esbuild viewer.js --bundle --minify --format=iife --outfile=viewer.bundle.js` before building. No npm install needed for ordinary rebuild or offline viewing.

## Checks
Run the Blender command above with verify_theme.py, verify_source.py and verify_parity.py. Run `node --test tests.mjs`, `python verify_browser.py`, `python verify_extended.py`, and `python package_source.py`. Python browser checks need Playwright and Edge. JSON files contain measurements. The ZIP includes a SHA-256 inventory, editable source, exported model, standalone viewer, captures and scripts. The external delivery-check.json records the ZIP hash and offline recovery.

## Limits
81 poses sample clearance, not a continuous proof; intentionally mating bearings excluded. Touch was emulated on desktop, not tested on a physical phone. The Koutoubia is a stylized silhouette, not a survey. The water is static and zellige joints are painted into a repeating texture, not individually modeled tesserae.
