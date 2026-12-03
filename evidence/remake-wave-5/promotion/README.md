# Wave 5 marketing import

Run from the worktree root in Git Bash. No network, API, paid generation, commit or deployment. The default read-only preflight below checks all 11 real native pairs (ten original calls at $0.220 total, plus the $0.022 Eritrea correction), the $0.242 ledger, the revised immutable model ledger, all 603 currently bound images and 20 new thumbnail/detail WebPs. It exits nonzero on missing or incomplete visual acceptance. The importer never creates the acceptance file.

After reviewing the actual images, the reviewer supplies `evidence/remake-wave-5/visual-acceptance.json`: an object with exactly the ten slug keys from the model ledger. A row is `{"accepted": true, "png_sha256": "<reviewed PNG SHA-256>", "notes": "<public-safe review limitations>"}`. For Eritrea the reviewed PNG hash is mandatory and must select `native/eritrea-call11/promo.png` (`18542cb8929003dc2894da5292cc3e33ec99677ba6ff5f3b5fc2f85a3ab4c045`); its independently pinned JPEG hash is `6bf164ed31359de6edde7d584e0c1413f27f3e07bef951bec1011f952a93cb03`. The original Eritrea native is still checked but is never selected. For the other nine rows the hash and notes are optional; a bare JSON boolean is also supported. Only literal `true` passes. Duplicate keys, missing/extra slugs, mismatched hashes or holds block the entire import. Native hashes are also pinned independently of the verdict file. Review notes are published, not private.

```bash
set -e
ONNX='C:/Users/futur/.hermes/profiles/glm/cache/scratch/yours-live/upscale/realesrgan_x4plus.onnx'
python -B scripts/test_wave5_promotions.py
python -B scripts/wave5_promotions.py --dry-run
python -B scripts/wave5_promotions.py --apply --onnx "$ONNX"
python -B scripts/wave5_promotions.py --verify --onnx "$ONNX"
```

The ONNX argument is a **read-only local** Wave 4 Real-ESRGAN x4plus model; the full SHA-256 must match `ec90f9f71386729be0d7ffb324ac4c61a55f3539c8e7ff42ab57984952005ce9`. The full verify re-runs the local CPU upscale for every accepted native and compares exact WebP bytes. For subsequent fast audits use `python -B scripts/wave5_promotions.py --verify`: this regenerates the 20 standard WebPs and checks the 10 decoded 4Ks against their saved receipt rather than rerunning inference. Use the same Pillow/libwebp, NumPy and ONNX Runtime environment for byte reproduction. Tested environment: Pillow 13.0.0, NumPy 2.5.4, ONNX Runtime 1.31.0.

Apply writes 30 WebPs, `docs/assets/gallery/manifest.json` and `promotion/derivatives.json` only. Existing bindings (`thumbnail`, `image`, `image4k`) are retained. The gallery already labels the image as an illustration, not an actual-model screenshot. Input provenance points to the revised matching poster; no story/model/index or browser changes are required by this importer. The 191 non-target records and all 573 of their image hashes must match `475433996a7aa89b5c73f1275b43c731824494a1`; unexpected manifest drift or current-asset drift is not automatically overwritten. Reapplying a verified release does not rewrite files. Do not run concurrently with another promo importer.
