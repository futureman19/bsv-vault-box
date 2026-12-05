# Nicaragua / Caldera and Cupola

Candidate only, not approved or minted. A glowing Masaya crater shares the lid with Granada’s yellow cathedral. A painted lake-blue tile frieze wraps the case. Stylized composite miniature, not a geographic reconstruction. Source geometry and painted maps are generated locally. No reference imagery embedded.

Offline: open nicaragua-v2.html. Drag to orbit; operate Open lid and Reset view. poster.png is the closed source render. comparison.jpg shows source and runtime.

Rebuild: Python with Pillow and numpy: maps.py; Blender 5.2.1 background --factory-startup -t 2 --python-exit-code 1 --python author.py; python build.py uses the supplied Three.js bundle. Run verify_source.py, verify_theme.py and verify_parity.py in Blender, node --test tests.mjs, then verify_browser.py and verify_extended.py with Python Playwright/Edge; python comparison.py and package_source.py. Mechanism and viewer derived from wave 5 Croatia v2. No deployment or custody integration.

Visual limits: The lava lake is a shallow emissive insert and the facade is a simplified architectural silhouette. The final viewer uses a higher angle than mobile-original-angle.png to expose the crater.
