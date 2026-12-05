"""Exercise the classic viewer against real local assets without changing gallery UI."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import hashlib
import json
import os
from math import dist
from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parents[1] / 'docs'
MODELS = json.loads((DOCS / 'assets/gallery/models/index.json').read_bytes())


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_): pass

    def copyfile(self, src, dst):
        try:
            super().copyfile(src, dst)
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass  # Expected during the pending-request cleanup test.


if __name__ == '__main__':
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(DOCS)))
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel=os.environ.get('BROWSER_CHANNEL', 'msedge'), args=['--enable-unsafe-swiftshader'])
            page = browser.new_page(viewport={'width':420, 'height':760}, has_touch=True)
            errors = []; page.on('pageerror', lambda e: errors.append(str(e)))
            page.route('**/model-harness',lambda route:route.fulfill(content_type='text/html; charset=utf-8',body='<main style="width:390px"></main>'))
            page.goto(f'http://127.0.0.1:{server.server_port}/model-harness')
            page.add_script_tag(url='/gallery-model.js')
            def mount(slug, bad=False):
                asset = MODELS[slug]
                assert page.evaluate('''([slug,hash,version])=>{
                  window.clean?.(); window.clean=mountGalleryModel(document.querySelector('main'),{id:slug,name:slug},
                    {model_sha256:hash,design_version:version});return typeof clean;
                }''', [slug,'0'*64 if bad else asset['sha256'],asset['design_version']]) == 'function'
            button = lambda name: page.get_by_role('button', name=name, exact=True)
            canvas = page.locator('canvas')
            shot = lambda: hashlib.sha256(canvas.screenshot()).hexdigest()
            ready = lambda: page.wait_for_selector('button:not([disabled])', timeout=30000)
            mount('japan'); ready(); button('Pause rotation').click(); button('Reset view').click()
            closed = shot(); button('Open lid').click(); page.wait_for_timeout(2500); assert shot() != closed
            button('Reset view').click(); assert shot() == closed
            canvas.focus(); page.keyboard.press('ArrowRight'); assert shot()!=closed
            button('Reset view').click(); box=canvas.bounding_box(); x,y=box['x']+80,box['y']+70
            touch=page.context.new_cdp_session(page)
            for typ,pts in [('touchStart',[{'x':x,'y':y}]),('touchMove',[{'x':x+44,'y':y+10}]),('touchEnd',[])]:
                touch.send('Input.dispatchTouchEvent',{'type':typ,'touchPoints':pts})
            assert shot()!=closed
            page.emulate_media(reduced_motion='reduce'); mount('iceland'); ready()
            assert button('Play rotation').is_visible(); before=shot(); assert shot()==before
            button('Open lid').click(); assert shot()!=before; button('Play rotation').click(); assert button('Pause rotation').is_visible()
            canvas.evaluate("c=>c.getContext('webgl2').getExtension('WEBGL_lose_context').loseContext()")
            page.wait_for_timeout(500)
            assert not errors, errors
            assert page.get_by_role('status').inner_text()=='3D unavailable — rendered model poster.', page.get_by_role('status').inner_text()
            assert page.locator('img').is_visible() and page.locator('img').evaluate('i=>i.naturalWidth')>0
            mount('the-moon', bad=True); page.get_by_text('3D unavailable — rendered model poster.',exact=True).wait_for(); assert not canvas.count()
            page.route('**/the-moon.glb',lambda route:route.abort()); mount('the-moon'); page.get_by_text('3D unavailable — rendered model poster.',exact=True).wait_for()
            assert page.locator('img').is_visible() and page.locator('img').evaluate('i=>i.naturalWidth')>0
            mount('japan'); page.evaluate('clean()'); page.wait_for_timeout(500); assert not page.locator('main > *').count()
            # Observe the gallery's actual 36-degree camera (not the environment cube cameras).
            page.evaluate('''async () => {
              const {PerspectiveCamera}=await import('/vendor/three/three.module.min.js');
              const proto=PerspectiveCamera.prototype, update=proto.updateMatrixWorld;
              proto.updateMatrixWorld=function(...args){
                if(this.fov===36) window.cameraSample=[this.position.toArray(),this.aspect];
                return update.apply(this,args);
              };
            }''')
            for slug in 'italy latvia libya lithuania luxembourg mali mauritania mauritius nauru nicaragua'.split():
                mount(slug); ready()
                xyz = (-3.85,6.55,6.05) if slug=='nicaragua' else (-5,3.7,7)
                def check_camera(opened):
                    page.evaluate('() => new Promise(r => requestAnimationFrame(()=>requestAnimationFrame(r)))')
                    actual, aspect = page.evaluate('window.cameraSample')
                    gain = (.30 if slug=='nicaragua' else .15) if opened else 0
                    scale = (1+gain)/min(1,aspect/1.05)
                    expected = (xyz[0]*scale,(xyz[1]-.95)*scale+.95*(1+opened),xyz[2]*scale)
                    assert dist(actual,expected)<1e-6, (slug,opened,actual,expected)
                check_camera(False); button('Open lid').click(); check_camera(True)
                button('Reset view').click(); check_camera(False)
            assert not errors, errors
            browser.close(); print('PASS: real WebGL, pause/play, lid, reset, keyboard/touch orientation, reduced motion, context loss, missing GLB, wrong hash, cleanup, all ten Wave 6 closed/open/reset camera profiles')
    finally:
        server.shutdown(); server.server_close()
