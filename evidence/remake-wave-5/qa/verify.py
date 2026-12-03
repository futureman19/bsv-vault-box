"""Read-only wave 5 acceptance. Run with Python -B; see README.md."""
import argparse, hashlib, json, os, shutil, subprocess, sys, traceback
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from playwright.sync_api import sync_playwright, expect

QA = Path(__file__).resolve().parent
ROOT = QA.parents[2]
DOCS = ROOT/'docs'
BASE = '475433996a7aa89b5c73f1275b43c731824494a1'
IDS = 'croatia denmark eritrea estonia eswatini france equatorial-guinea guyana honduras hungary'.split()
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT/'scripts/gallery-stories'))
from test_runtime import Handler, layout, frame, diff
from contextlib import contextmanager
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread

@contextmanager
def gallery(remote):
    if remote:
        yield remote
        return
    class Server(ThreadingHTTPServer):
        request_queue_size = 128
    with Server(('127.0.0.1',0),partial(Handler,directory=str(DOCS))) as server:
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        try: yield f'http://127.0.0.1:{server.server_port}/gallery.html'
        finally: server.shutdown();t.join()

def sha(b): return hashlib.sha256(b).hexdigest()
def load(p): return json.loads(p.read_bytes())
def git(*args): return subprocess.check_output(['git',*args],cwd=ROOT)
def must(ok,msg):
    if not ok: raise ValueError(msg)

def child(path,*args):
    with (out/(Path(path).stem+'.log')).open('ab') as log:
        subprocess.run([sys.executable,'-B',str(path),*map(str,args)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True,env={**os.environ,'PYTHONIOENCODING':'utf-8','PYTHONDONTWRITEBYTECODE':'1','BROWSER_CHANNEL':'chrome'})

def offline():
    for slug in (['eswatini'] if args.stage=='offline-smoke' else IDS):
        source=ROOT/'preview'/f'{slug}-v2'; dest=out/slug; dest.mkdir()
        name=slug+'-v2.html'; payload=(source/name).read_bytes(); ref=ledger[slug]['html']; must(sha(payload)==ref['sha256'] and len(payload)==ref['bytes']<5000000,slug+' offline HTML')
        (dest/name).write_bytes(payload); shutil.copyfile(source/'verify_browser.py',dest/'verify_browser.py')
        try: child(dest/'verify_browser.py')
        finally: (dest/name).unlink()
        must({r['case'] for r in load(dest/'browser-check.json')} >= {'desktop','mobile'},slug+' offline cases')
        print('offline',slug,flush=True)

ASSETS_JS = '''async items=>{
  const result=[]; const {GLTFLoader}=await import(new URL('vendor/three/loaders/GLTFLoader.js',location.href));
  for(const [kind,src,hash,n,w,h] of items){
    const r=await fetch(src,{cache:'no-store',redirect:'error',signal:AbortSignal.timeout(60000)}); if(r.status!==200)throw Error(`${src}: ${r.status}`);
    const b=await r.arrayBuffer(), actual=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),v=>v.toString(16).padStart(2,'0')).join('');
    if(actual!==hash || b.byteLength!==n)throw Error(`${src}: hash/length mismatch ${actual} ${b.byteLength}`);
    let size;
    if(kind==='glb'){const g=await new GLTFLoader().parseAsync(b,''); const resources=new Set();let meshes=0;g.scene.traverse(o=>{if(o.isMesh){meshes++;resources.add(o.geometry);for(const m of [].concat(o.material)){resources.add(m);Object.values(m).forEach(t=>{if(t?.isTexture)resources.add(t)})}}}); if(!meshes||!g.scene.getObjectByName('Lid_Hinge')||!g.scene.getObjectByName('Latch_Pivot'))throw Error(src+' rig'); size={meshes}; for(const t of resources){t.source?.data?.close?.();t.dispose()}}
    else if(kind!=='static'){const im=await createImageBitmap(new Blob([b]));size=[im.width,im.height];im.close();if(!size[0]||!size[1]||w && (w!==size[0]||h!==size[1]))throw Error(src+' dimensions '+size)}
    result.push({kind,src,sha256:actual,bytes:n,decoded:size});
  } return result;
}'''

def catalog(page,url):
    mpath='assets/gallery/manifest.json'; ipath='assets/gallery/models/index.json'; spath='assets/gallery/stories.json'
    entries=load(DOCS/mpath)['entries']; models=load(DOCS/ipath); stories=load(DOCS/spath)
    ref=lambda path:json.loads(git('show',BASE+':docs/'+path))
    prior={e['id']:e for e in ref(mpath)['entries']}; oldmodels=ref(ipath); oldstories=ref(spath)
    must(len(entries)==len(prior)==201 and set(prior)==set(e['id'] for e in entries)==set(models)==set(stories),'catalog roster')
    must(Counter(e['category'] for e in entries)=={'Country':195,'Ocean':5,'Moon':1},'category roster')
    for e in entries:
        s=e['id']; m=models[s]; st=stories[s]; must((st['design_version'],st['model_sha256'])==(m['design_version'],m['sha256']),s+' binding')
        must((e['name'],e['category'])==(prior[s]['name'],prior[s]['category']) and e['imageType']=='Promotional art',s+' roster')
        v=e['image4k']; up=v['upscale'];must((v['width'],v['height'])==(4*up['sourceWidth'],4*up['sourceHeight']),s+' 4x dimensions')
        must(up['sourceKind'] in ('shipped-webp','provider-native-png'),s+' 4K source kind')
        if up['sourceKind']=='shipped-webp': must(up['sourceSha256']==e['image']['sha256'],s+' 4K source digest')
        if s not in IDS: must((e,m,st)==(prior[s],oldmodels[s],oldstories[s]),s+' frozen row')
        elif not args.baseline:
            must(m['design_version']==s+'-v2' and m['sha256']==ledger[s]['glb']['sha256'] and e['provenance']['sourceSha256']==ledger[s]['poster']['sha256'],s+' selected candidate mismatch')
            for kind in ['thumbnail','image','image4k']: must(e[kind]['sha256']!=prior[s][kind]['sha256'],s+' unchanged '+kind)
    # Bootstrap the site's own import map and renderer with one real model.
    page.goto(url+'#eswatini'); expect(page.locator('#model-host canvas')).to_be_visible(timeout=45000)
    page.locator('#close').click(); expect(page.locator('#model-host canvas')).to_have_count(0)
    seen=set()
    def item(kind,path,digest=None,n=None,w=None,h=None):
        must(path not in seen and (DOCS/path).resolve().is_relative_to(DOCS),path);seen.add(path)
        b=(DOCS/path).read_bytes()
        if kind=='static' and args.url and b'\r\n' in b and Path(path).suffix in {'.json','.html','.js','.css','.svg','.txt'}:
            # Production serves Git blobs, not checkout-converted CRLF.
            committed=git('show','HEAD:docs/'+path)
            if committed.replace(b'\r\n',b'\n')==b.replace(b'\r\n',b'\n'): b=committed
        actual=sha(b);must((digest is None or actual==digest) and (n is None or n==len(b)),path+' local bytes');return [kind,path,actual,len(b),w,h]
    statics=['index.html','gallery.html','gallery.css','gallery.js','gallery-model.js','assets/favicon.svg',mpath,ipath,spath]+[p.relative_to(DOCS).as_posix() for p in sorted((DOCS/'vendor/three').rglob('*.js'))]
    with (out/'served.jsonl').open('w',encoding='utf8') as f:
        def batch(items):
            for row in page.evaluate(ASSETS_JS,items): f.write(json.dumps(row)+'\n')
            f.flush()
        batch([item('static',p) for p in statics]); counts=Counter()
        for e in entries:
            s=e['id'];m=models[s];items=[]
            for k in ('thumbnail','image','image4k'):
                v=e[k];items.append(item(k,v['src'],v['sha256'],v['bytes'],v['width'],v['height']))
            items+=[item('poster',m['poster'],m['poster_sha256']),item('glb',m['src'],m['sha256'],m['bytes'])];batch(items);counts.update(x[0] for x in items)
    must(set(counts.values())=={201} and len(counts)==5,'asset totals');return dict(counts,static=len(statics))

def journey(page,url,touch):
    page.goto(url); cards=page.locator('.design:visible');expect(cards).to_have_count(201);act=lambda loc:loc.tap() if touch else loc.click();btn=lambda s:page.get_by_role('button',name=s,exact=True)
    must(page.evaluate('innerWidth')==(390 if touch else 1440) and bool(page.evaluate('navigator.maxTouchPoints'))==touch,'input profile')
    for category,count in [('Country',195),('Ocean',5),('Moon',1),('All',201)]:
        act(page.locator(f'[data-category="{category}"]'));expect(cards).to_have_count(count)
    search=page.locator('#search');search.fill('the moon');expect(cards).to_have_count(1);expect(cards).to_have_attribute('data-id','the-moon');act(page.locator('[data-category="Country"]'));expect(cards).to_have_count(0);act(page.locator('#reset'));expect(cards).to_have_count(201)
    stories=load(DOCS/'assets/gallery/stories.json'); entries={e['id']:e for e in load(DOCS/'assets/gallery/manifest.json')['entries']}
    for s in IDS:
        search.fill(s.replace('-',' '));expect(cards).to_have_count(1);act(cards);e=entries[s];st=stories[s];canvas=page.locator('#model-host canvas');expect(canvas).to_be_visible(timeout=45000);layout(page)
        expect(page.locator('#story-title')).to_have_text(st['title']);expect(page.locator('#story-copy')).to_have_text(st['narrative']);act(page.locator('#story-sources summary')); links=page.locator('#story-sources a');must(links.evaluate_all('(xs)=>xs.map(x=>[x.textContent,x.getAttribute("href")])')==[[x['label'],x['url']] for x in st['sources']],s+' sources')
        im=page.locator('#full-image');im.evaluate('i=>i.decode()');expect(im).to_have_attribute('src',e['image']['src']);expect(page.locator('#full-4k')).to_have_attribute('href',e['image4k']['src'])
        act(btn('Reset view'));closed=frame(canvas);act(btn('Open lid')); expect(btn('Close lid')).to_be_enabled();page.wait_for_timeout(150 if touch else 2300);must(diff(closed,frame(canvas))>0.5,s+' open pixels');act(btn('Close lid'))
        import time
        deadline=time.monotonic()+12
        while diff(closed,frame(canvas))>=.15:
            must(time.monotonic()<deadline,s+' close pixels');page.wait_for_timeout(150)
        if s=='eswatini':
            box=canvas.bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
            if touch:
                cd=page.context.new_cdp_session(page)
                for typ,pts in [('touchStart',[{'x':x,'y':y}]),('touchMove',[{'x':x+55,'y':y+12}]),('touchEnd',[])]: cd.send('Input.dispatchTouchEvent',{'type':typ,'touchPoints':pts})
                cd.detach()
            else: page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+55,y+12,steps=5);page.mouse.up()
            must(diff(closed,frame(canvas))>.5,'drag pixels');act(btn('Reset view'));page.screenshot(path=out/('eswatini-touch390.jpg' if touch else 'eswatini-desktop.jpg'))
            with page.expect_popup() as popup: act(page.locator('#full-4k'))
            childpage=popup.value;childpage.wait_for_load_state();must(childpage.url==urljoin(url,e['image4k']['src']),'4K popup target');childpage.locator('img').evaluate('e=>e.decode()');childpage.close()
        act(page.locator('#close'));expect(canvas).to_have_count(0);expect(cards).to_be_focused();layout(page)
    page.goto(url+'#not-a-design');expect(cards).to_have_count(201);expect(page.locator('#viewer')).to_be_hidden()
    home=urljoin(url,'index.html');page.goto(home);show=page.locator('.showcase a');featured=['china','canada','united-states','egypt','the-moon','iceland'];must(show.evaluate_all('xs=>xs.map(a=>a.getAttribute("href"))')==['gallery.html#'+s for s in featured],'home links')
    for s in featured:
        link=page.locator(f'.showcase a[href="gallery.html#{s}"]');act(link);expect(page.locator('#image-title')).to_have_text(entries[s]['name']);expect(page.locator('#close')).to_be_focused();expect(page.locator('#full-image')).to_have_attribute('src',entries[s]['image']['src']);page.locator('#full-image').evaluate('e=>e.decode()');layout(page);page.keyboard.press('Escape');expect(page.locator(f'[data-id="{s}"]')).to_be_focused();page.go_back();expect(show).to_have_count(6)
    act(page.locator('nav a[href="gallery.html"]'));expect(cards).to_have_count(201);card=cards.first
    if touch: act(card)
    else: card.focus();page.keyboard.press('Enter')
    expect(page.locator('#close')).to_be_focused()
    for key in ('Tab','Shift+Tab'):
        page.keyboard.press(key);must(page.evaluate('document.activeElement===document.body || document.querySelector("#viewer").contains(document.activeElement)'), 'inert grid focus')
    if touch: page.touchscreen.tap(1,1)
    else: page.mouse.click(1,1)
    expect(page.locator('#viewer')).to_be_hidden();expect(card).to_be_focused();return IDS

def browse():
    with gallery(args.url) as url,sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=not args.headed,args=['--enable-unsafe-swiftshader']);report['browser']=browser.version; report['url']=url
        for mode in (['catalog','desktop','touch390'] if args.stage=='browser' else [args.stage]):
            touch=mode=='touch390';ctx=browser.new_context(viewport={'width':390 if touch else 1440,'height':844 if touch else 960},has_touch=touch,is_mobile=touch,reduced_motion='reduce' if touch else 'no-preference',service_workers='block');errors=[]
            def guard(route):
                u=urlsplit(route.request.url)
                if u.scheme in ('blob','data') or (u.netloc==urlsplit(url).netloc and u.scheme==urlsplit(url).scheme and route.request.method=='GET'): route.continue_()
                else: errors.append('blocked '+route.request.url);route.abort()
            ctx.route('**/*',guard);page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('console',lambda m:errors.append(f'{m.text} {m.location}') if m.type=='error' else None);ctx.on('response',lambda r:errors.append(f'{r.status} {r.url}') if r.status>=400 else None);page.set_default_timeout(20000)
            try: report[mode]=catalog(page,url) if mode=='catalog' else journey(page,url,touch);must(not errors,str(errors));print(mode,'PASS',flush=True)
            finally: ctx.close()
        browser.close()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('stage',choices=['browser','catalog','desktop','touch390','existing','offline','offline-smoke']);p.add_argument('--url',choices=['https://boxsv.com/gallery.html']);p.add_argument('--baseline',action='store_true');p.add_argument('--headed',action='store_true');args=p.parse_args();must(__debug__,'no optimized Python');must(not(args.url and (args.baseline or args.stage=='offline')),'invalid live mode')
    out=QA/'runs'/('baseline' if args.baseline else 'live' if args.url else 'local')/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'-'+args.stage);out.mkdir(parents=True);print(out,flush=True)
    ledger={x['id']:x for x in load(QA.parent/'model-ledger.json')};must(set(IDS)==set(ledger) and ledger['eswatini']['glb']['sha256']=='e581bb08b18328162d116d6f4b04461fff9ec64f5cee60c91503937983926fb2','candidate ledger')
    report={'stage':args.stage,'baseline':args.baseline,'live':bool(args.url),'head':git('rev-parse','HEAD').decode().strip(),'pass':False}
    try:
        if args.stage.startswith('offline'):
            must(not args.url and (args.stage=='offline' or args.baseline),'offline-smoke is a local baseline only');offline()
        elif args.stage=='existing':
            jobs=[(ROOT/'scripts/gallery-stories/test_runtime.py','--output',out/'runtime',*(['--url',args.url] if args.url else []))]
            if not args.url: jobs += [(ROOT/'scripts/test-gallery-model-browser.py',),(QA/'legacy_gallery.py',out/'gallery'),(ROOT/'scripts/gallery_models.py','--stories'),(ROOT/'scripts/gallery-stories/test_data.py','-v')]
            report['suites']={}
            for script,*params in jobs:
                try: child(script,*params);result='PASS'
                except subprocess.CalledProcessError as exc: result=f'FAILED (exit {exc.returncode})'
                report['suites'][script.name]=result;print(script.name,result,flush=True)
            must(set(report['suites'].values())=={'PASS'},'One or more existing suites failed; see individual logs')
        else: browse()
        report['pass']=True
    except Exception: report['failure']=traceback.format_exc();raise
    finally: (out/'report.json').write_text(json.dumps(report,indent=2),encoding='utf8')
