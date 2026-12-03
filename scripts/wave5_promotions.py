"""Offline Wave 5 marketing overlay. No generation API, network, model or story writes."""
import argparse
import copy
import hashlib
import io
import json
import os
import subprocess
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
E = ROOT / 'evidence/remake-wave-5'
MANIFEST = 'docs/assets/gallery/manifest.json'
BASE = '475433996a7aa89b5c73f1275b43c731824494a1'
MODEL_REF = '2faf1ec376c51b7def25656d7f9c6c7a9dd1800c'
ONNX = 'ec90f9f71386729be0d7ffb324ac4c61a55f3539c8e7ff42ab57984952005ce9'
NATIVES = '2df5e378ccfb323038963f771283b659c52dd3d1635ef3b747d4b5a9bf76c321'
CORRECTION_JPEG = '6bf164ed31359de6edde7d584e0c1413f27f3e07bef951bec1011f952a93cb03'
CORRECTION_PNG = '18542cb8929003dc2894da5292cc3e33ec99677ba6ff5f3b5fc2f85a3ab4c045'
IDS = set('croatia denmark eritrea estonia eswatini france equatorial-guinea guyana honduras hungary'.split())
KEYS = ('thumbnail', 'image', 'image4k')
RECEIPT = E / 'promotion/derivatives.json'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unique(pairs):
    result = {}
    for k, v in pairs:
        check(k not in result, f'duplicate JSON key: {k}')
        result[k] = v
    return result


def load(raw):
    return json.loads(raw, object_pairs_hook=unique)


def blob(ref, path):
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', f'{ref}:{path}'])


def keyed(rows, key):
    result = unique([(r[key], r) for r in rows])
    check(set(result) == IDS, f'wrong roster: missing/extra {sorted(set(result) ^ IDS)}')
    return result


def inputs():
    path = 'evidence/remake-wave-5/model-ledger.json'
    raw = (ROOT / path).read_bytes().replace(b'\r\n', b'\n')
    check(raw == blob(MODEL_REF, path), 'model ledger changed')
    models = keyed(load(raw), 'id')
    ledger = load((E / 'spend-ledger.json').read_bytes())
    calls = ledger['calls']; check(len(calls) == 11, 'expected exactly eleven provider calls')
    rows = keyed(calls[:10], 'slug')
    check(all(r.get('attempt', 1) == 1 for r in calls[:10]), 'unexpected original attempt')
    check(len({r['idempotency'] for r in calls}) == 11, 'duplicate call identity')
    correction = calls[10]
    check(correction['slug'] == 'eritrea' and correction['attempt'] == 2 and correction['http_status'] == 200, 'unexpected correction')
    check((correction['native_sha256'], correction['png_sha256']) == (CORRECTION_JPEG, CORRECTION_PNG), 'wrong correction hashes')
    pairs = '\n'.join(f"{s}:{rows[s]['png_sha256']}:{rows[s]['native_sha256']}" for s in sorted(IDS))
    check(sha(pairs.encode()) == NATIVES, 'provider output roster differs from the ten recorded calls')
    images, total = {}, Decimal(0)
    for i, r in enumerate(calls):
        s = r['slug']
        p = models[s]['poster']; poster = (ROOT / p['path']).read_bytes()
        check(sha(poster) == p['sha256'] == r['poster_sha256'], f'{s}: wrong source poster')
        check(r['status'] == 'ok' and r['model'] == 'grok-imagine-image' and r['format'] == 'JPEG', f'{s}: provider status/model/format')
        cost = Decimal(r['cost_usd']); usage = r['usage']
        reported = (Decimal(str(usage['cost_in_usd'])) if 'cost_in_usd' in usage else Decimal(usage['cost_in_usd_ticks']) / 10**10)
        check(cost == reported and cost >= 0, f'{s}: cost mismatch'); total += cost
        check(cost == Decimal('0.022'), f'{s}: wrong per-call spend')
        if i == 9: check(total == Decimal('0.220'), 'original spend mismatch')
        folder = E / 'native' / (s if i < 10 else 'eritrea-call11')
        original, png = [(folder / file).read_bytes() for file in ('original.jpeg', 'promo.png')]
        check(sha(original) == r['native_sha256'] and sha(png) == r['png_sha256'], f'{s}: native hash mismatch')
        with Image.open(io.BytesIO(original)) as a, Image.open(io.BytesIO(png)) as b:
            check((a.format, b.format) == ('JPEG', 'PNG') and list(a.size) == r['dimensions'] and a.size == b.size and b.n_frames == 1, f'{s}: format/size')
            check(a.convert('RGBA').tobytes() == b.convert('RGBA').tobytes(), f'{s}: replica pixels differ')
            images[s] = b.convert('RGB')
    rows['eritrea'] = correction
    check(total == Decimal(ledger['actual_total_usd']) == Decimal('0.242'), 'recorded spend mismatch')
    return models, rows, images


def acceptance(rows):
    verdicts = load((E / 'visual-acceptance.json').read_bytes())
    check(isinstance(verdicts, dict) and set(verdicts) == IDS, 'acceptance must cover exactly the ten slugs')
    notes = {}
    for s, item in verdicts.items():
        item = item if isinstance(item, dict) else {'accepted': item}
        check(item.get('accepted') is True, f'{s}: no affirmative boolean acceptance')
        check(item.get('png_sha256', rows[s]['png_sha256']) == rows[s]['png_sha256'], f'{s}: acceptance hash mismatch')
        if s == 'eritrea': check(item.get('png_sha256') == CORRECTION_PNG, 'eritrea: correction approval must bind call 11')
        notes[s] = item.get('reviewNotes', item.get('notes', item.get('note', 'Visually accepted for promotional use; illustration details may differ from the model.')))
        check(isinstance(notes[s], str) and notes[s].strip(), f'{s}: invalid review notes')
    return notes


def encoder(path):
    import numpy as np
    import onnxruntime as ort
    check(path and sha(Path(path).read_bytes()) == ONNX, 'missing or incorrect x4plus ONNX model')
    opts = ort.SessionOptions(); opts.intra_op_num_threads = 4
    sess = ort.InferenceSession(str(path), opts, providers=['CPUExecutionProvider'])
    def upscale(im):
        # The Wave 4 fixed-size tile and edge-padding recipe, clipped back to native bounds.
        out = Image.new('RGB', (im.width * 4, im.height * 4))
        for y in range(0, im.height, 488):
            for x in range(0, im.width, 536):
                tile = im.crop((x, y, x+536, y+488))
                tensor = (np.asarray(tile).astype(np.float32)/255).transpose(2, 0, 1)[None]
                arr = sess.run(None, {'input': tensor})[0][0].transpose(1, 2, 0)
                out.paste(Image.fromarray((arr.clip(0, 1)*255).astype('uint8')), (x*4, y*4))
        return out
    return upscale


def webp(im, quality, method):
    out = io.BytesIO(); im.save(out, 'WEBP', quality=quality, method=method)
    return out.getvalue()


def replace(path, raw):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(raw); f.close(); os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def gate(mode, model):
    models, rows, images = inputs()
    base = load(blob(BASE, MANIFEST)); site = copy.deepcopy(base)
    manifest_path = ROOT / MANIFEST; current_raw = manifest_path.read_bytes(); current = load(current_raw)
    old_by_id = unique([(e['id'], e) for e in base['entries']]); check(len(old_by_id) == 201 and IDS <= old_by_id.keys(), 'bad baseline')
    # Check all 603 existing images against the manifest that actually selects them.
    cur_by_id = unique([(e['id'], e) for e in current['entries']]); check(cur_by_id.keys() == old_by_id.keys(), 'gallery roster drift')
    disk = {}
    for s, old in old_by_id.items():
        for key in KEYS:
            meta = cur_by_id[s][key]; src = old[key]['src']; check(meta['src'] == src and src not in disk, f'{s}: changed/aliased path')
            data = (ROOT / 'docs' / src).read_bytes(); disk[src] = sha(data)
            check(disk[src] == meta['sha256'] and len(data) == meta['bytes'], f'{s}: {key} differs from manifest')
        if s not in IDS:
            check(cur_by_id[s] == old, f'{s}: non-target metadata drift')
    print('Verified 11 provider calls ($0.220 original + $0.022 correction) and all 603 current marketing files.', flush=True)
    approval_error = None
    try:
        notes = acceptance(rows)
    except (OSError, ValueError, TypeError) as exc:
        if mode != 'dry-run': raise
        approval_error = exc
        notes = dict.fromkeys(IDS, 'Pending review (dry-run only)')
    receipt = load(RECEIPT.read_bytes()) if RECEIPT.exists() else None
    if receipt is not None:
        check(set(receipt) == IDS, 'wrong receipt roster')
    applied = current != base
    if applied or mode == 'verify':
        check(receipt is not None and applied, 'not an applied release with a receipt')
    upscale = encoder(model) if mode == 'apply' and not applied or model else None
    files, records = {}, {}
    for e in site['entries']:
        s = e['id']
        if s not in IDS: continue
        im, r = images[s], rows[s]; records[s] = {}
        e['imageType'] = 'Promotional art'
        e['provenance'] = dict(kind='AI-generated promotional illustration; not an actual-model screenshot', provider='xai', model=r['model'], source=models[s]['poster']['path'], sourceSha256=r['poster_sha256'], sha256=r['native_sha256'], nativeDimensions=r['dimensions'], reviewStatus='accepted', reviewNotes=notes[s], exactModelEquivalenceClaimed=False, transform='Proportional WebP from provider native; no cropping or padding')
        for key in KEYS:
            src = e[key]['src']
            if key == 'image4k':
                if upscale:
                    scaled = upscale(im); data = webp(scaled, 85, 4)
                elif applied:
                    scaled = None; data = (ROOT / 'docs' / src).read_bytes()
                else: continue  # Pre-approval/pre-apply dry-run does not perform inference.
                size = (im.width*4, im.height*4)
            else:
                scaled = im.copy(); bound, quality = (600, 80) if key == 'thumbnail' else (1400, 85)
                scaled.thumbnail((bound, bound), Image.Resampling.LANCZOS); size = scaled.size
                data = webp(scaled, quality, 6)
            with Image.open(io.BytesIO(data)) as decoded:
                check(decoded.format == 'WEBP' and decoded.size == size, f'{s}: {key} decoded size/format'); decoded.load()
            meta = dict(src=src, width=size[0], height=size[1], bytes=len(data), sha256=sha(data))
            check(meta['sha256'] != old_by_id[s][key]['sha256'], f'{s}: stale {key}')
            if key == 'image4k':
                meta['upscale'] = dict(tool='Real-ESRGAN', model='realesrgan-x4plus', modelSha256Prefix=ONNX[:8], kind='AI super-resolution of the pinned original; same artwork, 4x pixels', sourceKind='provider-native-png', sourceSha256=r['png_sha256'], sourceWidth=im.width, sourceHeight=im.height)
            e[key] = meta; files[src] = data; records[s][key] = meta
    if approval_error is not None:
        raise ValueError(f'{len(files)} derivatives checked in memory; visual approval required: {approval_error}')
    if applied:
        check(current == site and receipt == records, 'release manifest/receipt differs from reconstructed overlay')
        check(all(disk[src] == sha(data) for src, data in files.items()), 'published derivatives differ')
    if mode == 'apply' and not applied:
        check(len(files) == 30 and (receipt is None or receipt == records), 'incomplete release or conflicting receipt')
        check(acceptance(rows) == notes and manifest_path.read_bytes() == current_raw, 'approval or manifest changed during encoding')
        previous = {}
        for src, expected in disk.items():
            path = ROOT / 'docs' / src; data = path.read_bytes()
            check(sha(data) == expected, f'concurrent change: {src}')
            if src in files: previous[path] = data
        text = json.dumps(site, indent=2, ensure_ascii=False)+'\n'
        pending = {ROOT/'docs'/src: data for src, data in files.items()}
        previous[RECEIPT] = RECEIPT.read_bytes() if RECEIPT.exists() else None
        previous[manifest_path] = current_raw
        pending[RECEIPT] = (json.dumps(records, indent=2)+'\n').encode()
        pending[manifest_path] = (text.replace('\n','\r\n') if b'\r\n' in current_raw else text).encode()
        written = []
        try:
            for path, data in pending.items():
                replace(path, data); written.append(path)
            for path, data in pending.items(): check(path.read_bytes() == data, f'readback failed: {path}')
        except BaseException:
            for path in reversed(written):
                if previous[path] is None: path.unlink(missing_ok=True)
                else: replace(path, previous[path])
            raise
    print(f'PASS {mode}: {len(files)} derivatives checked; other 191 entries and 573 WebPs pinned to {BASE[:7]}.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__); g = p.add_mutually_exclusive_group(required=True)
    for flag in ('dry-run','apply','verify'): g.add_argument('--'+flag, action='store_const', dest='mode', const=flag)
    p.add_argument('--onnx', help='local Wave 4 x4plus model; with --verify independently regenerates 4Ks')
    a = p.parse_args()
    try: gate(a.mode, a.onnx)
    except (ValueError, OSError, KeyError, TypeError, InvalidOperation) as exc: p.exit(1, f'HOLD: {exc}\n')
