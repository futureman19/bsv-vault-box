# Estonia / The Mire and the Spires

Open `estonia-v2.html` directly offline. The ZIP contains the self-contained viewer, editable Blender scene, standalone GLB, source render, maps and independent checks.

Three spires and red roofs read separately; the tiny amber cabochons can read as gold studs. The striped textile is clearer than its knit grain on mobile.


From this folder, run `python maps.py`, then `blender -b -t 2 --factory-startup --python-exit-code 1 -P author.py` and `python build.py`. The wave-3 mechanism and compiled viewer are included. Rebuilding the model overwrites manual source edits. Python dependencies: numpy, Pillow, Playwright; runtime requires a WebGL-capable browser, not a server.

Run Blender with the same flags for `verify_theme.py`, `verify_source.py`, and `verify_parity.py`; then run `node --test --test-reporter=tap tests.mjs`, `python verify_browser.py`, `python verify_extended.py`, `python comparison.py`, and `python package_source.py`. Browser checks use installed Edge and emulated touch, not physical devices. The 81-pose intersection test samples motion; it does not prove continuous clearance. `delivery-check.json` beside the ZIP reports full member readback and recovered HTML open/reset. No on-chain action, paid generation, deployment or promotion.
