# Wave 5 read-only verification

From the worktree root in Git Bash, with Python Playwright, Pillow, installed Chrome and Edge, and historical Git objects available. No install, deployment, provider call, wallet, or generation is part of these commands. Keep the input checkout stable during each release run. Use `-B`, not `-O`.

```bash
Q=evidence/remake-wave-5/qa/verify.py
python -B "$Q" offline
python -B "$Q" existing
python -B "$Q" browser --headed
# Only after the parent independently confirms deployment of the candidate:
python -B "$Q" existing --url https://boxsv.com/gallery.html
python -B "$Q" browser --headed --url https://boxsv.com/gallery.html
```

Each command must exit zero. `--headed` opens visible Chrome windows; omitting it still uses the real browser engine. 390×844 is Chrome touch emulation (native taps/CDP touch drag), **not a physical phone**. The gallery itself needs HTTP; an owned ephemeral loopback server supplies the local gallery. The ten self-contained model viewers are separately exercised with networking disabled at `file://`. The live suite uses same-origin GETs and real responses, not local fixtures. Browser catalog verification reads every full-size asset; allow sufficient time and bandwidth.

- `offline` runs the actual ten asset-specific `verify_browser.py` suites on byte-checked copies of their HTML inside this QA directory. Per-design desktop, touch, lid, rotation/reset, reduced-motion, overflow and fallback checks and original screenshots are retained. No writes to `preview/`. Does not prove a live website can reload without a network.
- `existing` runs `scripts/gallery-stories/test_runtime.py` unmodified (desktop/390, pixel rotation/play/pause/reset, story disclosure, deeplinks; escaping/version/hash/corruption fixtures **only locally**). Local also invokes `test-gallery-model-browser.py`, `test-gallery.py`, `gallery_models.py --stories` and `gallery-stories/test_data.py -v`. Every child gets a separate log, a failed child makes the stage fail. If the historical `test-gallery.py` CLI has no Wave 5 yet, `legacy_gallery.py` executes its exact original browser body, not its historical Wave 4 build preflight. When Wave 5 CLI exists it executes the whole suite. A stale historical data/model oracle is a failed gate, not a waiver.
- `browser` runs `catalog`, `desktop`, and `touch390` (each can also be run individually). `catalog` verifies all 201 thumbnail, primary, 4K, rendered poster and GLB responses against local SHA-256 and byte length. Browser decodes all four raster sets, checks declared art dimensions, and parses each GLB with the deployed Three GLTFLoader, checking mesh and rig presence. Also hashes the fetched homepage/gallery entrypoints, JS/CSS, favicon, three catalogs and renderer JS dependencies. Live text SHA expectations use the Git blob when it differs from checkout bytes by newline conversion alone; binary assets are exact. Each response has a row in `served.jsonl`. The release gate requires exactly the ten Wave 5 bindings and changed art triplets, including the revised Eswatini GLB, and all other 191 metadata triples frozen against `475433996a7aa89b5c73f1275b43c731824494a1`.
- Both journeys exercise category, combined search, empty/reset, all ten card opens, actual canvas, lid open and close pixels, bound story/sources, promo and 4K targets, close/focus restoration; Eswatini additionally exercises drag/reset and a real 4K popup. Also exercise invalid hash, six homepage deep links and return, keyboard modal entry (desktop), containment, Escape, backdrop, and overflow. Read `existing` and `browser` together; neither substitutes for the other.
- Each invocation creates a fresh `runs/{baseline,local,live}/<UTC>-<stage>/report.json`; screenshots, per-response evidence and child logs stay beside it. Partial or nonzero results never count as release passes. No files are written outside this QA folder in the repository.

`--baseline` is for an explicitly non-release rehearsal on the current working tree, not a reconstruction of pristine master: collaborators may already have integrated some new assets. It skips the selected-ten release-identity assertion but not roster, all-asset digest/decoding, or preserved-row checks. Do not supply it for release. Do not combine it with `--url`.
