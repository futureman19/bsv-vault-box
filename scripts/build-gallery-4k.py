"""Derive 4K gallery variants from Real-ESRGAN upscales of the pinned originals.

Reads <upscaled>/<slug>.png (4x) plus <upscaled>/<slug>.json written by the upscale batch
(source path, source sha256, source dimensions), writes docs/assets/gallery/<slug>-4k.webp
(quality 85) and records `image4k` on each manifest entry. The 1072px `image` stays untouched:
it is the pinned provider original that scripts/test-gallery-promotions.py verifies.

python scripts/build-gallery-4k.py --upscaled DIR [--only slug,slug]
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
GALLERY = ROOT / 'docs/assets/gallery'
MODEL_SHA = 'ec90f9f7'
parser = argparse.ArgumentParser()
parser.add_argument('--upscaled', type=Path, required=True)
parser.add_argument('--only', default='')
args = parser.parse_args()
only = {s for s in args.only.split(',') if s}
if args.only and not only: parser.error('--only needs at least one slug')

sha = lambda data: hashlib.sha256(data).hexdigest()
manifest_path = GALLERY / 'manifest.json'
manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
written = 0
for entry in manifest['entries']:
    slug = entry['id']
    if only and slug not in only:
        continue
    png = args.upscaled / f'{slug}.png'
    meta = json.loads((args.upscaled / f'{slug}.json').read_text(encoding='utf-8'))
    raw = png.read_bytes()
    assert sha(raw) == meta['pngSha256'], slug
    meta.setdefault('sourceKind', 'shipped-webp' if meta['source'].lower().endswith('.webp') else 'provider-native-png')
    if meta['sourceKind'] != 'shipped-webp':
        # Provider-native PNG: must carry the same pixels as the pinned webp (same dimensions).
        assert (meta['sourceW'], meta['sourceH']) == (entry['image']['width'], entry['image']['height']), slug
    else:
        assert meta['sourceSha256'] == entry['image']['sha256'], slug
    image = Image.open(io.BytesIO(raw)).convert('RGB')
    assert image.size == (meta['outW'], meta['outH']) == (meta['sourceW'] * 4, meta['sourceH'] * 4), slug
    name = f'{slug}-4k.webp'
    buffer = io.BytesIO()
    image.save(buffer, 'WEBP', quality=85, method=4)
    (GALLERY / name).write_bytes(buffer.getvalue())
    record = {
        'src': f'assets/gallery/{name}', 'width': image.width, 'height': image.height,
        'bytes': len(buffer.getvalue()), 'sha256': sha(buffer.getvalue()),
        'upscale': {
            'tool': 'Real-ESRGAN', 'model': 'realesrgan-x4plus', 'modelSha256Prefix': MODEL_SHA,
            'kind': 'AI super-resolution of the pinned original; same artwork, 4x pixels',
            'sourceKind': meta['sourceKind'], 'sourceSha256': meta['sourceSha256'],
            'sourceWidth': meta['sourceW'], 'sourceHeight': meta['sourceH'],
        },
    }
    # Keep field order: id, name, category, imageType, provenance, image, thumbnail, image4k
    entry['image4k'] = record
    written += 1
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\r\n')
print(json.dumps({'image4k': written, 'total4k': sum('image4k' in e for e in manifest['entries'])}))
