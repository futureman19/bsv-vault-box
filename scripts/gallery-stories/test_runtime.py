"""Integrated browser acceptance. Omit --url for self-hosted docs + local fixtures.
With --url, only normal gallery interactions and observations run (no mocks).
Requires Python Playwright, Pillow, and installed Google Chrome or Playwright Chromium.
"""
import argparse
import io
import json
import re
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
from PIL import Image, ImageChops, ImageStat
from playwright.sync_api import sync_playwright, expect, Error

DOCS = Path(__file__).resolve().parents[2] / 'docs'


class Handler(SimpleHTTPRequestHandler):
    request_queue_size = 64

    def log_message(self, *_): pass

    def copyfile(self, src, dst):
        try: super().copyfile(src, dst)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError): pass


@contextmanager
def gallery(url):
    if url:
        if urlsplit(url).scheme not in ('https', 'http') or '#' in url or '?' in url:
            raise ValueError('--url expects the HTTP(S) gallery page without query or fragment')
        yield url
    else:
        with ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=DOCS)) as server:
            thread = Thread(target=server.serve_forever, daemon=True); thread.start()
            try: yield f'http://127.0.0.1:{server.server_port}/gallery.html'
            finally: server.shutdown(); thread.join()


def check(ok, message):
    if not ok: raise AssertionError(message)


def frame(canvas):
    return Image.open(io.BytesIO(canvas.screenshot())).convert('RGB').resize((120, 80))


def diff(a, b): return max(ImageStat.Stat(ImageChops.difference(a, b)).mean)


def layout(page):
    for selector in ('html', 'dialog[open]'):
        for el in page.locator(selector).all():
            widths = el.evaluate('e=>[e.scrollWidth,e.clientWidth]'); check(widths[0] <= widths[1]+1, f'{selector} overflow: {widths}')


def normal(page, url, mobile, out, result):
    tag = 'touch390' if mobile else 'desktop'
    shot = lambda name: page.screenshot(path=out / f'{tag}-{name}.jpg', quality=83)
    act = lambda loc: loc.tap() if mobile else loc.click()
    button = lambda name: page.get_by_role('button', name=name, exact=True)
    glbs = []; page.on('request', lambda r: glbs.append(r.url) if r.url.endswith('.glb') else None)
    with page.expect_response(lambda r: r.url.endswith('/stories.json')) as catalog:
        page.goto(url, wait_until='domcontentloaded')
    stories = catalog.value.json()
    expect(page.locator('.design')).to_have_count(201); layout(page); check(not glbs, 'grid eagerly loaded GLBs')
    slug = 'iceland' if mobile else 'united-states'
    card = page.locator(f'.design[data-id="{slug}"]'); page.locator('#search').fill(slug.replace('-', ' ')); act(card)
    canvas = page.locator('#model-host canvas'); expect(canvas).to_be_visible(timeout=30000)
    expect(button('Play rotation' if mobile else 'Pause rotation')).to_be_visible(); layout(page)
    expect(page.locator('#story-copy')).to_have_text(stories[slug]['narrative'])
    expect(page.locator('#story-title')).to_have_text(stories[slug]['title'])
    if not mobile: expect(page.locator('#image-note')).to_contain_text('canyon-inspired model is unchanged')
    else: check(page.evaluate('innerWidth===390 && navigator.maxTouchPoints>0 && matchMedia("(prefers-reduced-motion: reduce)").matches'), 'touch/reduced emulation missing')
    if mobile:
        initial = frame(canvas); page.wait_for_timeout(350); check(diff(initial, frame(canvas)) < .15, 'reduced motion autoplay')
    act(button('Reset view')); closed = frame(canvas); page.wait_for_timeout(350)
    check(diff(closed, frame(canvas)) < .15, 'resting frame drift'); shot('closed')
    act(button('Play rotation')); page.wait_for_timeout(850); act(button('Pause rotation')); rotated = frame(canvas)
    check(diff(rotated, closed) > .3, 'rotation did not visibly advance'); page.wait_for_timeout(400)
    check(diff(rotated, frame(canvas)) < .15, 'paused rotation drift')
    act(button('Reset view'))
    if mobile:
        bounds = canvas.bounding_box(); x = bounds['x']+bounds['width']/2; y = bounds['y']+bounds['height']/2
        cdp = page.context.new_cdp_session(page)
        try:
            for typ, points in [('touchStart',[{'x':x,'y':y}]),('touchMove',[{'x':x+70,'y':y+10}]),('touchEnd',[])]:
                cdp.send('Input.dispatchTouchEvent', {'type':typ, 'touchPoints':points})
        finally: cdp.detach()
    else: canvas.press('ArrowRight')
    check(diff(closed, frame(canvas)) > .5, 'manual rotation did not change pixels'); act(button('Reset view'))
    act(button('Open lid')); expect(button('Close lid')).to_be_visible(); page.wait_for_timeout(100 if mobile else 3500)
    opened = frame(canvas); delta = diff(opened, closed); check(delta > 1, 'open pose indistinguishable'); shot('open')
    act(button('Reset view')); check(diff(closed, frame(canvas)) < .15, 'reset did not restore pixels')
    act(page.locator('#story-sources summary')); links = page.locator('#story-sources a')
    expected = stories[slug]['sources']; expect(links).to_have_count(len(expected))
    for link, source in zip(links.all(), expected):
        expect(link).to_have_text(source['label']); check(link.get_attribute('href') == source['url'], 'source URL mismatch')
    links.first.scroll_into_view_if_needed(); layout(page); shot('sources')
    act(page.locator('#close')); expect(canvas).to_have_count(0); expect(card).to_be_focused(); check('#' not in page.url, 'close retained hash')
    act(card); expect(canvas).to_be_visible(timeout=30000); check(not page.locator('#story-sources').evaluate('e=>e.open'), 'stale disclosure')
    for other in ('pacific-ocean','the-moon'):
        page.goto(page.url.split('#')[0]+'#'+other, wait_until='domcontentloaded'); expect(canvas).to_have_attribute('aria-label', re.compile('^'+('Pacific Ocean' if other=='pacific-ocean' else 'Moon')+' 3D view'), timeout=30000)
        expect(page.locator('#story-title')).to_have_text(stories[other]['title']); expect(canvas).to_have_count(1); layout(page)

    wave5 = 'croatia denmark equatorial-guinea eritrea estonia eswatini france guyana honduras hungary'.split()
    for other in wave5:
        with page.expect_response(lambda r: r.url.endswith('/' + other + '.glb')) as model:
            page.goto(url + '#' + other, wait_until='domcontentloaded')
        check(model.value.ok, 'model request failed: ' + other)
        expect(canvas).to_be_visible(timeout=30000)
        expect(page.locator('#story-title')).to_have_text(stories[other]['title'])
        expect(page.locator('#story-copy')).to_have_text(stories[other]['narrative'])
        check(stories[other]['design_version'] == other + '-v2', 'wrong Wave 5 version: ' + other)
        layout(page)
        if other == 'eswatini': shot('eswatini-v2')
    result['wave5_story_models'] = wave5
    page.keyboard.press('Escape'); expect(canvas).to_have_count(0)
    result.update(design=slug, sources=len(expected), open_pixel_delta=round(delta,3), model_requests=[x.rsplit('/',1)[1] for x in glbs])


def fixture(page, url, case, out):
    assert url.startswith('http://127.0.0.1:')
    slug = 'iceland'; sentinel = '<em>QA plain text</em>'; invalid = 'qa-invalid:inert'
    if case == 'bad-bytes':
        page.route('**/iceland.glb', lambda r:r.fulfill(content_type='application/octet-stream', body=b'not model bytes'))
    else:
        data = json.loads((DOCS/'assets/gallery/stories.json').read_bytes()); s = data[slug]
        if case == 'escaping': s.update(title=sentinel,narrative=sentinel,sources=[{'url':'https://example.org/','label':sentinel},{'url':invalid,'label':'omit me'}])
        elif case == 'version': s['design_version'] += '-different'
        elif case == 'hash': s['model_sha256'] = '0'*64
        page.route('**/stories.json', lambda r:r.fulfill(json=data))
    page.goto(url+'#'+slug, wait_until='domcontentloaded')
    if case == 'escaping':
        expect(page.locator('canvas')).to_be_visible(timeout=30000); page.locator('summary').click()
        for sel in ('#story-title','#story-copy','#story-sources a'): expect(page.locator(sel)).to_have_text(sentinel)
        expect(page.locator('.design-story em')).to_have_count(0); expect(page.locator('#story-sources a')).to_have_count(1)
    else:
        expect(page.locator('#model-host [role=status]')).to_have_text('3D unavailable — rendered model poster.', timeout=30000)
        expect(page.locator('canvas')).to_have_count(0); poster=page.locator('#model-host img'); expect(poster).to_be_visible(); poster.evaluate('e=>e.decode()'); expect(page.locator('#model-host button:visible')).to_have_count(0)
        if case != 'bad-bytes':
            expect(page.locator('#story-copy')).to_have_text('No story is available for this model version.'); expect(page.locator('#story-sources')).to_be_hidden()
        else: page.screenshot(path=out/'fallback.jpg',quality=80)


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--url'); p.add_argument('--output',type=Path,required=True); args=p.parse_args(); out=args.output; out.mkdir(exist_ok=True,parents=True)
    with gallery(args.url) as url, sync_playwright() as pw:
        try: browser=pw.chromium.launch(channel='chrome',args=['--enable-unsafe-swiftshader']); brand='Google Chrome'
        except Error as e:
            if 'not found' not in str(e).lower() and 'doesn\'t exist' not in str(e).lower(): raise
            browser=pw.chromium.launch(args=['--enable-unsafe-swiftshader']); brand='Playwright Chromium'
        report={'url':url,'browser':brand+' '+browser.version,'mode':'normal only' if args.url else 'owned local server + fixtures','cases':{}}
        cases=['desktop','touch390'] + ([] if args.url else ['escaping','version','hash','bad-bytes'])
        for case in cases:
            mobile=case=='touch390'; ctx=browser.new_context(viewport={'width':390 if mobile else 1366,'height':844 if mobile else 900},has_touch=mobile,is_mobile=mobile,reduced_motion='reduce' if mobile else 'no-preference'); page=ctx.new_page(); page.set_default_timeout(12000); errors=[]; result={'errors':errors}; report['cases'][case]=result
            page.on('pageerror',lambda e:errors.append(str(e))); page.on('console',lambda msg:errors.append(msg.text) if msg.type=='error' else None); page.on('response',lambda r:errors.append(f'{r.status} {r.url}') if r.status>=400 else None)
            try:
                if case in ('desktop','touch390'): normal(page,url,mobile,out,result)
                else: fixture(page,url,case,out)
                check(not errors,str(errors)); result['pass']=True
            except Exception as e: result.update({'pass':False,'failure':str(e)[:2500]})
            finally: ctx.close()
            print(case,result,flush=True)
        browser.close(); (out/'runtime.json').write_text(json.dumps(report,indent=2),encoding='utf8')
        return int(not all(x['pass'] for x in report['cases'].values()))

if __name__=='__main__': raise SystemExit(main())
