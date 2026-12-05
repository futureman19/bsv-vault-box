# Mali / Earth and River

Open `mali-v2.html` locally. All runtime code, mesh, textures and the fallback poster are embedded. Candidate only, not an approved design. Plaster is smooth and pale in the studio render; the river is an enamel ribbon. The patterned body is not an actual textile.

The brief records the sources and intentional departures. The original generated textures do not include museum or landmark imagery. The mechanism and viewer derive from the Croatia v2 collection pilot. Cosmetic motion only.

## Rebuild and inspect
Run `python maps.py`, then Blender 5.2.1 with `-b -t 2 --factory-startup --python-exit-code 1 -P author.py`; run `python build.py` using Pillow. Verify with the same Blender flags and `verify_source.py`, `verify_theme.py`, `verify_parity.py`. With Edge, Playwright, NumPy and Pillow installed, run `python verify_browser.py`, `python verify_extended.py`, `python comparison.py`; run `node --test --test-reporter=tap tests.mjs`. The supplied classic Three.js bundle needs no build or install to view. `python package_source.py` verifies archive readback and opens the recovered HTML offline. See JSON reports and original emulator screenshots. Desktop/mobile browser acceptance is not physical device performance certification.
