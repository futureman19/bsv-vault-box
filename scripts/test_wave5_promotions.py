"""Offline integration tests on a disposable, fictional gallery (never the worktree)."""
import copy
import json
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

from PIL import Image
import wave5_promotions as w


class RealInputs(unittest.TestCase):
    def test_rejects_mutated_call_history(self):
        ledger = w.load((w.E/'spend-ledger.json').read_bytes())
        for label, mutate, error in (
            ('missing', lambda c: c.pop(), 'eleven'),
            ('extra', lambda c: c.append(c[-1]), 'eleven'),
            ('wrong slug', lambda c: c[-1].update(slug='france'), 'unexpected correction'),
            ('wrong attempt', lambda c: c[-1].update(attempt=1), 'unexpected correction'),
            ('duplicate call', lambda c: c[-1].update(idempotency=c[0]['idempotency']), 'duplicate call'),
            ('old native', lambda c: c[-1].update(native_sha256=c[0]['native_sha256']), 'correction hashes'),
            ('old png', lambda c: c[-1].update(png_sha256=c[0]['png_sha256']), 'correction hashes'),
            ('original drift', lambda c: c[0].update(png_sha256=c[-1]['png_sha256']), 'ten recorded calls'),
            ('cost drift', lambda c: c[0].update(cost_usd='0.033'), 'cost mismatch'),
        ):
            altered = copy.deepcopy(ledger); mutate(altered['calls'])
            with self.subTest(label), tempfile.TemporaryDirectory() as temp:
                folder = Path(temp); (folder/'spend-ledger.json').write_text(json.dumps(altered))
                with patch.object(w, 'E', folder), self.assertRaisesRegex(ValueError, error): w.inputs()

    def test_eritrea_approval_binds_selected_png(self):
        _, rows, _ = w.inputs()
        verdicts = dict.fromkeys(rows, True)
        with tempfile.TemporaryDirectory() as temp, patch.object(w, 'E', Path(temp)):
            review = Path(temp)/'visual-acceptance.json'
            for value in (True, {'accepted':True, 'png_sha256':'stale'}):
                verdicts['eritrea'] = value; review.write_text(json.dumps(verdicts))
                with self.assertRaisesRegex(ValueError, 'eritrea:'): w.acceptance(rows)
            verdicts['eritrea'] = {'accepted':True, 'png_sha256':rows['eritrea']['png_sha256'], 'note':'reviewed correction'}
            review.write_text(json.dumps(verdicts))
            self.assertEqual(w.acceptance(rows)['eritrea'], 'reviewed correction')

    def test_selected_eritrea_is_corrected_native(self):
        _, rows, images = w.inputs()
        with Image.open(w.E/'native/eritrea-call11/promo.png') as selected:
            self.assertEqual(images['eritrea'].tobytes(), selected.convert('RGB').tobytes())
        self.assertEqual(rows['eritrea']['attempt'], 2)
        self.assertEqual(rows['eritrea']['native_sha256'], '6bf164ed31359de6edde7d584e0c1413f27f3e07bef951bec1011f952a93cb03')


class Gates(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack(); self.addCleanup(self.stack.close)
        root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.e = root/'evidence/remake-wave-5'; (self.e/'promotion').mkdir(parents=True)
        self.m = root/w.MANIFEST; self.m.parent.mkdir(parents=True)
        self.ids = [f'fiction-{i}' for i in range(201)]
        selected = self.ids[:10]; models = {}; rows = {}; images = {}; entries = []
        for i, s in enumerate(self.ids):
            entry = {'id': s, 'imageType': 'Promotional art'}
            for key in w.KEYS:
                data = f'old fixture {s}/{key}'.encode(); src = f'assets/gallery/{s}-{key}.webp'
                (root/'docs'/src).write_bytes(data)
                entry[key] = dict(src=src, bytes=len(data), sha256=w.sha(data))
            entries.append(entry)
            if s in selected:
                images[s] = Image.new('RGB', (4,3), (i*10,0,0)); models[s] = {'poster': {'path': f'fiction/{s}.png'}}
                rows[s] = {'model':'fixture', 'poster_sha256':'test', 'native_sha256':'test','png_sha256':'test', 'dimensions':[4,3]}
        base = json.dumps({'entries':entries}).encode(); self.m.write_bytes(base)
        self.verdicts = {s:{'accepted':True, 'notes':'fixture only'} for s in selected}
        self.review = self.e/'visual-acceptance.json'; self.review.write_text(json.dumps(self.verdicts))
        self.stack.enter_context(patch.multiple(w, ROOT=root, E=self.e, RECEIPT=self.e/'promotion/derivatives.json', IDS=set(selected)))
        self.stack.enter_context(patch.object(w, 'blob', return_value=base)); self.stack.enter_context(patch.object(w,'inputs',return_value=(models,rows,images)))
        self.stack.enter_context(patch.object(w, 'encoder', return_value=lambda im: im.resize((im.width*4, im.height*4))))

    def test_approval_holds_precede_writes(self):
        with patch.object(w,'replace', side_effect=AssertionError('unexpected write')):
            for value in (False, 1, 'true', {'accepted': True,'png_sha256':'stale'}):
                self.review.write_text(json.dumps({**self.verdicts, self.ids[0]:value}))
                with self.assertRaises(ValueError): w.gate('apply', 'fixture')
            del self.verdicts[self.ids[0]]; self.review.write_text(json.dumps(self.verdicts))
            with self.assertRaises(ValueError): w.gate('apply','fixture')
            self.review.unlink()
            with self.assertRaises(FileNotFoundError): w.gate('apply','fixture')
        with self.assertRaisesRegex(ValueError,'duplicate JSON key'): w.load('{"key":false,"key":true}')
        with self.assertRaisesRegex(ValueError,'wrong roster'): w.keyed([], 'id')

    def test_roundtrip_and_tamper(self):
        old = json.loads(self.m.read_bytes())
        with patch.object(w, 'replace', side_effect=AssertionError('dry-run wrote')): w.gate('dry-run', None)
        w.gate('apply', 'fixture'); new = json.loads(self.m.read_bytes())
        self.assertEqual(old['entries'][10:], new['entries'][10:])
        for i in range(10):
            for k in w.KEYS: self.assertNotEqual(old['entries'][i][k]['sha256'],new['entries'][i][k]['sha256'])
        with patch.object(w, 'replace', side_effect=AssertionError('replay wrote')):
            w.gate('apply', None); w.gate('verify', 'fixture')
        changed = copy.deepcopy(new); changed['entries'][-1]['name']='drift'; self.m.write_text(json.dumps(changed))
        with self.assertRaisesRegex(ValueError,'non-target'): w.gate('verify',None)
        self.m.write_text(json.dumps(new)); img = w.ROOT/'docs'/new['entries'][0]['image4k']['src']; img.write_bytes(b'bad')
        with self.assertRaisesRegex(ValueError,'differs from manifest'): w.gate('verify',None)

if __name__ == '__main__': unittest.main()
