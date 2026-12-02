# Israel / Stone and Olive

Open israel-v2.html directly; no CDN, server or installation needed. Design references and invented elements: design-brief.md. Actual source render: poster.png. Offline captures: desktop-closed.png, desktop-open.png, mobile-closed.png and mobile-open.png.

Rebuild inside this folder: `python maps.py`; `blender -b -t 1 --factory-startup --python-exit-code 1 -P author.py`; `python build.py`. Tested with Blender 5.2.1, Pillow and NumPy. Viewer bundle adapted from the Canada v2 pilot; build.py embeds the supplied compiled bundle, not an npm rebuild. Editing author.py and rerunning will replace the editable blend.

Run verify_source.py, verify_parity.py and verify_theme.py via Blender in the same manner. Run tests.mjs using node --test, then verify_browser.py, verify_extended.py, verify_snap.py and package_source.py using Python, Playwright and installed Edge. See *-check.json and motion-output.txt. Source ZIP checked byte-for-byte; recovered standalone viewer exercised offline.

Clearance is sampled at 81 poses, not continuous. Touch is desktop Edge emulation, not phone hardware. The stepped wall is an invented arrangement of dressed blocks; the pale surface is procedural rather than scanned limestone. The source poster has visible shadow grain. No minting, deployment or promo.
