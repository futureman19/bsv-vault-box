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
                    self.assertEqual(r['design_version'], slug + '-v1')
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
        records = load(HELD / 'stories.json')
        public = load(GALLERY / 'stories.json')
        self.assertEqual(set(records), WAVE5)
        direction = (HELD / 'story-direction.md').read_bytes()
        self.assertEqual(digest(direction), '26406bc05c2ae5d3863cf31c3d1be663afd00a1def237074bc3c0260616d6628')
        stories = {name.lower().replace(' ', '-'): (title, narrative) for name, title, narrative in
                   re.findall(r'^### ([^\n]+?) — (.+)\n([^\n]+)', direction.decode().replace('\r\n', '\n'), re.M)}
        self.assertEqual(set(stories), WAVE5)
        for slug, r in records.items():
            self.assertEqual((r['title'], r['narrative']), stories[slug])
            with self.subTest(slug=slug):
                brief = (HELD / f'{slug}.md').read_bytes()
                self.assertEqual(digest(brief), r['provenance']['brief_sha256'])
                self.assertEqual(r['design_version'], slug + '-v2')
                self.assertNotEqual(public[slug]['model_sha256'], r['model_sha256'])
                self.assertNotIn(r['narrative'], (GALLERY / 'stories.json').read_text(encoding='utf-8'))
                self.assertEqual({s['url'] for s in r['sources']}, set(re.findall(r'https?://[^\s<>]+', brief.decode())))

    def test_source_bindings(self):
        # Requires the historical collection Git objects, but never uses the network.
        for file in [GALLERY / 'stories.json', HELD / 'stories.json']:
            self.assertTrue(file.is_file(), f'missing {file.name}')
            for slug, r in load(file).items():
                with self.subTest(slug=slug, release=file.parent.name):
                    p = r['provenance']
                    for key, expected in [('model_path', r['model_sha256']), ('brief_path', p['brief_sha256'])]:
                        blob = subprocess.check_output(['git', 'show', p['commit'] + ':' + p[key]], cwd=ROOT)
                        self.assertEqual(digest(blob), expected)
                        if key == 'model_path':
                            self.assertEqual(blob[:4], b'glTF')


if __name__ == '__main__':
    unittest.main()
