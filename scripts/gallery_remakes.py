"""Bounded, reproducible wave overlays on pinned gallery releases."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'docs/assets/gallery/manifest.json'
# Wave 1 also pins the posters to historical Git blobs. Wave 2 posters are
# new inputs: their identity is pinned directly in the native evidence ledger.
from wave5_promotions import IDS as WAVE5_IDS, BASE as WAVE5_BASE, MODEL_REF as WAVE5_MODEL_REF

from wave7_release import BASE as WAVE7_BASE, CALLS as WAVE7_CALLS

WAVES = {
    7: (WAVE7_BASE, None, set(WAVE7_CALLS)),
    6: ('9aa2b9a80e752d1d2bbdadb0a848b06e5dd29806', '42ee39658cc03815352ff45b4350c5852fc37854',
        set('italy latvia libya lithuania luxembourg mali mauritania mauritius nauru nicaragua'.split())),
    5: (WAVE5_BASE, WAVE5_MODEL_REF, WAVE5_IDS),
    4: ('f0b2dece779f414f88b9d72c53e3598bbd27cf1e', 'ea30188f65ee9d105d5950a6f5c07e2395875efc',
        {'angola', 'barbados', 'brunei', 'armenia', 'bahrain', 'bosnia-and-herzegovina', 'burundi', 'cameroon', 'azerbaijan', 'bolivia'}),
    1: ('6cda0be65d4a9a3b1fcb531d7cd735f497572ed9', '385f2fba8655cfafc10e05aced5d5b659020ccee',
        {'philippines', 'north-korea', 'canada', 'russia', 'bahamas'}),
    2: ('14567c1ee509dcaf89c4df7b48b0bf7ce7b052c3', None,
        {'costa-rica', 'cuba', 'czechia', 'germany', 'greece', 'india', 'israel', 'japan', 'mexico', 'morocco'}),
    3: ('cd9f3ce3f397086df8d98aa863e3c6d0eea7b7e8', None,
        {'central-african-republic', 'palestine', 'qatar', 'samoa', 'saudi-arabia', 'somalia',
         'south-korea', 'thailand', 'united-kingdom', 'united-arab-emirates'}),
}


def wave_args(parser):
    group = parser.add_mutually_exclusive_group()
    for number in WAVES:
        group.add_argument(f'--remake-wave-{number}', dest='number', action='store_const', const=number)


def dispatch(write):
    if not any(a.startswith('--remake-wave-') for a in sys.argv[1:]):
        return
    parser = argparse.ArgumentParser()
    wave_args(parser)
    if write:
        parser.add_argument('--dry-run', action='store_true', help='validate candidate and current release without writing')
    args = parser.parse_args()
    wave(write=write, number=args.number, dry_run=getattr(args, 'dry_run', False))
    raise SystemExit(0)


def blob(ref, path):
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', f'{ref}:{path}'])


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate_wave3_4k(entry, record, meta):
    slug = entry['id']
    up = meta['upscale']
    assert meta['src'] == f'assets/gallery/{slug}-4k.webp', slug
    source_hash, size = {
        'provider-native-png': (record['pngSha256'], record['dimensions']),
        'shipped-webp': (entry['image']['sha256'], [entry['image']['width'], entry['image']['height']]),
    }[up['sourceKind']]
    assert source_hash == up['sourceSha256'] and size == [up['sourceWidth'], up['sourceHeight']], slug
    assert [x * 4 for x in size] == [meta['width'], meta['height']], slug
    assert (up['tool'], up['model'], up['modelSha256Prefix']) == ('Real-ESRGAN', 'realesrgan-x4plus', 'ec90f9f7'), slug


def wave(write=False, number=1, dry_run=False, require4k=True):
    if not __debug__:
        raise RuntimeError('Gallery gates require Python assertions (no -O)')
    base, checkpoint, ids = WAVES[number]
    if number == 7:
        from wave7_release import gate
        return gate(apply=write and not dry_run)
    if number == 6:
        from wave6_promotions import gate
        return gate(apply=write and not dry_run)
    if number == 5:
        from wave5_promotions import gate
        if write and not dry_run:
            raise ValueError('Use wave5_promotions.py --apply --onnx <pinned model> for Wave 5')
        gate('dry-run' if dry_run else 'verify', None)
        return json.loads(blob(base, MANIFEST))
    records = json.loads((ROOT / f'evidence/remake-wave-{number}/native.json').read_bytes())
    assert len(records) == len(ids) and {r['id'] for r in records} == ids, 'unexpected wave roster'
    frozen = blob(base, MANIFEST)
    site = json.loads(frozen)
    current = json.loads((ROOT / MANIFEST).read_bytes())
    entries = {e['id']: e for e in site['entries']}
    assert len(entries) == len(site['entries']) == 201 and ids <= entries.keys()
    assert Counter(e['category'] for e in entries.values()) == {'Country': 195, 'Ocean': 5, 'Moon': 1}
    assert len({e[k]['src'] for e in entries.values() for k in ('thumbnail', 'image')}) == 402
    files = {}
    for r in records:
        slug = r['id']
        folder = f'preview/{slug}-v2'
        poster = f'{folder}/poster.png'
        source = (ROOT / poster).read_bytes()
        if checkpoint:
            assert blob(checkpoint, poster) == source, poster
        assert digest(source) == r['sourceSha256'], poster
        allowed_names = {'provider-original.jpg': 'JPEG'}
        if number >= 3:
            allowed_names['provider-original.png'] = 'PNG'
            with Image.open(io.BytesIO(source)) as model_poster:
                assert model_poster.format == 'PNG', poster
                model_poster.load()
        assert r['original'] in allowed_names, slug
        native = (ROOT / folder / r['original']).read_bytes()
        png = (ROOT / folder / 'promo.png').read_bytes()
        assert digest(native) == r['sha256'] and digest(png) == r['pngSha256'], slug
        with Image.open(io.BytesIO(native)) as original:
            assert original.format == allowed_names[r['original']] and getattr(original, 'n_frames', 1) == 1, slug
            pixels = original.convert('RGBA')
            image = original.convert('RGB')
        with Image.open(io.BytesIO(png)) as replica:
            assert replica.format == 'PNG' and list(image.size) == r['dimensions'] and replica.size == image.size, slug
            assert replica.n_frames == 1 and pixels.tobytes() == replica.convert('RGBA').tobytes(), slug
        assert isinstance(r.get('reviewNotes'), str) and r['reviewNotes'].strip(), (slug, 'missing reviewNotes')
        e = entries[slug]
        e['imageType'] = 'Promotional art'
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
    site['imageTypeCounts'] = dict(Counter(e['imageType'] for e in entries.values()))
    baseline = json.loads(frozen)
    if number >= 3:
        # Unlike earlier releases, this base pins every 4K file. Do not inherit
        # untouched metadata from the worktree. On replay keep valid new 4Ks.
        rows = {r['id']: r for r in records}
        cur_entries = {e['id']: e for e in current['entries']}
        for old in baseline['entries']:
            slug = old['id']
            pinned = old['image4k']
            meta = cur_entries[slug].get('image4k')
            if slug in ids:
                entries[slug].pop('image4k')
                if meta is not None and meta != pinned:
                    validate_wave3_4k(entries[slug], rows[slug], meta)
                    entries[slug]['image4k'] = meta
                elif not write and require4k:
                    raise ValueError(f'{slug}: missing rebuilt 4K')
            expected = entries[slug].get('image4k', pinned)
            raw = (ROOT / 'docs' / expected['src']).read_bytes()
            assert digest(raw) == expected['sha256'] and len(raw) == expected['bytes'], (slug, '4K')
        assert current == site or (write and current == baseline), 'gallery manifest is not the expected release'
    else:
        # Waves 1 and 2 predate the pinned 4K release.
        current_by_id = {e['id']: e for e in current['entries']}
        for e in site['entries']:
            cur = current_by_id[e['id']]
            if 'image4k' in cur and e['id'] not in ids: e['image4k'] = cur['image4k']
        current_cmp = json.loads(json.dumps(current))
        for e in current_cmp['entries']:
            if e['id'] in ids: e.pop('image4k', None)
        baseline_cmp = json.loads(json.dumps(baseline))
        for e in baseline_cmp['entries']: e.pop('image4k', None)
        current_no4k = json.loads(json.dumps(current))
        for e in current_no4k['entries']: e.pop('image4k', None)
        assert current_cmp == site or (write and current_no4k == baseline_cmp), 'gallery manifest is not the expected release'
    # Validate every file before the first write; the untouched entries and
    # hashes come from the immutable baseline, never the working manifest.
    for old in baseline['entries']:
        slug = old['id']
        for key in ('thumbnail', 'image'):
            meta = entries[slug][key]
            data = (ROOT / 'docs' / meta['src']).read_bytes()
            allowed = {meta['sha256']}
            if write and slug in ids:
                allowed.add(old[key]['sha256'])
            assert digest(data) in allowed, (slug, key)
    if write and not dry_run:
        for path, raw in files.items():
            path.write_bytes(raw)
        (ROOT / MANIFEST).write_text(json.dumps(site, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    print(f'PASS wave {number}{" preflight (no writes)" if dry_run else ""}: {len(ids)} pinned posters and native/PNG pairs, {len(files)} direct derivatives, {len(entries)-len(ids)} other entries and {2*(len(entries)-len(ids))} other images preserved')
    return baseline
