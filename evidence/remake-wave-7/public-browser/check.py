"""Run locally on the public docs gallery; --baseline records pre-import rejection."""
import argparse
import hashlib
import json
import os
import subprocess
from io import BytesIO
from PIL import Image, ImageChops, ImageStat
from datetime import datetime, timezone
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

HERE = Path(__file__).resolve().parent
WAVE = HERE.parent
DOCS = WAVE.parents[1] / 'docs'
load = lambda p: json.loads(p.read_bytes())
MODELS = {r['id']: r['embedded_glb_sha256'] for r in load(WAVE/'accepted.json')}
PROMOS = {r['id']: r['output_sha256'] for r in load(WAVE/'local-gallery/derivatives.json') if r['role']=='promo'}
assert len(MODELS)==9 and MODELS.keys()==PROMOS.keys()

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
    def copyfile(self,src,dst):
        try: super().copyfile(src,dst)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError): pass

class Baseline(Quiet):
    ref='bf34baaf93321caf1877257d9870f6a2bd35fcc1'
    def send_head(self):
        file=Path(self.translate_path(self.path)).relative_to(DOCS).as_posix()
        blob=subprocess.run(['git','cat-file','blob',self.ref+':docs/'+file],cwd=DOCS,capture_output=True)
        if blob.returncode:
            self.send_error(404); return None
        self.send_response(200); self.send_header('Content-type',self.guess_type(file)); self.send_header('Content-Length',str(len(blob.stdout))); self.end_headers(); return BytesIO(blob.stdout)

def run():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',action='store_true')
    parser.add_argument('--live',action='store_true',help='read-only verification after exact-head Pages deployment')
    args=parser.parse_args()
    if args.live and args.baseline: parser.error('select only one source')
    mode='live' if args.live else ('baseline' if args.baseline else 'acceptance')
    out=HERE/'runs'/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'-'+mode)
    out.mkdir(parents=True)
    report=dict(mode=mode,scope='local public docs/gallery.html; Chromium; mobile is emulated',cases=[],errors=[])
    assert __debug__, 'run without python -O'
    report['served_from']=Baseline.ref+':docs' if args.baseline else 'worktree docs/'
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Baseline if args.baseline else Quiet,directory=str(DOCS)))
    Thread(target=server.serve_forever,daemon=True).start()
    base='https://boxsv.com/' if args.live else f'http://127.0.0.1:{server.server_port}/'
    if args.live: report['served_from']=base
    try:
        with sync_playwright() as pw:
            b=pw.chromium.launch(channel=os.environ.get('BROWSER_CHANNEL','chrome'),args=['--enable-unsafe-swiftshader','--use-angle=swiftshader'])
            report['browser']=b.version
            for width,height in [(1280,850),(390,844)]:
                touch=width==390
                ctx=b.new_context(viewport=dict(width=width,height=height),has_touch=touch,is_mobile=touch,reduced_motion='reduce',service_workers='block')
                def guard(route):
                    if route.request.url.startswith(base) and route.request.method=='GET': route.continue_()
                    else:
                        report['errors'].append('unexpected request '+route.request.url); route.abort()
                ctx.route('http**://**/*',guard)
                p=ctx.new_page(); p.set_default_timeout(10000)
                p.on('pageerror',lambda e:report['errors'].append(str(e)))
                p.on('console',lambda m:report['errors'].append(m.text) if m.type=='error' else None)
                p.on('response',lambda r:report['errors'].append(f'{r.status} {r.url}') if r.status>=400 else None)
                p.goto(base+'gallery.html'); expect(p.locator('.design')).to_have_count(201)
                assert p.evaluate('innerWidth')==width
                assert bool(p.evaluate('navigator.maxTouchPoints'))==touch
                cat=p.evaluate("async()=>Promise.all(['manifest.json','models/index.json','stories.json'].map(async s=>(await fetch('assets/gallery/'+s)).json()))")
                entries={r['id']:r for r in cat[0]['entries']}
                for slug in MODELS:
                    row={'id':slug,'width':width}; report['cases'].append(row)
                    try:
                        entry=entries[slug]; asset=cat[1][slug]; story=cat[2][slug]
                        p.locator('#search').fill(slug)
                        card=p.locator(f'.design[data-id="{slug}"]'); expect(card).to_be_visible()
                        row.update(model=asset['sha256'],promo4k=entry['image4k']['sha256'])
                        matches=[row['model']==MODELS[slug],row['promo4k']==PROMOS[slug]]
                        if args.baseline:
                            assert matches==[False,False], 'not a complete pre-import negative'
                        else:
                            assert all(matches), 'Wave 7 model or promotional art not imported'
                        if not args.baseline or slug=='uganda':
                            exercise(p,ctx,card,touch,entry,asset,story,row,out)
                        row['pass']=True
                    except Exception as e:
                        row['pass']=False; row['error']=repr(e)
                        if p.locator('#viewer[open]').count(): p.keyboard.press('Escape')
                ctx.close()
            b.close()
    except Exception as e: report['errors'].append(repr(e))
    finally:
        server.shutdown(); server.server_close()
        rows=report['cases']; report['pass']=len(rows)==18 and all(r.get('pass') for r in rows) and not report['errors']
        (out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
        print(mode, 'PASS' if report['pass'] else 'FAIL',sum(r.get('pass',False) for r in rows),'of 18;',out,flush=True)
        for r in rows:
            if 'error' in r: print(r['width'],r['id'],r['error'])
        print(report['errors'])
    return 0 if report['pass'] else 1

def exercise(p,ctx,card,touch,entry,asset,story,row,out):
    def act(loc):
        if touch:
            p.wait_for_timeout(400)  # Distinct taps, not a double-tap zoom gesture.
            loc.tap()
        else: loc.click()
    btn=lambda name:p.get_by_role('button',name=name,exact=True)
    thumb=card.locator('img'); thumb.evaluate('i=>i.decode()'); assert thumb.evaluate('i=>i.naturalWidth')==entry['thumbnail']['width']
    act(card); expect(p.locator('#viewer')).to_be_visible(); expect(p.locator('#image-title')).to_have_text(entry['name'])
    expect(p.locator('#story-copy')).to_have_text(story['narrative']); assert story['model_sha256']==asset['sha256']
    img=p.locator('#full-image'); img.evaluate('i=>i.decode()'); assert img.evaluate('i=>i.naturalWidth>0')
    href=p.locator('#full-4k').get_attribute('href'); assert href==entry['image4k']['src']
    digest=p.evaluate('''async u=>{const r=await fetch(u);if(!r.ok)throw Error(r.status);const b=await r.blob();const i=await createImageBitmap(b);const h=await crypto.subtle.digest('SHA-256',await b.arrayBuffer());return [Array.from(new Uint8Array(h),x=>x.toString(16).padStart(2,'0')).join(''),i.width,i.height]}''',href)
    assert digest==[entry['image4k'][k] for k in ('sha256','width','height')]
    canvas=p.locator('#model-host canvas'); expect(canvas).to_be_visible(timeout=30000)
    expect(btn('Open lid')).to_be_enabled(); assert p.evaluate('document.documentElement.scrollWidth<=innerWidth && viewer.scrollWidth<=viewer.clientWidth+1')
    if row['id']=='uganda':
        img.scroll_into_view_if_needed(); p.screenshot(path=str(out/f'art-{row["width"]}.jpg'))
    def frame():
        canvas.evaluate('el=>el.scrollIntoView({block:"center"})'); p.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))'); im=Image.open(BytesIO(canvas.screenshot())).convert('RGB'); w,h=im.size; return im.crop((w//5,h//5,4*w//5,4*h//5)).resize((160,160))
    def difference(a,b): return sum(ImageStat.Stat(ImageChops.difference(a,b)).mean)/3
    act(btn('Reset view')); closed=frame(); act(btn('Open lid')); expect(btn('Close lid')).to_be_visible(); opened=frame(); assert difference(closed,opened)>.5,'lid did not change canvas'
    if row['id']=='uganda': p.screenshot(path=str(out/f'model-{row["width"]}.jpg'))
    act(btn('Close lid')); assert difference(frame(),closed)<.25,'lid failed to close'
    if touch:
        p.evaluate('''()=>{window.tapLog?.abort();window.tapLog=new AbortController();window.tapTrace=[]; for(const n of ['pointerdown','pointerup','click'])document.addEventListener(n,e=>tapTrace.push([e.type,e.target.tagName,e.target.innerText?.slice(0,32)]),{capture:true,signal:tapLog.signal});}'''); box=canvas.bounding_box(); x=box['x']+box['width']/2; y=box['y']+box['height']/2; session=ctx.new_cdp_session(p)
        session.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
        for step in range(1,7):
            p.wait_for_timeout(45); session.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+7*step,'y':y+step}]})
        p.wait_for_timeout(200); session.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); session.detach()

    else: canvas.press('ArrowRight')
    rotated=frame(); assert difference(rotated,closed)>.5,'no orientation change'; act(btn('Reset view'))
    if touch: p.wait_for_timeout(800)
    delta=difference(frame(),closed)
    if delta>=.25:
        p.screenshot(path=str(out/f'reset-failure-{row["id"]}-{row["width"]}.jpg')); raise AssertionError(f'reset difference {delta}, viewport scale {p.evaluate("visualViewport.scale")}, events {p.evaluate("window.tapTrace")}')
    act(btn('Play rotation')); act(btn('Pause rotation'))
    if touch: act(p.locator('#close'))
    else: p.keyboard.press('Escape')
    expect(p.locator('#viewer')).not_to_be_visible(); expect(card).to_be_focused(); expect(canvas).to_have_count(0)
    row.update(open_pixel_difference=difference(closed,opened),rotated_pixel_difference=difference(closed,rotated),reset_pixel_difference=delta,art_decode=digest[1:])

if __name__=='__main__': raise SystemExit(run())