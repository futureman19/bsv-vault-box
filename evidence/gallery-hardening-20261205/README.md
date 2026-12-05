# BoxSV gallery: supplementary catalog failure

Base: `241c4cc5de564f546ad3e986faf6f93a25f2669f` (HEAD and origin/master); `git status --short` was empty before edits. Public baseline: `https://boxsv.com/gallery.html`, read-only. It loaded 201 cards without HTTP errors at widths 1280, 390 and 320. No production outage was observed or simulated on the live origin.

On the local base, returning HTTP 503 for stories.json hid every artwork even though the art manifest and images loaded normally. With the change, the same fault leaves all 201 cards searchable. Italy opens with decoded artwork and its rendered poster, without displaying an unverified story or loading an unmatched 3D model. A missing model index follows the same policy; failure of the primary art manifest still exposes the retry action.

## Evidence

- `public/`, `before/`, `after/`: screenshots `gallery-{1280,390,320}.jpg` and machine measurements in `probe.json`; `after/fallback-*.jpg` shows the degraded dialog. Run `probe.py public|before|after` against the corresponding revision.
- `final/results.json` and PNGs: full local gallery acceptance passed. 201 designs; 603 file hashes/dimensions; 402 browser image decodes; search, filters, deep links, dialog keyboard/focus and responsive checks passed at the applicable widths. Missing story catalog, model index and primary manifest were separately exercised.
- `python scripts/test-gallery-model-browser.py`: passed real WebGL lid, reset, keyboard/touch, reduced motion, renderer failure, cleanup and all ten Wave 6 camera profiles.
- `wave6/report.json` and JPGs: `python evidence/remake-wave-6/public-browser/check.py` passed 20/20 cases, no errors. This script serves local docs, not the public domain. Its new timestamped output was moved unchanged under this evidence directory.
- CLI deviation: the requested `--number 6` initially exited 2 (only `--remake-wave-6` existed). The owned gallery test now accepts both forms. The exact requested invocation passed.

No artwork, model bytes or catalogs changed. No push or deployment. Chromium viewport/touch emulation does not establish physical-phone or Safari behavior; those remain manual checks after independent review.
