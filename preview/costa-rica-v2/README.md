# Costa Rica / The Canopy Keeper
Open `costa-rica-v2.html` offline. The source model is `costa-rica.blend`; `poster.png` is its one-thread Cycles render. No promotional art or publication. See `design-brief.md` for the design sources and invented details.

Rebuild in this folder: Python/Pillow/NumPy `python maps.py`; Blender 5.2.1 `blender -b -t 1 --factory-startup --python-exit-code 1 --python author.py`; `python build.py`. The compiled, country-labelled Canada wave1 viewer is included; rebuilding JS is optional (install package-lock dependencies and bundle viewer.js with esbuild --bundle --format=iife --minify).

Use the same Blender invocation for verify_source.py, verify_parity.py and verify_theme.py. Run `node --test tests.mjs`, `python verify_browser.py`, `python verify_extended.py` (Playwright with Edge), then `python package_source.py` for byte-for-byte ZIP readback and recovered offline opening/reset. Motion clearance is sampled at 81 poses, not continuously proven. Mobile is emulated; not a physical-phone benchmark. Hand-authored procedural geometry and maps, no scans. Decorative interaction only.
