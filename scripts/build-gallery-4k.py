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
parser.add_argument('--remake-wave-3', action='store_true', help='rebuild exactly the ten wave 3 variants')
args = parser.parse_args()
only = {s for s in args.only.split(',') if s}
if args.only and not only: parser.error('--only needs at least one slug')
if args.remake_wave_3:
    if args.only: parser.error('--remake-wave-3 already fixes the exact roster; omit --only')
    from gallery_remakes import WAVES, validate_wave3_4k, wave
    wave(number=3, require4k=False)  # requires a successfully applied standard overlay
    only = WAVES[3][2]
    rows = {r['id']: r for r in json.loads((ROOT / 'evidence/remake-wave-3/native.json').read_bytes())}

sha = lambda data: hashlib.sha256(data).hexdigest()
manifest_path = GALLERY / 'manifest.json'
manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
written = 0
pending = {}
for entry in manifest['entries']:
    slug = entry['id']
    if only and slug not in only:
        continue
    png = args.upscaled / f'{slug}.png'
    meta = json.loads((args.upscaled / f'{slug}.json').read_text(encoding='utf-8'))
    raw = png.read_bytes()
    assert sha(raw) == meta['pngSha256'], slug
    meta.setdefault('sourceKind', 'shipped-webp' if meta['source'].lower().endswith('.webp') else 'provider-native-png')
    if meta['sourceKind'] != 'shipped-webp' and not args.remake_wave_3:
        # Provider-native PNG: must carry the same pixels as the pinned webp (same dimensions).
        assert (meta['sourceW'], meta['sourceH']) == (entry['image']['width'], entry['image']['height']), slug
    elif meta['sourceKind'] == 'shipped-webp':
        assert meta['sourceSha256'] == entry['image']['sha256'], slug
    with Image.open(io.BytesIO(raw)) as original:
        assert original.format == 'PNG', slug
        image = original.convert('RGB')
    assert image.size == (meta['outW'], meta['outH']) == (meta['sourceW'] * 4, meta['sourceH'] * 4), slug
    name = f'{slug}-4k.webp'
    buffer = io.BytesIO()
    image.save(buffer, 'WEBP', quality=85, method=4)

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
    if args.remake_wave_3:
        validate_wave3_4k(entry, rows[slug], record)
        pending[GALLERY / name] = buffer.getvalue()
    else:
        (GALLERY / name).write_bytes(buffer.getvalue())
    written += 1
if args.remake_wave_3:
    assert written == len(pending) == len(only)
    for path, data in pending.items():
        path.write_bytes(data)
manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\r\n')
print(json.dumps({'image4k': written, 'total4k': sum('image4k' in e for e in manifest['entries'])}))
