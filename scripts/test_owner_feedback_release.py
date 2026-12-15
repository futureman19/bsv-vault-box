"""Independent overlay boundary, provenance and corrupt-GLB tests."""
import json
import struct
import subprocess
import unittest
from PIL import Image
from owner_feedback_release import BASE, ROOT, GALLERY, ROSTER, digest, original, validate_glb, encode

ROWS = json.loads(original(ROSTER))['models']
IDS = {r['id'] for r in ROWS}


def docs_paths():
    paths = {'docs/index.html', 'docs/gallery.html'}
    paths.update(GALLERY + p for p in ('models/index.json', 'manifest.json', 'stories.json'))
    for slug in IDS:
        paths.update(GALLERY + slug + suffix for suffix in ('.webp', '-thumb.webp', '-4k.webp'))
        paths.update(GALLERY + 'models/' + slug + ext for ext in ('.glb', '.jpg'))
    return paths


class Release(unittest.TestCase):
    def test_scope(self):
        changed = subprocess.check_output(['git', 'diff', '--name-only', BASE, '--', 'docs'], cwd=ROOT)
        extra = subprocess.check_output(['git', 'ls-files', '--others', '--exclude-standard', 'docs'], cwd=ROOT)
        self.assertFalse(extra)
        self.assertEqual(set(changed.decode().splitlines()), docs_paths())
        for file in ('models/index.json', 'manifest.json', 'stories.json'):
            path = GALLERY + file
            before, after = original(path), (ROOT / path).read_bytes()
            def records(data):
                obj = json.loads(data)
                self.assertEqual(encode(obj), data)
                return {x['id']: x for x in obj['entries']} if file == 'manifest.json' else obj
            old, new = records(before), records(after)
            self.assertEqual(list(old), list(new))
            self.assertEqual(len(old), 201)
            self.assertEqual({k for k in old if encode(old[k]) != encode(new[k])}, IDS)

    def test_all_pins(self):
        folder = ROOT / GALLERY
        manifest = json.loads((folder / 'manifest.json').read_bytes())
        stories = json.loads((folder / 'stories.json').read_bytes())
        models = json.loads((folder / 'models/index.json').read_bytes())
        previews = {e['id']: e for e in manifest['entries'] if e['imageType'] == 'Model preview'}
        self.assertEqual(set(previews), IDS)
        for r in ROWS:
            k = r['id']
            with self.subTest(slug=k):
                e, m, story = previews[k], models[k], stories[k]
                p = e['provenance']
                self.assertNotIn('image4k', e)
                self.assertFalse((folder / (k+'-4k.webp')).exists())
                self.assertFalse({'model', 'provider', 'ai'} & p.keys())
                self.assertIs(p['exactModelEquivalenceClaimed'], True)
                self.assertEqual(p['reviewStatus'], 'accepted')
                self.assertEqual(p['sourceSha256'], r['posterPngSha256'])
                self.assertEqual(p['source'], r['sourcePath']+'/poster.png')
                with Image.open(ROOT / p['source']) as src:
                    for key, bound in [('thumbnail', 600), ('image', 1400)]:
                        meta = e[key]
                        path = ROOT / 'docs' / meta['src']
                        self.assertEqual(digest(path.read_bytes()), meta['sha256'])
                        with Image.open(path) as im:
                            im.load()
                            self.assertEqual(im.format, 'WEBP')
                            self.assertEqual(max(im.size), min(bound, max(src.size)))
                            self.assertLessEqual(abs(im.width*src.height-im.height*src.width), max(src.size)/2)
                self.assertEqual(m['source_commit'], BASE)
                self.assertEqual(story['provenance']['commit'], BASE)
                self.assertEqual(story['provenance']['brief_sha256'], r['briefSha256'])
                self.assertTrue(story['sources'][0]['url'].endswith('/'+BASE+'/'+r['sourcePath']+'/design-brief.md'))
                self.assertEqual(story['model_sha256'], r['glbSha256'])
                self.assertEqual(story['design_version'], r['version'])
                self.assertEqual(m['design_version'], r['version'])
                self.assertEqual(m['bytes'], r['glbBytes'])
                for field, pin, dest in [('sha256', 'glbSha256', 'src'), ('poster_sha256', 'posterJpgSha256', 'poster')]:
                    self.assertEqual(m[field], r[pin])
                    self.assertEqual(digest((ROOT / 'docs' / m[dest]).read_bytes()), r[pin])

    def test_invalid_glbs(self):
        row = ROWS[0]
        good = (ROOT / row['sourcePath'] / (row['id']+'.glb')).read_bytes()
        validate_glb(good, row)
        with self.assertRaisesRegex(ValueError, 'pin'):
            validate_glb(good[:-1], row)
        def rejects(data, reason):
            with self.assertRaisesRegex(ValueError, reason):
                validate_glb(data, dict(row, glbSha256=digest(data), glbBytes=len(data)))
        for offset in (0, 4, 8):
            rejects(good[:offset] + bytes(4) + good[offset+4:], 'header')
        end = 20 + struct.unpack_from('<I', good, 12)[0]
        for reason, mutate in [
            ('Lid_Hinge', lambda d: d['nodes'].append({'name': 'Lid_Hinge'})),
            ('Latch_Pivot', lambda d: d['nodes'].append({'name': 'Latch_Pivot'})),
            ('external buffer', lambda d: d['buffers'][0].update(uri='remote.bin')),
            ('image', lambda d: d.update(images=[{'uri': 'remote.png'}])),
        ]:
            model = json.loads(good[20:end])
            mutate(model)
            body = json.dumps(model).encode()
            body += b' ' * (-len(body) % 4)
            size = 20 + len(body) + len(good) - end
            rejects(good[:8] + struct.pack('<II', size, len(body)) + b'JSON' + body + good[end:], reason)


if __name__ == '__main__':
    unittest.main(verbosity=2)
