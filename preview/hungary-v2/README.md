# Hungary — Danube / Tulip Lustre
Open `hungary-v2.html` directly. No server, account, transaction or network required. `poster.png` is a two-thread Cycles render of `hungary.blend`, not marketing imagery. `comparison.jpg` shows actual Blender and offline browser views.

The dome and tulip border read at phone size; the bridge hangers overlap the pale facade and are clearer when rotated. Green/gold gloss is a painted PBR approximation, not an optical simulation of eosin. The dark inset seam can look slightly ajar while closed. No physical production or user approval implied.

## Rebuild and checks
Run `python maps.py`, then `blender -b -t 2 --factory-startup --python-exit-code 1 -P author.py` with Blender 5.2.1. `mechanism.blend`, original scripts, local maps and the wave-4-derived viewer bundle are included. `python build.py` embeds the model, poster and classic Three.js runtime. Python checks require NumPy, Pillow and Playwright with Edge installed.

Run the same Blender invocation with verify_theme.py, verify_source.py and verify_parity.py independently. Run `node --test tests.mjs`, `python verify_browser.py`, `python verify_extended.py`, `python comparison.py` and `python package_source.py`. See the corresponding *-check.json, raw outputs and SHA-256 inventory. `delivery-check.json` records the externally verified archive, which deliberately does not contain its own digest. Clearance is sampled at 81 poses, not certified continuous. Mobile uses touch emulation, not physical hardware.
