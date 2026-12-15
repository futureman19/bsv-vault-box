"""Pinned owner-feedback overlay. Run --apply then --verify (Pillow 12.3.0 / libwebp 1.6.0)."""
import argparse
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import struct
import subprocess
from urllib.parse import urlsplit

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = '1ab3a27d32e4c1370c059da843449a4e596b05cf'
EVIDENCE = 'evidence/owner-feedback-release-20261214/'
GALLERY = 'docs/assets/gallery/'
ROSTER = EVIDENCE + 'final-roster.json'
BRIEF_URL = f'https://github.com/futureman19/bsv-vault-box/blob/{BASE}/'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def original(path):
    return subprocess.check_output(['git', 'show', BASE + ':' + path], cwd=ROOT)


def digest(data):
    return sha256(data).hexdigest()


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + '\n').encode()


def validate_glb(data, row):
    slug = row['id']
    require(len(data) == row['glbBytes'] and digest(data) == row['glbSha256'], slug + ': GLB pin')
    require(struct.unpack_from('<4sII', data) == (b'glTF', 2, len(data)), slug + ': GLB header')
    size, kind = struct.unpack_from('<I4s', data, 12)
    end = 20 + size
    require(kind == b'JSON' and size % 4 == 0 and end + 8 <= len(data), slug + ': JSON chunk')
    model = json.loads(data[20:end])
    size, kind = struct.unpack_from('<I4s', data, end)
    require(kind == b'BIN\0' and size % 4 == 0 and end + 8 + size == len(data), slug + ': BIN chunk')
    names = Counter(n.get('name') for n in model['nodes'])
    for name in ('Lid_Hinge', 'Latch_Pivot'):
        require(names[name] == 1, slug + ': ' + name)
    buffers = model['buffers']
    require(len(buffers) == 1 and 'uri' not in buffers[0], slug + ': external buffer')
    length = buffers[0]['byteLength']
    require(0 < length <= size <= length + 3, slug + ': buffer size')
    views = model['bufferViews']
    for view in views:
        offset = view.get('byteOffset', 0)
        require(view['buffer'] == 0 and 0 <= offset < offset + view['byteLength'] <= length,
                slug + ': buffer view')
    for image in model.get('images', []):
        require('uri' not in image and 0 <= image.get('bufferView', -1) < len(views), slug + ': image')


# Only relevant references from each pinned brief, not superseded historical themes.
REFERENCES = {
    'antigua-and-barbuda': [0, 1], 'australia': [0, 3], 'azerbaijan': [0, 1],
    'belgium': [0, 1], 'bhutan': [1], 'burundi': [0], 'cambodia': [0],
    'central-african-republic': [0, 1], 'ecuador': [0], 'el-salvador': [0],
    'egypt': [0, 1], 'eswatini': [0], 'fiji': [0], 'greece': [0, 1],
    'guatemala': [0], 'iraq': [0], 'jamaica': [0], 'laos': [0],
    'pacific-ocean': [0, 1], 'qatar': [0, 1, 2, 3],
}
# These short briefs have no links. Keep applicable background from the old notes.
RETAIN = {'philippines': [1], 'portugal': [1, 2], 'russia': [1], 'venezuela': [1, 2, 3]}


def sources(slug, brief_path, brief, old):
    items = [{'label': 'Original design brief', 'url': BRIEF_URL + brief_path}]
    urls = re.findall(r'https://[^\s)]+', brief.decode())
    for i in REFERENCES.get(slug, []):
        url = urls[i].rstrip('.')
        items.append({'label': urlsplit(url).hostname.removeprefix('www.'), 'url': url})
    return items + [old[i] for i in RETAIN.get(slug, [])]


def cover(entry, row, png, outputs):
    with Image.open(BytesIO(png)) as poster:
        require(poster.format == 'PNG', row['id'] + ': PNG')
        image = poster.convert('RGBA' if 'A' in poster.getbands() else 'RGB')
    entry['imageType'] = 'Model preview'
    entry['provenance'] = {
        'kind': 'Still image rendered from the actual collection model',
        'source': row['sourcePath'] + '/poster.png', 'sourceSha256': digest(png),
        'nativeDimensions': list(image.size), 'reviewStatus': 'accepted',
        'exactModelEquivalenceClaimed': True,
        'transform': 'Proportional WebP from the rendered PNG; no cropping or added padding',
    }
    outputs['docs/' + entry.pop('image4k')['src']] = None
    for key, limit, quality in [('thumbnail', 600, 80), ('image', 1400, 85)]:
        scaled = image.copy()
        scaled.thumbnail((limit, limit), Image.Resampling.LANCZOS)
        buf = BytesIO()
        scaled.save(buf, 'WEBP', quality=quality, method=6)
        data = buf.getvalue()
        entry[key].update(width=scaled.width, height=scaled.height, bytes=len(data), sha256=digest(data))
        outputs['docs/' + entry[key]['src']] = data


def html(path, changes):
    text = original(path).decode()
    for old, new in changes.items():
        require(text.count(old) == 1, path + ': ' + old)
        text = text.replace(old, new)
    return text.encode()


def build():
    roster = original(ROSTER)
    require(roster == (ROOT / ROSTER).read_bytes(), 'roster changed')
    rows = json.loads(roster)['models']
    notes = json.loads((ROOT / EVIDENCE / 'design-notes.json').read_bytes())
    require(len(rows) == len(notes) == 29 and set(notes) == {r['id'] for r in rows}, 'roster mismatch')
    files = [GALLERY + name + '.json' for name in ('manifest', 'models/index', 'stories')]
    documents = []
    for path in files:
        raw = original(path)
        documents.append(json.loads(raw))
        require(encode(documents[-1]) == raw, path + ': baseline formatting')
    manifest, models, stories = documents
    entries = {e['id']: e for e in manifest['entries']}
    outputs = {}
    for row in rows:
        slug, folder = row['id'], row['sourcePath']
        glb_path = f'{folder}/{slug}.glb'
        brief_path = folder + '/design-brief.md'
        glb = (ROOT / glb_path).read_bytes()
        validate_glb(glb, row)
        png = (ROOT / folder / 'poster.png').read_bytes()
        jpg = (ROOT / folder / 'poster.jpg').read_bytes()
        brief = (ROOT / brief_path).read_bytes()
        for data, key in [(png, 'posterPngSha256'), (jpg, 'posterJpgSha256'), (brief, 'briefSha256')]:
            require(digest(data) == row[key], slug + ': ' + key)
        model = models[slug]
        model.update(sha256=digest(glb), bytes=len(glb), poster_sha256=digest(jpg),
                     design_version=row['version'], source_commit=BASE, source_path=glb_path,
                     poster_source_path=folder + '/poster.jpg')
        outputs['docs/' + model['src']] = glb
        outputs['docs/' + model['poster']] = jpg
        cover(entries[slug], row, png, outputs)
        stories[slug] = dict(design_version=row['version'], title=notes[slug]['title'],
                             narrative=notes[slug]['narrative'],
                             sources=sources(slug, brief_path, brief, stories[slug]['sources']),
                             model_sha256=digest(glb), coverage='design-brief',
                             provenance=dict(commit=BASE, model_path=glb_path, brief_path=brief_path,
                                             brief_sha256=digest(brief)))
    counts = Counter(e['imageType'] for e in entries.values())
    require(counts == {'Promotional art': 172, 'Model preview': 29}, 'image types')
    manifest['imageTypeCounts'] = counts
    outputs.update(zip(files, map(encode, documents)))
    outputs['docs/gallery.html'] = html('docs/gallery.html', {
        'Promotional illustrations for the pre-launch collection.':
            '172 promotional illustrations and 29 renders of actual 3D models.',
        'All 201 designs use <strong>promotional art</strong>, including AI-generated illustrations.':
            '<strong>29 model previews</strong> show renders of the actual 3D models. '
            'The other <strong>172 designs</strong> use promotional art, including AI-generated illustrations.',
    })
    thumb = entries['egypt']['thumbnail']
    outputs['docs/index.html'] = html('docs/index.html', {
        'Selected promotional art': 'Selected gallery images',
        'Featured promotional artwork': 'Featured Box designs',
        'Egypt Box, promotional illustration" width="600" height="600"':
            f'Egypt Box, rendered model preview" width="{thumb["width"]}" height="{thumb["height"]}"',
        'Promotional illustrations. The finished 3D models may differ in detail.':
            'Egypt is rendered from the actual 3D model. The other featured designs are promotional '
            'illustrations and may differ from their models.',
    })
    # Pin the complete output (including deletions), not just the input art.
    hashes = {path: digest(data) if data is not None else None for path, data in sorted(outputs.items())}
    require(digest(encode(hashes)) == 'd523c40214fffd51be215dfdf5700965e209cb6829477ea1062537fec022cbeb',
            'output drift: check design notes and Pillow/libwebp versions')
    return outputs


def release(apply):
    outputs = build()
    changes = []
    changed = subprocess.check_output(['git', 'diff', '--name-only', '--no-renames', BASE, '--', 'docs'], cwd=ROOT)
    extra = subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard', 'docs'], cwd=ROOT)
    require(not extra and set(changed.decode().splitlines()) <= outputs.keys(), 'unrelated docs changes')
    tree = subprocess.check_output(['git', 'ls-tree', '-r', BASE, '--', 'docs'], cwd=ROOT).decode()
    blobs = {line.split('\t')[1]: line.split()[2] for line in tree.splitlines()}
    for path, data in outputs.items():
        target = ROOT / path
        if (target.read_bytes() if target.exists() else None) != data:
            changes.append(path)
            if apply:
                require(target.is_file() and subprocess.check_output(
                    ['git', 'hash-object', '--no-filters', path], cwd=ROOT).decode().strip() == blobs[path],
                    'refusing to overwrite local change: ' + path)
    if not apply:
        require(not changes, 'release mismatch: ' + ', '.join(changes))
    for path in changes:
        if outputs[path] is None:
            (ROOT / path).unlink()
        else:
            (ROOT / path).write_bytes(outputs[path])
    for path, data in outputs.items():
        target = ROOT / path
        require((target.read_bytes() if target.exists() else None) == data, path)
    print(f'PASS 29 pinned releases; {len(outputs)} checked paths; {len(changes)} changes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--apply', action='store_true')
    mode.add_argument('--verify', action='store_true')
    release(parser.parse_args().apply)
