# Wave 6 — offline gallery review

Open `index.html` from a checkout. It links to the ten accepted interactive viewers under `preview/`, not the production gallery. Click an illustration for its full-resolution WebP, or choose **Model poster** to see the model rather than the promotional interpretation. Both image types are AI-upscaled, not native 4K. Neither changes the interactive model.

`derivatives.json` identifies exact inputs, outputs, dimensions, transforms and the required local ONNX digest. To rebuild from the repository root, run `python evidence/remake-wave-6/display.py <local-realesrgan-x4plus.onnx>` with ONNX Runtime CPU, Pillow and NumPy, then run `stage_gallery.py` and `check_display.py` from the same folder using their repo-relative paths. The browser check uses installed Chrome via Playwright. A 390px touch-emulated viewport is not a physical phone or Safari test. No publication is authorized.
