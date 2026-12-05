"""Run from root once the 20 local WebP derivatives are complete."""
import json,hashlib,subprocess
from pathlib import Path as P
from PIL import Image
from playwright.sync_api import sync_playwright
E=P(__file__).parent;D=E/'local-gallery';rows=json.loads((D/'derivatives.json').read_bytes());a=json.loads((E/'owner-promo-decisions.json').read_bytes())['approved'];models={r['id']:r for r in json.loads((E/'model-ledger.json').read_bytes())};sha=lambda p:hashlib.sha256(P(p).read_bytes()).hexdigest();base='42ee39658cc03815352ff45b4350c5852fc37854'
assert len(rows)==20 and {(r['id'],r['role']) for r in rows}=={(s,k) for s in a for k in ('promo','poster')};assert not subprocess.check_output(['git','status','--porcelain','--','docs']);subprocess.run(['git','diff','--exit-code',base,'--','docs','preview'],check=True);assert len({r['id'] for r in json.loads(P('docs/assets/gallery/manifest.json').read_bytes())['entries']})==201
for r in rows:
 s=r['id'];promo=r['role']=='promo';assert sha(r['source'])==r['source_sha256']==(a[s]['png_sha256'] if promo else models[s]['poster']['sha256']);assert sha(r['output'])==r['output_sha256'];assert Image.open(r['output']).size==((4224,3904) if promo else (3840,3520));assert P(r['output']).stat().st_size==r['output_bytes']
report=dict(public_designs_unchanged=201,verified_derivatives=20,physical_phone=False,safari=False,external_requests=[],errors=[],cases=[]);uri=(D/'index.html').resolve().as_uri()
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',args=['--use-angle=swiftshader','--enable-unsafe-swiftshader','--allow-file-access-from-files']);report['browser']=b.version
 for w,h in [(1280,850),(390,844)]:
  touch=w==390;c=b.new_context(viewport=dict(width=w,height=h),offline=True,is_mobile=touch,has_touch=touch,reduced_motion='reduce');p=c.new_page();p.on('pageerror',lambda e:report['errors'].append(str(e)));p.on('console',lambda m:report['errors'].append(m.text) if m.type=='error' else None);c.on('request',lambda req:report['external_requests'].append(req.url) if req.url.startswith(('https:','http:','ws:','wss:')) else None);p.goto(uri);assert p.locator('article').count()==10
  for s in sorted(a):
   card=p.locator('#'+s);img=card.locator('img');img.scroll_into_view_if_needed();img.evaluate('i=>i.decode()');assert img.evaluate('i=>i.naturalWidth')==4224;assert p.evaluate('document.documentElement.scrollWidth<=innerWidth');act=lambda el:el.tap() if touch else el.click();act(card.locator('.viewer'));p.wait_for_function('window.pilot?.ready');assert p.url==P(models[s]['html']['path']).resolve().as_uri();act(p.locator('#open'));p.wait_for_function('pilot.progress===1');act(p.locator('#reset'));p.wait_for_function('pilot.progress===0');assert not p.evaluate('pilot.errors');p.go_back();p.wait_for_selector('article');report['cases'].append([w,s,'open/reset/back'])
  p.evaluate('scrollTo(0,0)');p.screenshot(path=str(D/f'gallery-{w}.jpg'));c.close()
 b.close()
assert not report['external_requests'] and not report['errors'],report;(D/'qa.json').write_text(json.dumps(report,indent=2));print('PASS',len(report['cases']),'offline cases')
