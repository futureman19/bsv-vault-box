# Saudi Arabia / The Black Wadi

Open `saudi-arabia-v2.html` locally; the Three.js runtime, GLB and actual-model poster are embedded. `saudi-arabia.blend` is the editable source. `design-brief.md` records design choices and sources.

From this folder: `python maps.py`; `blender -b -t 1 --factory-startup --python-exit-code 1 --python author.py`; `python build.py`. The generator replaces the authored source. The included classic JS bundle builds from viewer.js using the pinned package.json dependencies and `npx esbuild viewer.js --bundle --minify --format=iife --outfile=viewer.bundle.js`; the ordinary offline build uses the supplied bundle, no network or npm required.

Run `node --test tests.mjs`, and invoke `verify_theme.py`, `verify_source.py`, `verify_parity.py` using the same Blender CLI. Run `python verify_browser.py`, `python verify_extended.py`, then `python package_source.py`. Python needs Pillow, NumPy, Playwright; browser tests require installed Edge. `delivery-check.json` records archive recovery and byte totals.


Inspection limits: The pumpjack is a static brass miniature, not a functional pumping mechanism. The oil river is a continuous black inlay; bright reflections can look blue. An elevated camera reveals both bends. The first high-camera open view clipped the silhouette, so the final viewer backs away farther during opening. The motion tests sample 81 poses, not continuous clearance. Mobile coverage is Edge touch emulation, not a physical phone. See comparison.jpg for actual model views. Preview only.
