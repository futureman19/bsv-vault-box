# Wave 6 public gallery browser gate

Run from the repository root with Python, Pillow, Playwright and installed Chrome:

```
python evidence/remake-wave-6/public-browser/check.py --baseline
python evidence/remake-wave-6/public-browser/check.py
```

The first command serves the actual pre-import `docs/` Git blobs at `f49eabb17b948601628a2b318a4489734be6ab2e` on loopback. On desktop and 390px touch emulation, it requires all ten cards to be searchable but their model and 4K promotional hashes to differ from Wave 6. Italy also exercises the full legacy interaction flow. `runs/20261205T070026286743Z-baseline/` passed 20/20 with four screenshots. These are **pre-import screenshots**, not Wave 6 acceptance evidence.

The second command serves this worktree's actual `docs/gallery.html` on loopback, not the review gallery or the deployed website. For each country at each width it requires the Wave 6 model and 4K art, thumbnail decode, actual dialog artwork and story, browser-decoded 4K dimensions and digest, working WebGL, visible lid and orientation changes, restored reset pose, rotation controls, dialog dismissal/focus restoration, and no horizontal overflow. It writes a new timestamped report and representative Italy screenshots. Inspect `pass` and `errors` in the report; the process exits nonzero on failure. `runs/20261205T065716560843Z-acceptance/` documents expected rejection before art import, not a product regression.

An initial mutable baseline overlapped the model import, so use the pinned baseline for repeatability. During calibration, an instantaneous synthetic touch drag suppressed the next tap's click in Chrome; the harness uses a paced drag with a stationary release and still requires the first post-drag reset tap to restore the rendered pose. Screenshots and tests use installed desktop Chrome, not Safari or a physical phone. Nothing is published.
