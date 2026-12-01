# The Winter Treasury — Russia v2
Open `russia-v2.html` locally. It embeds the GLB, runtime and JPEG fallback. `poster.png` is the actual Blender studio render. `redesign-comparison.jpg` compares v1 versus v2 actual models, not promotional art. The native xAI edit is blocked by zero provider quota (see promo-status.json).

The walking bear partly hides the tower drums at this angle. Stylized miniature, not an architectural replica. The studio render shows some sampling grain. Mobile QA is touch emulation, not a handset test.

Rebuild here: run `python maps.py` (Pillow / NumPy), `blender -b --factory-startup --python-exit-code 1 -P author.py` (Blender 5.2.1), then `python build.py`. Editable source, mechanism, and compiled viewer are included. Run `verify_source.py`, `verify_parity.py` and `verify_theme.py` with Blender in background. `node --test tests.mjs`, `python verify_browser.py`, `python verify_extended.py` verify motion, offline Edge interactions and fallbacks (Playwright). Actual results are included. No AI generation is part of the offline runtime.
