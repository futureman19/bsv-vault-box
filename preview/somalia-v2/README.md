# Somalia / The Monsoon Sail

Open `somalia-v2.html` locally; the Three.js runtime, GLB and actual-model poster are embedded. `somalia.blend` is the editable source. `design-brief.md` records design choices and sources.

From this folder: `python maps.py`; `blender -b -t 1 --factory-startup --python-exit-code 1 --python author.py`; `python build.py`. The generator replaces the authored source. The included classic JS bundle builds from viewer.js using the pinned package.json dependencies and `npx esbuild viewer.js --bundle --minify --format=iife --outfile=viewer.bundle.js`; the ordinary offline build uses the supplied bundle, no network or npm required.

Run `node --test tests.mjs`, and invoke `verify_theme.py`, `verify_source.py`, `verify_parity.py` using the same Blender CLI. Run `python verify_browser.py`, `python verify_extended.py`, then `python package_source.py`. Python needs Pillow, NumPy, Playwright; browser tests require installed Edge. `delivery-check.json` records archive recovery and byte totals.


Inspection limits: This is a stylized dhow, not a measured Somali vessel. The striped enamel sea reads as a decorative panel; the miniature rigging and individual weave are subtle at phone scale. The keel intersects the swells and perimeter walls join their edges to the bed. The motion tests sample 81 poses, not continuous clearance. Mobile coverage is Edge touch emulation, not a physical phone. See comparison.jpg for actual model views. Preview only.
