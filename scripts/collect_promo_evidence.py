"""Collect promo evidence for remade boxes into the wave ledger that scripts/gallery_remakes.py imports.

For each slug: the raw provider output written by scripts/promo_from_poster.py (<raw>/<slug>.png + <slug>.json
sidecar) becomes preview/<slug>-v2/provider-original.<jpg|png> (bytes unchanged) plus promo.png (a PNG re-encode
of the same decoded pixels, as the ledger requires), a 1200px model|promo comparison.jpg, and an updated row in
evidence/remake-wave-<n>/native.json (poster sha256, provider URL, dimensions, hashes, review notes).

python scripts/collect_promo_evidence.py --wave 2 --raw DIR --slugs a,b,c --notes-file notes.json
notes.json: {"slug": "review note", ...}
"""
import argparse, hashlib, io, json, shutil
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[1]
sha = lambda b: hashlib.sha256(b).hexdigest()
ap = argparse.ArgumentParser()
ap.add_argument('--wave', type=int, required=True)
ap.add_argument('--raw', type=Path, required=True)
ap.add_argument('--slugs', required=True)
ap.add_argument('--notes-file', type=Path, required=True)
a = ap.parse_args()
slugs = [s for s in a.slugs.split(',') if s]
notes = json.loads(a.notes_file.read_text(encoding='utf-8'))
ledger_path = ROOT / f'evidence/remake-wave-{a.wave}/native.json'
ledger = {r['id']: r for r in json.loads(ledger_path.read_text(encoding='utf-8'))}
for slug in slugs:
    side = json.loads((a.raw / f'{slug}.json').read_text(encoding='utf-8'))
    folder = ROOT / 'preview' / f'{slug}-v2'
    poster = (folder / 'poster.png').read_bytes()
    assert sha(poster) == side['posterSha256'], f'{slug}: poster changed since the promo was generated'
    raw = (a.raw / f'{slug}.png').read_bytes()
    assert sha(raw) == side['outSha256'], slug
    ext = {'JPEG': 'jpg', 'PNG': 'png'}.get(side['format'], 'png')
    original = folder / f'provider-original.{ext}'
    for old in folder.glob('provider-original.*'):
        old.unlink()
    original.write_bytes(raw)
    with Image.open(io.BytesIO(raw)) as im:
        image = im.convert('RGB')
    replica = folder / 'promo.png'
    image.save(replica, 'PNG')
    board = Image.new('RGB', (1200, 606), (26, 26, 28))
    draw = ImageDraw.Draw(board)
    for i, p in enumerate([folder / 'poster.png', replica]):
        thumb = ImageOps.contain(Image.open(p).convert('RGB'), (598, 570))
        board.paste(thumb, (i * 600 + (600 - thumb.width) // 2, 32))
        draw.text((i * 600 + 16, 10), f'{slug} | ' + ['MODEL POSTER', 'PROMOTIONAL ILLUSTRATION'][i], fill='white')
    board.save(folder / ('promo-comparison.jpg' if a.wave >= 4 else 'comparison.jpg'), quality=94)
    ledger[slug] = {
        'id': slug, 'provider': 'xai', 'model': side['model'], 'providerUrl': side.get('providerUrl'),
        'original': original.name, 'dimensions': list(image.size), 'sha256': sha(raw),
        'pngSha256': sha(replica.read_bytes()), 'sourceSha256': sha(poster), 'reviewNotes': notes[slug],
    }
    print(slug, image.size, original.name, sha(raw)[:12])
ledger_path.write_text(json.dumps(list(ledger.values()), indent=2) + '\n', encoding='utf-8')
print('ledger rows', len(ledger))
