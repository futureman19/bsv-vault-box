"""Capture healthy public baseline or local missing-story-catalog evidence."""
import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('phase', choices=['public', 'before', 'after'])
phase = parser.parse_args().phase
out = here / phase
out.mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_): pass
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(here.parents[1] / 'docs')))
Thread(target=server.serve_forever, daemon=True).start()
url = ('https://boxsv.com' if phase == 'public' else f'http://127.0.0.1:{server.server_port}') + '/gallery.html'
rows = []
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='msedge')
        for width in (1280, 390, 320):
            ctx = browser.new_context(viewport={'width': width, 'height': 844}, has_touch=width<400, is_mobile=width<400, reduced_motion='reduce', service_workers='block')
            p = ctx.new_page(); errors=[]
            p.on('response', lambda r: errors.append([r.status,r.url]) if r.status >= 400 else None)
            if phase != 'public': p.route('**/stories.json', lambda r: r.fulfill(status=503,body='Unavailable'))
            response = p.goto(url); assert response.status == 200
            status = p.locator('#status')
            expect(status).not_to_have_text('Loading the collection…')
            count = p.locator('.design').count()
            assert count == (0 if phase == 'before' else 201)
            assert p.evaluate('document.documentElement.scrollWidth <= innerWidth')
            p.screenshot(path=str(out / f'gallery-{width}.jpg'))
            row=dict(width=width,status=status.inner_text(),cards=count,errors=errors)
            if phase=='after':
                p.locator('#search').fill('italy'); p.locator('[data-id="italy"]').click()
                expect(p.locator('#story-title')).to_have_text('Design notes unavailable')
                p.locator('#full-image').evaluate('i=>i.decode()'); row['artWidth']=p.locator('#full-image').evaluate('i=>i.naturalWidth')
                expect(p.locator('#model-host [role=status]')).to_have_text('3D unavailable — rendered model poster.')
                p.locator('#model-host img').evaluate('i=>i.decode()'); p.screenshot(path=str(out/f'fallback-{width}.jpg'))
            rows.append(row); ctx.close()
        browser.close()
finally:
    server.shutdown(); server.server_close()
    (out/'probe.json').write_text(json.dumps(dict(url=url,phase=phase,rows=rows),indent=2)+'\n')
print(rows)
