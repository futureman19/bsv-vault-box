# Azerbaijan

Open `azerbaijan-v2.html` locally. Editable source `azerbaijan.blend`, standalone mesh `azerbaijan.glb`, actual-source Cycles poster `poster.jpg`, notes `design-brief.md` and `visual-review.md`. No promotion or minting.

Wave 3 mechanism and offline viewer reused; new shell maps and lid miniature. To rebuild with Blender 5.2.1, Python/Pillow/NumPy, run `python maps.py`, `blender -b --factory-startup --python-exit-code 1 -P author.py`, then `python build.py`. Offline build reuses the included compiled runtime. `verify_source.py`, `verify_parity.py` and `verify_theme.py` run inside Blender; `verify_browser.py` and `verify_extended.py` use Playwright and Edge. `node --test tests.mjs` checks the opening sequence; `python package_source.py` packages and checks extraction.
