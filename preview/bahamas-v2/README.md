# Bahamas v2 — Palm Cay

Open `bahamas-v2.html` offline. `poster.png` is the actual Blender render, not a promotional illustration. `model-evolution.jpg` compares v1/v2 actual-model renders at different camera angles. `promo-status.json` records the provider quota block; there is no generated comparison or substitute promo.

Authoring: Python with Pillow and NumPy: `python maps.py`; Blender 5.2.1: `blender -b --factory-startup --python-exit-code 1 --python author.py`; then `python build.py` embeds the supplied compiled Three.js bundle, GLB and fallback. `coast.py` runs in the author scene and creates the new lid, shell caps and body band. The pinned JS source and package manifest are provided if rebuilding the v1-derived runtime. Reproduction overwrites generated files; use a copy.

Tests: Node `node --test tests.mjs`; Blender in background as above, substituting verify_source.py, verify_parity.py and verify_theme.py; Python Playwright with installed Edge: `python verify_browser.py` and `python verify_extended.py`. `python package_delivery.py` inventories and verifies all ZIP entries.

Sampled moving/static and clasp clearance, hinge seating, hollow liner, readback and exported geometry pass. Original fixed-delay test and group/primitive counting assumptions failed; preserved in initial-* evidence. Corrected diagnostics use observed frames and actual ancestry. Mobile is emulated, not a phone benchmark. Coastal details are an invented stylized miniature. Palms and cottage read at phone size; sand is low relief, coral stone reads mostly as pale blush, tiny conches are subtle. No site, minting, or custody operations.
