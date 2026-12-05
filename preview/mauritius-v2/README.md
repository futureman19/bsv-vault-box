# Mauritius v2 — offline collectible study
Open `mauritius-v2.html` directly; model, controls and fallback poster are embedded. The GLB and editable Blender file are separate. Lid motion is supplied by the viewer, not a baked animation. No minting, hosting or paid calls.

## Art review
Le Morne rises above a turquoise lagoon. A dodo and sugar cane flank the mountain; coral flowers interrupt the woven case. The green plateau and turquoise lagoon survive mobile reduction. The dodo and cane read best in the source detail: at phone size the beak softens and cane reads as generic vegetation. See `comparison.jpg` (source, desktop and emulated touch), `lid-detail.jpg` (source crop) and `design-brief.md`. No reference-equivalence or final art approval claimed.

## Reproduction
From this directory run `python maps.py` (Pillow, NumPy), then `blender -b -t 1 --factory-startup --python-exit-code 1 -P author.py` (Blender 5.2.1). `python build.py` uses the included compiled Three.js runtime. Run verify_source.py, verify_theme.py and verify_parity.py with the same Blender flags. Run `node --test --test-reporter=tap tests.mjs`. With Python Playwright and Edge, run `python verify_browser.py`, `python verify_extended.py`, `python comparison.py`, then `python package_source.py`. Back up manual edits before regenerating.

## Evidence
Source checks cover 81 sampled poses, intentional bearing exceptions, hinge attachments and the hollow interior. Parity compares reopened source geometry to reimported GLB vertices bidirectionally at tolerance 1e-5. Theme checks count themed parts and probe surfaces. Browser checks exercise the actual GLTFLoader, desktop and emulated touch controls, framing, reset, reduced motion and corrupt/no-JS poster fallback. See matching `*-check.json` records; `inventory.json` hashes the package contents and `delivery-check.json` records exact ZIP readback and recovered offline interaction.
