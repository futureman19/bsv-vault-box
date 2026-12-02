# Bolivia / Mirror of Uyuni
Open `bolivia-v2.html` locally in a WebGL-capable browser. Rotate with drag/touch; open/close and reset are cosmetic only. `poster.png` is a render of the saved model. No promotional assets.

To reproduce from the archive, use Python with NumPy/Pillow, Blender 5.2.1, Node, and Playwright Python with Edge. From this directory run `python maps.py`, `blender -b --factory-startup --python-exit-code 1 -P author.py`, `python build.py`. The compiled viewer is included. Run `node --test tests.mjs`; run Blender in background separately on verify_source.py, verify_theme.py and verify_parity.py, then run python verify_browser.py, verify_extended.py, and package_source.py. Browser checks use emulation, not phone hardware; collision checks sample 81 poses rather than continuous motion. Research references and visual contract: design-brief.md.

Visual limitation: The mirrored cactus marks are fixed decorative inlays, not a live planar reflection.
