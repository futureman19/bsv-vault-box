# Germany v2 — offline collectible study

Open `germany-v2.html` directly in a WebGL-capable browser. Model, viewer and actual-model fallback poster are embedded. The matching editable scene is `germany.blend`; `germany.glb` carries the articulated geometry. See `design-brief.md` for source references. Not a custody action or published asset.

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

The Canada v2 mechanism and offline runtime are reused; no npm install needed to build with the included compiled viewer. Regeneration overwrites local edits. ZIP verification checks membership, hashes/payloads and reopens the recovered viewer offline. Evidence includes closed/open screenshots and real fallback cases. Mechanism clearance is sampled, not continuous. Mobile testing is touch emulation, not a physical device. The horses overlap in the front three-quarter view; tiny wheels and the driver are clearer on rotation. The bird is a simplified sculpture, not heraldry. The leaves are shallow modeled relief, not a carving scan.
