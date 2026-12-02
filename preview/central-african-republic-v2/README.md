# Central African Republic / The Last Light Clearing

Open `central-african-republic-v2.html` locally; the Three.js runtime, GLB and actual-model poster are embedded. `central-african-republic.blend` is the editable source. `design-brief.md` records design choices and sources.

From this folder: `python maps.py`; `blender -b -t 1 --factory-startup --python-exit-code 1 --python author.py`; `python build.py`. The generator replaces the authored source. The included classic JS bundle builds from viewer.js using the pinned package.json dependencies and `npx esbuild viewer.js --bundle --minify --format=iife --outfile=viewer.bundle.js`; the ordinary offline build uses the supplied bundle, no network or npm required.

Run `node --test tests.mjs`, and invoke `verify_theme.py`, `verify_source.py`, `verify_parity.py` using the same Blender CLI. Run `python verify_browser.py`, `python verify_extended.py`, then `python package_source.py`. Python needs Pillow, NumPy, Playwright; browser tests require installed Edge. `delivery-check.json` records archive recovery and byte totals.

Visual verdict: candidate for review. The re-positioned orange disc reads as a setting sun at phone size; a tusk crosses its edge. The baobab crown reads clearly, although the elephant partially hides the trunk. Run `python review.py` before packaging. Clearance is sampled; mobile uses touch emulation. All motifs are stylized miniatures. No promo, hosting, or minting.
