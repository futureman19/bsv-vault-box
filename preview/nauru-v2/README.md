# Nauru / The Reef Shelf

Candidate only, not approved or minted. White coral pinnacles rise from an ochre shelf. A teal reef flat fringes its jagged edge. Stylized composite miniature, not a geographic reconstruction. Source geometry and painted maps are generated locally. No reference imagery embedded.

Offline: open nauru-v2.html. Drag to orbit; operate Open lid and Reset view. poster.png is the closed source render. comparison.jpg shows source and runtime.

Rebuild: Python with Pillow and numpy: maps.py; Blender 5.2.1 background --factory-startup -t 2 --python-exit-code 1 --python author.py; python build.py uses the supplied Three.js bundle. Run verify_source.py, verify_theme.py and verify_parity.py in Blender, node --test tests.mjs, then verify_browser.py and verify_extended.py with Python Playwright/Edge; python comparison.py and package_source.py. Mechanism and viewer derived from wave 5 Croatia v2. No deployment or custody integration.

Visual limits: At mobile size the reef is a low plinth and the fluted limestone can read as angular rock; the water is an opaque inlay.
