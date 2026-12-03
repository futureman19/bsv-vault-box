# Tunisia v2 — offline collectible study
Open `tunisia-v2.html` directly; model, controls and fallback poster are embedded. The GLB and editable Blender file are separate. Lid motion is supplied by the viewer, not a baked animation. No minting, hosting or paid calls.

## Art review
A cobalt doorway opens the composition, with the arcades of El Djem behind it and an olive spray on white plaster. The two sites are combined intentionally, not a real sightline. Door and arcade proportions and the tile repeat are invented. Simplified miniature; no exact architectural or craft equivalence claimed.

## Reproduction
From this directory run `python maps.py` (Pillow, NumPy), then `blender -b -t 2 --factory-startup --python-exit-code 1 -P author.py` (Blender 5.2.1). `python build.py` uses the included compiled Three.js runtime. Run verify_source.py, verify_theme.py and verify_parity.py with the same Blender flags. Run `node --test --test-reporter=tap tests.mjs`. With Python Playwright and Edge, run `python verify_browser.py`, `python verify_extended.py`, `python comparison.py`, then `python package_source.py`. Back up manual edits before regenerating.

## Evidence
Source checks cover 81 sampled poses, intentional bearing exceptions, hinge attachments and the hollow interior. Parity compares reopened source geometry to reimported GLB vertices bidirectionally at tolerance 1e-5. Theme checks count themed parts and probe surfaces. Browser checks exercise the actual GLTFLoader, desktop and emulated touch controls, framing, reset, reduced motion and corrupt/no-JS poster fallback. See matching `*-check.json` records; `inventory.json` hashes the package contents and `delivery-check.json` records exact ZIP readback and recovered offline interaction.

Visual inspection of source poster and emulated mobile closed view: The doorway partly obscures the lower arena; the olive spray is legible but small on the phone view. The geometric sash is a mapped pattern rather than individual ceramic pieces. No physical-phone performance measurement.
