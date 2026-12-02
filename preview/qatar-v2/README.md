# Qatar / Doha in Nacre

Open `qatar-v2.html` locally; the Three.js runtime, GLB and actual-model poster are embedded. `qatar.blend` is the editable source. `design-brief.md` records design choices and sources.

From this folder: `python maps.py`; `blender -b -t 1 --factory-startup --python-exit-code 1 --python author.py`; `python build.py`. The generator replaces the authored source. The included classic JS bundle builds from viewer.js using the pinned package.json dependencies and `npx esbuild viewer.js --bundle --minify --format=iife --outfile=viewer.bundle.js`; the ordinary offline build uses the supplied bundle, no network or npm required.

Run `node --test tests.mjs`, and invoke `verify_theme.py`, `verify_source.py`, `verify_parity.py` using the same Blender CLI. Run `python verify_browser.py`, `python verify_extended.py`, then `python package_source.py`. Python needs Pillow, NumPy, Playwright; browser tests require installed Edge. `delivery-check.json` records archive recovery and byte totals.

Inspection limits: Pair the domed cylindrical Doha Tower with the waisted, flaring Torch. Two angular neighbors have unequal heights and sloping crowns. Put a four-legged ivory oryx with two sweeping dark horns at the front left, and a lustrous sphere in a scalloped oyster at the front right. Sandstone case, maroon bands and nacre lozenges. Abstract miniatures, not architectural replicas. Surface treatments approximate stone and inlay. The 81-pose collision check samples the mechanism; mobile uses touch emulation. No marketing image or mint.
