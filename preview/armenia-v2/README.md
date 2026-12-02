# Armenia / Beyond the Apricot Plain
Open `armenia-v2.html` directly offline. `poster.png` is a Cycles render from the editable `armenia.blend`, not promotional art. See `comparison.jpg` for closed/open views and `design-brief.md` for sources. The simplified church, stele and two peaks separate at desktop size; carved wheel details and drum openings are small on mobile.

## Reproduce locally
From this folder, run `python maps.py`, then `blender -b -t 3 --factory-startup --python-exit-code 1 -P author.py` and `python build.py`. The wave-3 mechanism and compiled viewer are included. Rebuilding the model overwrites manual source edits. Python dependencies: numpy, Pillow, Playwright; runtime requires a WebGL-capable browser, not a server.

Run Blender with the same flags for `verify_theme.py`, `verify_source.py`, and `verify_parity.py`; then run `node --test --test-reporter=tap tests.mjs`, `python verify_browser.py`, `python verify_extended.py`, `python comparison.py`, and `python package_source.py`. Browser checks use installed Edge and emulated touch, not physical devices. The 81-pose intersection test samples motion; it does not prove continuous clearance. `delivery-check.json` beside the ZIP reports full member readback and recovered HTML open/reset. No on-chain action, paid generation, deployment or promotion.
