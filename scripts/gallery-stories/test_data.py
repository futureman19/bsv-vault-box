"""Offline editorial release gates. Run: python scripts/gallery-stories/test_data.py"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
GALLERY = ROOT / 'docs/assets/gallery'
HELD = Path(__file__).resolve().parent / 'held'
WAVE5 = set('croatia denmark equatorial-guinea eritrea estonia eswatini france guyana honduras hungary'.split())
WAVE6 = set('italy latvia libya lithuania luxembourg mali mauritania mauritius nauru nicaragua'.split())
WAVE6_BASE = '9aa2b9a80e752d1d2bbdadb0a848b06e5dd29806'  # Wave 5 on master
WAVE6_MODELS = '42ee39658cc03815352ff45b4350c5852fc37854'


BASE = '475433996a7aa89b5c73f1275b43c731824494a1'
APPROVED = '2faf1ec376c51b7def25656d7f9c6c7a9dd1800c'


def git_bytes(ref, path):
    return subprocess.check_output(['git', 'show', ref + ':' + path.relative_to(ROOT).as_posix()], cwd=ROOT)


def baseline(path):
    return json.loads(git_bytes(BASE, path), object_pairs_hook=unique)


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'duplicate key: {key}')
        result[key] = value
    return result


def load(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Stories(unittest.TestCase):
    def test_public(self):
        self.assertTrue((GALLERY / 'stories.json').is_file(), 'missing public stories')
        stories = load(GALLERY / 'stories.json')
        entries = load(GALLERY / 'manifest.json')['entries']
        self.assertCountEqual(stories.keys(), [e['id'] for e in entries])
        self.assertEqual(len(stories), 201)
        self.assertEqual(len({r['narrative'] for r in stories.values()}), len(stories))
        for slug, r in stories.items():
            with self.subTest(slug=slug):
                for k in ('title', 'narrative', 'design_version'):
                    self.assertIsInstance(r[k], str)
                    self.assertTrue(r[k].strip())
                    self.assertNotRegex(r[k], r'<[^>]*>|https?://')
                self.assertTrue(r['sources'])
                for source in r['sources']:
                    link = urlsplit(source['url'])
                    self.assertIn(link.scheme, ('https', 'http'))
                    self.assertTrue(link.hostname and source['label'].strip())
                self.assertRegex(r['model_sha256'], r'^[a-f0-9]{64}$')
                self.assertEqual(Path(r['provenance']['model_path']).parent.name, r['design_version'])
                if slug in WAVE5:
                    self.assertEqual(r['design_version'], slug + '-v2')
                    self.assertEqual(r['provenance']['commit'], APPROVED)
        self.assertIn('canyon', stories['united-states']['narrative'].lower())

    def test_shipped_model_bytes_and_index(self):
        models = load(GALLERY / 'models/index.json')
        stories = load(GALLERY / 'stories.json')
        self.assertEqual(models.keys(), stories.keys())
        for slug, r in stories.items():
            with self.subTest(slug=slug):
                asset = models[slug]
                self.assertEqual(asset['src'], f'assets/gallery/models/{slug}.glb')
                self.assertEqual(asset['design_version'], r['design_version'])
                self.assertEqual(asset['source_path'], r['provenance']['model_path'])
                self.assertEqual(asset['source_commit'], r['provenance']['commit'])
                self.assertEqual(asset['sha256'], r['model_sha256'])
                self.assertEqual(digest((ROOT / 'docs' / asset['src']).read_bytes()), r['model_sha256'])

    def test_preserved_handoff(self):
        self.assertTrue((HELD / 'stories.json').is_file(), 'missing held stories')
        self.check_handoff(True)
        self.check_handoff(False)

    def check_handoff(self, historical):
        read = (lambda path: git_bytes(BASE, path)) if historical else Path.read_bytes
        catalog = baseline if historical else load
        records = catalog(HELD / 'stories.json')
        public = catalog(GALLERY / 'stories.json')
        self.assertEqual(set(records), WAVE5)
        direction = read(HELD / 'story-direction.md')
        self.assertEqual(digest(direction), '26406bc05c2ae5d3863cf31c3d1be663afd00a1def237074bc3c0260616d6628' if historical else
                         '1f83b9bb84821902b9a5485531a7cc9200c1dd3e50130e34d549c716be974622')
        stories = {name.lower().replace(' ', '-'): (title, narrative) for name, title, narrative in
                   re.findall(r'^### ([^\n]+?) — (.+)\n([^\n]+)', direction.decode().replace('\r\n', '\n'), re.M)}
        self.assertEqual(set(stories), WAVE5)
        for slug, r in records.items():
            self.assertEqual((r['title'], r['narrative']), stories[slug])
            with self.subTest(slug=slug):
                brief = read(HELD / f'{slug}.md')
                self.assertEqual(digest(brief), r['provenance'].get('editorial_brief_sha256', r['provenance']['brief_sha256']))
                self.assertEqual(r['design_version'], slug + '-v2')
                if historical:
                    self.assertEqual(public[slug]['design_version'], slug + '-v1')
                    self.assertNotEqual(public[slug]['model_sha256'], r['model_sha256'])
                    self.assertNotIn(r['narrative'], read(GALLERY / 'stories.json').decode())
                else:
                    self.assertEqual(public[slug], r)
                self.assertEqual({s['url'] for s in r['sources']}, set(re.findall(r'https?://[^\s<>]+', brief.decode())))

    def test_wave6_stories(self):
        path = GALLERY / 'stories.json'
        before = json.loads(git_bytes(WAVE6_BASE, path), object_pairs_hook=unique)
        after = json.loads(git_bytes('bf34baaf93321caf1877257d9870f6a2bd35fcc1', path), object_pairs_hook=unique)
        self.assertEqual(before.keys(), after.keys())
        self.assertEqual({s for s in before if before[s] != after[s]}, WAVE6)
        for slug in WAVE6:
            with self.subTest(slug=slug):
                row = after[slug]
                p = row['provenance']
                self.assertEqual(row['design_version'], slug + '-v2')
                self.assertNotEqual(row['narrative'], before[slug]['narrative'])
                self.assertEqual(p['commit'], WAVE6_MODELS)
                self.assertEqual(p['model_path'], f'preview/{slug}-v2/{slug}.glb')
                self.assertEqual(p['brief_path'], f'preview/{slug}-v2/design-brief.md')
                brief = git_bytes(WAVE6_MODELS, ROOT / p['brief_path'])
                self.assertEqual({s['url'] for s in row['sources']}, set(re.findall(r'https?://[^\s<>]+', brief.decode())))

    def test_wave5_only_ten_replaced(self):
        for path in [GALLERY / 'models/index.json', GALLERY / 'stories.json']:
            before = baseline(path)
            after = json.loads(git_bytes(WAVE6_BASE, path), object_pairs_hook=unique)
            self.assertEqual(before.keys(), after.keys())
            self.assertEqual({s for s in before if before[s] != after[s]}, WAVE5)
        for slug in WAVE5:
            model = load(GALLERY / 'models/index.json')[slug]
            for ext, name in [('glb', slug + '.glb'), ('jpg', 'poster.jpg')]:
                actual = (GALLERY / 'models' / (slug + '.' + ext)).read_bytes()
                expected = git_bytes(APPROVED, ROOT / 'preview' / (slug + '-v2') / name)
                self.assertEqual(digest(actual), digest(expected))
                self.assertEqual(digest(actual), model['sha256' if ext == 'glb' else 'poster_sha256'])

    def test_source_bindings(self):
        # Requires the historical collection Git objects, but never uses the network.
        for catalog in (baseline, load):
            self.check_source_bindings(catalog)

    def check_source_bindings(self, catalog):
        for file in [GALLERY / 'stories.json', HELD / 'stories.json']:
            self.assertTrue(file.is_file(), f'missing {file.name}')
            for slug, r in catalog(file).items():
                with self.subTest(slug=slug, release=file.parent.name):
                    p = r['provenance']
                    for key, expected in [('model_path', r['model_sha256']), ('brief_path', p['brief_sha256'])]:
                        blob = subprocess.check_output(['git', 'show', p['commit'] + ':' + p[key]], cwd=ROOT)
                        self.assertEqual(digest(blob), expected)
                        if key == 'model_path':
                            self.assertEqual(blob[:4], b'glTF')


if __name__ == '__main__':
    unittest.main()
