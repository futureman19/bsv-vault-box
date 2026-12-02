# Czechia v2 — offline collectible study

Open `czechia-v2.html` directly in a WebGL-capable browser. Model, viewer and actual-model fallback poster are embedded. The matching editable scene is `czechia.blend`; `czechia.glb` carries the articulated geometry. See `design-brief.md` for source references. Not a custody action or published asset.

## Reproduce and verify
From this directory, using Blender 5.2.1 and Python with Pillow, NumPy and Playwright (Edge installed):

```
python maps.py
blender -b -t 1 --factory-startup --python-exit-code 1 -P author.py
python build.py
blender -b -t 1 --python-exit-code 1 -P verify_source.py
blender -b -t 1 --python-exit-code 1 -P verify_theme.py
blender -b -t 1 --python-exit-code 1 -P verify_parity.py
node --test --test-reporter=tap tests.mjs
python verify_browser.py
python verify_extended.py
python verify_snap.py
python package_source.py
```

The Canada v2 mechanism and offline runtime are reused; no npm install needed to build with the included compiled viewer. Regeneration overwrites local edits. ZIP verification checks membership, hashes/payloads and reopens the recovered viewer offline. Evidence includes closed/open screenshots and real fallback cases. Mechanism clearance is sampled, not continuous. Mobile testing is touch emulation, not a physical device. The castle and gatehouse are stylized miniatures, not surveyed replicas. The garnet-coloured facets and the body's Bohemian crystal panels (five brass bezel panels per long wall, 3x2 stepped cuts in pale glass) use opaque reflective material, not refracting crystal. The lid skyline stands on a raised limestone Old Town paving plinth; the Vltava inlay is a glossy teal slab running under the bridge tower, spanned by the approach paving as a deck. Lancets simulate dark etched recesses.
