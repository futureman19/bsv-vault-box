"""Bounded, reproducible wave overlay on the previously published gallery."""
import hashlib
import io
import json
import subprocess
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = '6cda0be65d4a9a3b1fcb531d7cd735f497572ed9'
CHECKPOINT = '385f2fba8655cfafc10e05aced5d5b659020ccee'
MANIFEST = 'docs/assets/gallery/manifest.json'
IDS = {'philippines', 'north-korea', 'canada', 'russia', 'bahamas'}


def blob(ref, path):
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', f'{ref}:{path}'])


def digest(data):
    return hashlib.sha256(data).hexdigest()


def wave(write=False):
    records = json.loads((ROOT / 'evidence/remake-wave-1/native.json').read_bytes())
    assert len(records) == len(IDS) and {r['id'] for r in records} == IDS
    site = json.loads(blob(BASE, MANIFEST))
    current = json.loads((ROOT / MANIFEST).read_bytes())
    old_entries = {e['id']: e.copy() for e in site['entries']}
    entries = {e['id']: e for e in site['entries']}
    files = {}
    for r in records:
        slug = r['id']
        folder = f'preview/{slug}-v2'
        poster = f'{folder}/poster.png'
        assert blob(CHECKPOINT, poster) == (ROOT / poster).read_bytes()
        assert digest((ROOT / poster).read_bytes()) == r['sourceSha256']
        native = (ROOT / folder / 'provider-original.jpg').read_bytes()
        png = (ROOT / folder / 'promo.png').read_bytes()
        assert digest(native) == r['sha256'] and digest(png) == r['pngSha256']
        image = Image.open(io.BytesIO(native)).convert('RGB')
        replica = Image.open(io.BytesIO(png))
        assert replica.format == 'PNG' and list(image.size) == r['dimensions'] and replica.size == image.size
        assert image.tobytes() == replica.convert('RGB').tobytes()
        e = entries[slug]
        e['provenance'] = dict(kind='AI-generated promotional illustration; not an actual-model screenshot', provider=r['provider'], model=r['model'], source=poster, sourceSha256=r['sourceSha256'], sha256=r['sha256'], nativeDimensions=r['dimensions'], reviewStatus='reviewed-with-limitations', reviewNotes=r['reviewNotes'], exactModelEquivalenceClaimed=False, transform='Proportional WebP from provider original; no cropping or padding')
        for key, bound, quality in [('thumbnail', 600, 80), ('image', 1400, 85)]:
            scaled = image.copy()
            scaled.thumbnail((bound, bound), Image.Resampling.LANCZOS)
            out = io.BytesIO()
            scaled.save(out, 'WEBP', quality=quality, method=6)
            raw = out.getvalue()
            src = e[key]['src']
            e[key] = dict(src=src, width=scaled.width, height=scaled.height, bytes=len(raw), sha256=digest(raw))
            files[ROOT / 'docs' / src] = raw
    # Reject newer or unrelated release changes rather than replacing them.
    assert current == site or current == json.loads(blob(BASE, MANIFEST))
    for slug, e in entries.items():
        for key in ('thumbnail', 'image'):
            data = (ROOT / 'docs' / e[key]['src']).read_bytes()
            allowed = {e[key]['sha256']}
            if write and slug in IDS:
                allowed.add(old_entries[slug][key]['sha256'])
            assert digest(data) in allowed, (slug, key)
    if write:
        for path, raw in files.items():
            path.write_bytes(raw)
        (ROOT / MANIFEST).write_text(json.dumps(site, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    else:
        assert current == site
        assert all(path.read_bytes() == raw for path, raw in files.items())
    print('PASS wave 1: 5 frozen posters, native and PNG pixel parity, 10 direct derivatives, 196 other entries and 392 other images preserved')
