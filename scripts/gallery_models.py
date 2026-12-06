"""Build (--write) or verify the public gallery's exact model + rendered poster pairs.
Uses local Git objects only; newer unpublished remake branches are not release inputs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
OUT = DOCS / 'assets/gallery/models'
PUBLIC_REF = '14855c69baad4e1de24a5023a8f7539597afab28'


WAVE5_REF = '2faf1ec376c51b7def25656d7f9c6c7a9dd1800c'
WAVE5 = frozenset('croatia denmark equatorial-guinea eritrea estonia eswatini france guyana honduras hungary'.split())
WAVE6_REF = '42ee39658cc03815352ff45b4350c5852fc37854'
WAVE6 = frozenset('italy latvia libya lithuania luxembourg mali mauritania mauritius nauru nicaragua'.split())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def run(write=False):
    public = load(DOCS / 'assets/gallery/manifest.json')['entries']
    frozen = load(ROOT / 'launch/assets/candidate-manifest.json')['items']
    roster = {item['slug']: item for item in frozen}
    require(len(public) == len(roster) == 201 and {x['id'] for x in public} == set(roster), 'Roster mismatch')
    if write:
        OUT.mkdir(parents=True, exist_ok=True)
    index = {}
    expected = {'index.json'}
    def emit(name, data):
        path = OUT / name
        expected.add(name)
        if write:
            if not path.exists() or path.read_bytes() != data:
                path.write_bytes(data)
        else:
            require(path.read_bytes() == data, f'Gallery file changed: {name}')
    with subprocess.Popen(['git', 'cat-file', '--batch'], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        def blob(commit, path):
            proc.stdin.write(f'{commit}:{path}\n'.encode()); proc.stdin.flush()
            header = proc.stdout.readline().split()
            require(len(header) == 3 and header[1] == b'blob', f'Missing blob: {path}')
            data = proc.stdout.read(int(header[2])); proc.stdout.read(1)
            return data
        try:
            audited = {}
            for wave, ref, slugs in [(5, WAVE5_REF, WAVE5), (6, WAVE6_REF, WAVE6)]:
                ledger = json.loads(blob(ref, f'evidence/remake-wave-{wave}/model-ledger.json'))
                require(len(ledger) == len(slugs) and {r['id'] for r in ledger} == slugs, f'Wave {wave} audit roster mismatch')
                audited.update({r['id']: (ref, r) for r in ledger})
            wave7 = load(ROOT / 'evidence/remake-wave-7/accepted.json')
            require(len(wave7) == 9 and {r['id'] for r in wave7} == set('atlantic-ocean niger oman senegal southern-ocean suriname tunisia tuvalu uganda'.split()), 'Wave 7 roster')
            for r in wave7:
                slug = r['id']; v = slug + ('-v3' if slug == 'uganda' else '-v2')
                require(r['version'] == v, 'Wrong approved version')
                prefix = 'preview/' + v + '/'; path = prefix + slug + '.glb'
                audited[slug] = (r['commit'], dict(glb=dict(path=path, sha256=r['embedded_glb_sha256'], bytes=len(blob(r['commit'], path))), poster=dict(path=prefix+'poster.png', sha256=r['source_poster_sha256'])))
            for item in public:
                slug = item['id']
                require(re.fullmatch(r'[a-z0-9-]+', slug), slug)
                model, = [f for f in roster[slug]['files'] if f['role'] == 'model']
                commit, path = (model['source'][k] for k in ('commit', 'path'))
                source = item['provenance']['source']
                remake = source.startswith('preview/')
                if slug in audited:
                    commit, record = audited[slug]
                    version = slug + ('-v3' if slug == 'uganda' else '-v2')
                    path = f'preview/{version}/{slug}.glb'
                    png = f'preview/{version}/poster.png'
                    require(record['glb']['path'] == path and record['poster']['path'] == png, 'Audit source mismatch: ' + slug)
                    png_hash = sha(blob(commit, png))
                    require(png_hash == record['poster']['sha256'], 'Audit poster mismatch: ' + slug)
                    if remake:
                        require(source == png and item['provenance']['sourceSha256'] == png_hash, 'Promo source mismatch: ' + slug)
                elif remake:
                    require(source == f'preview/{slug}-v2/poster.png', f'Unexpected public source: {source}')
                    commit = PUBLIC_REF
                    path = source.rsplit('/', 1)[0] + '/' + slug + '.glb'
                    require(sha(blob(commit, source)) == item['provenance']['sourceSha256'], 'Public remake poster mismatch: ' + slug)
                # The historical public gallery review manifest (SHA-256 054cff08e43c3abc42444006ea0b187b9e9d7e9eef7fa65dbbb93f283269e950)
                # selects Canyon & Copper. The launch packaging candidate selected flag-v9 instead.
                if slug == 'united-states':
                    require(item['provenance'].get('intentionalRedesign') is True, 'Re-check US public model selection')
                    commit, path = '57e798512285b259de513ad10e95a247cc1634df', 'preview/united-states-v1/united-states.glb'
                data = blob(commit, path)
                digest = sha(data)
                if slug == 'united-states':
                    require(digest == '030a5893401d8ba8871269880a5946e8b5cf9e10178d6cface5701259928a132', 'US gallery model mismatch')
                elif slug in audited:
                    require((len(data), digest) == (record['glb']['bytes'], record['glb']['sha256']), 'Audited model mismatch: ' + slug)
                elif not remake:
                    require((len(data), digest) == (model['bytes'], model['sha256']), f'Candidate mismatch: {slug}')
                magic, version, length, json_length, chunk = struct.unpack_from('<4sIII4s', data)
                require((magic, version, length, chunk) == (b'glTF', 2, len(data), b'JSON'), 'Invalid GLB: ' + slug)
                gltf = json.loads(data[20:20 + json_length]); names = [n.get('name') for n in gltf['nodes']]
                require(all(names.count(n) == 1 for n in ('Lid_Hinge', 'Latch_Pivot')) and gltf['meshes'], 'Missing rig: ' + slug)
                require(not any('uri' in d for d in gltf.get('buffers', []) + gltf.get('images', [])), 'External GLB dependency: ' + slug)
                folder = path.rsplit('/', 1)[0]
                poster_path = folder + '/poster.jpg'
                poster = blob(commit, poster_path)
                require(poster.startswith(b'\xff\xd8\xff'), 'Invalid model poster: ' + slug)
                emit(slug + '.glb', data); emit(slug + '.jpg', poster)
                prefix = 'assets/gallery/models/' + slug
                index[slug] = dict(sha256=digest, src=prefix+'.glb', design_version=folder.split('/')[-1], bytes=len(data),
                                   poster=prefix+'.jpg', poster_sha256=sha(poster), source_commit=commit, source_path=path,
                                   poster_source_path=poster_path)
                if slug in WAVE6 or any(r['id'] == slug for r in wave7):
                    # Closed camera and open-distance increase from the pinned preview/viewer.js.
                    position = [-3.85, 6.55, 6.05] if slug == 'nicaragua' else [-5, 3.7, 7]
                    index[slug]['camera'] = dict(position=position, open_distance_gain=.30 if slug == 'nicaragua' else .15)
        finally:
            proc.stdin.close()
    emit('index.json', (json.dumps(index, indent=2) + '\n').encode())
    require(expected == {f.name for f in OUT.iterdir() if not f.name.startswith('.')}, 'Unexpected published assets')
    print(f'{len(index)} model/poster pairs; {sum(v["bytes"] for v in index.values())} GLB bytes; exact Git sources and rig gate PASS')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--stories', action='store_true', help='also require public story/model version and digest parity')
    args = parser.parse_args()
    run(args.write)
    if args.stories:
        index, records = load(OUT / 'index.json'), load(OUT.parent / 'stories.json')
        require(index.keys() == records.keys(), 'Story/model roster mismatch')
        for slug, item in index.items():
            story = records[slug]
            require((item['sha256'], item['design_version']) == (story['model_sha256'], story['design_version']), 'Story/model mismatch: ' + slug)
        print(f'{len(index)} story/model bindings PASS')
