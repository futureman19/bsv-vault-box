"""Run before and after --apply on the isolated release checkout."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import sys
import json
import subprocess
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

out = Path(__file__).resolve().parent / sys.argv[1]
assert sys.argv[1] in ('before', 'after')
out.mkdir(exist_ok=True)

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args): pass

server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory='docs'))
Thread(target=server.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='msedge', args=['--enable-unsafe-swiftshader'])
    sample = ['australia', 'pacific-ocean', 'qatar', 'egypt', 'laos', 'kenya', 'china']
    roster = json.loads((out.parent / 'final-roster.json').read_bytes())['models']
    notes = json.loads((out.parent / 'design-notes.json').read_bytes())
    base = '1ab3a27d32e4c1370c059da843449a4e596b05cf'
    def baseline(route):
        path = urlsplit(route.request.url).path
        if path.endswith(('.json', '.html')) or any('/'+s+'.' in path or '/'+s+'-' in path for s in sample):
            data = subprocess.check_output(['git', 'show', base+':docs'+path])
            route.fulfill(body=data, content_type=Handler.extensions_map.get(Path(path).suffix,
                          {'.html':'text/html; charset=utf-8','.webp':'image/webp','.jpg':'image/jpeg',
                           '.glb':'model/gltf-binary','.json':'application/json'}[Path(path).suffix]))
        else:
            route.continue_()
    errors = []
    for width in [1440, 390]:
        page = browser.new_page(viewport={'width': width, 'height': 900}, reduced_motion='reduce')
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('response', lambda r: errors.append(r.url) if r.status >= 400 else None)
        if sys.argv[1] == 'before':
            page.route('**/*', baseline)
        page.goto(f'http://127.0.0.1:{server.server_port}/gallery.html')
        slugs = sample.copy()
        if width == 1440 and sys.argv[1] == 'after':
            slugs.extend(r['id'] for r in roster if r['id'] not in sample)
        for slug in slugs:
            page.locator(f'[data-id="{slug}"]').click()
            page.wait_for_selector('#viewer[open]')
            src = page.locator('#full-image').evaluate('async el => {await el.decode(); return el.currentSrc}')
            preview = sys.argv[1] == 'after' and slug != 'china'
            assert ('Model preview' in page.inner_text('#image-note')) == preview
            assert page.is_visible('#full-4k') != preview
            if preview:
                assert src.endswith('/'+slug+'.webp')
                assert page.inner_text('#story-title') == notes[slug]['title']
            page.wait_for_selector('#model-host canvas', timeout=25000)
            assert page.is_enabled('#model-host button:first-of-type')
            if slug in sample:
                page.eval_on_selector('#viewer', 'd => d.scrollTop=0')
                page.screenshot(path=out / f'{slug}-{width}.png')
                page.locator('#full-image').screenshot(path=out / f'{slug}-cover-{width}.png')
            page.locator('#close').click()
        print(width, len(slugs), 'WebGL models loaded', flush=True)
        page.close()
    browser.close()
    assert not errors, errors
server.shutdown()
print('PASS', out.name, 'desktop + mobile, 7 designs')
