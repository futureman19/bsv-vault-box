"""Disable WebGL in Chrome itself. Exercise the real gallery fallback on both viewports."""
import sys,json
from datetime import datetime,timezone
from verify import gallery,sync_playwright,expect,QA
live='--live' in sys.argv
out=QA/'runs'/('live' if live else 'local')/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-no-webgl'); out.mkdir(parents=True)
with gallery('https://boxsv.com/gallery.html' if live else None) as url,sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',args=['--disable-webgl']); rows=[]
 for mobile in (False,True):
  ctx=b.new_context(is_mobile=mobile,has_touch=mobile,viewport={'width':390 if mobile else 1366,'height':844},reduced_motion='reduce');page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None);page.goto(url+'#eswatini');p=page.locator('#model-host img');expect(p).to_be_visible(timeout=30000);p.evaluate('e=>e.decode()');expect(page.locator('#model-host canvas')).to_have_count(0);expect(page.locator('#model-host [role=status]')).to_contain_text('rendered model poster');expect(page.locator('#story-title')).to_have_text('Highveld watercourse');assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'); page.screenshot(path=out/('touch.jpg' if mobile else 'desktop.jpg'));rows.append(dict(mobile=mobile,errors=errors,poster=p.get_attribute('src')));ctx.close()
 (out/'result.json').write_text(json.dumps(rows,indent=2));print(rows); assert not any(r['errors'] for r in rows); b.close()
