# Local model/story and legacy QA — not release approval

All commands below ran from the worktree root. Run folders are under `evidence/remake-wave-5/qa/runs/local/`. No `--url`, live request, public edit, provider job or wallet action. `Q=evidence/remake-wave-5/qa/verify.py`.

| Command | Exit | Evidence |
|---|---:|---|
| `python -B "$Q" offline` | 0 | `20261203T011037648065Z-offline/`: ten byte-checked viewers; original offline browser scripts, desktop and emulated touch, per-ID JSON and captures |
| `python -B "$Q" existing` | 0 | `20261203T011051335380Z-existing/`: integrated runtime (desktop, 390 touch and four inert fallback/text fixtures); classic model browser; legacy gallery browser body; `gallery_models.py --stories`; all five `test_data.py` tests |
| `python -B "$Q" desktop --headed` | 0 | `20261203T011051335441Z-desktop/`: all ten selected designs, filters, opens, lid pixels, close/focus, homepage journeys |
| `python -B "$Q" touch390 --headed` | 0 | `20261203T011154290175Z-touch390/`: same journey at 390px with touch emulation, not a physical phone |
| `python -B scripts/test-gallery.py --remake-wave-4 --output evidence/remake-wave-5/qa/runs/local/20261203T011245Z-legacy-wave4` | 0 | `20261203T011245Z-legacy-wave4/legacy-wave4.txt`: separate full original CLI, including the prior-art preflight, keyboard, search, five widths, six homepage links, 402 image decodes. This tests the **prior art state**, not the incoming promos. |
| `python -B evidence/remake-wave-5/qa/model_catalog.py` | 0 | `20261203T011342046021Z-model-catalog/`: `bindings.jsonl` has 201 distinct IDs. Chrome fetched and hashed all GLBs, parsed all rigs, and hashed and decoded all 201 model posters. No console/page errors. |

Exact bindings: 201 story version/digest and source commit/path pairs matched the actual model index and local GLB bytes (320,396,644 bytes). All ten selected v2s matched the candidate ledger, including revised Eswatini. Exactly 191 other story and model index rows were unchanged against `475433996a7aa89b5c73f1275b43c731824494a1`. The existing source gate also checked bytes against the historical Git sources and validated the rigs.

One QA-harness failure, not a product waiver: `20261203T011220195535Z-model-catalog/` stopped before recording any bindings because the grid alone did not initialize Three's import map (`Failed to resolve module specifier "three"`). The model-only verifier now opens and closes the real Eswatini canvas before catalog parsing, as the existing full verifier does. Assertions unchanged; all 201 rows passed on rerun.

Parent release gate remains open: after importer completion on stable bytes, run importer/promo acceptance, `verify.py existing` and `verify.py browser --headed` **without** `--baseline`. The legacy wrapper ran the browser body because its historical CLI has no Wave 5 entry; do not treat its Wave 4 preflight as the Wave 5 release oracle. After independently confirming deployment, parent owns `existing --url` and `browser --headed --url` per README. No final promo or live result is claimed here.
