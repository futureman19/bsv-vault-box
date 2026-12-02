# Equatorial Guinea / Bioko Tide
Open `equatorial-guinea-v2.html` directly offline. Editable `equatorial-guinea.blend`, exported `equatorial-guinea.glb`, actual source render `poster.png`, and desktop/mobile review board `comparison.jpg`.

The mountain and the two turtles read in the source poster and desktop view. At mobile scale the smaller turtle loses shell detail. Canopy crowns resemble beads and the shallow water reads as a raised inlay. Both the source render and comparison board were visually inspected. Source poster shows some sample grain. There is no user art approval or physical-phone performance claim.

No paid calls or external media. The Angola wave-4 mechanism, runtime, and generic fittings are reused; new country relief, fauna and maps are procedural. See design-brief.md for geographic/craft references. This is cosmetic only.

Validation: GLTFLoader decoded 35,424 triangles; no nonfinite vertices or degenerate triangles. Saved-source parity maximum error 1.71e-07. See source-check.json (81 sampled poses, not continuous collision proof), hinge-attachment-check.json, theme-check.json, parity-check.json, browser-check.json, extended-check.json, motion-output.txt and delivery-check.json. No-JS and corrupt-input poster fallbacks were exercised.

Reproduction: Python with Pillow and NumPy: run maps.py. Blender 5.2.1: run author.py with `-b -t 2 --factory-startup --python-exit-code 1 --python author.py`; this replaces authored source. Run build.py with the shipped classic viewer bundle. Run Blender verify_theme.py, verify_source.py and verify_parity.py using the same Blender flags. Run node --test tests.mjs; Python Playwright with installed Edge: verify_browser.py, verify_extended.py, comparison.py, package_source.py. The ZIP contains recovery assets rather than a Blender or browser installation.
