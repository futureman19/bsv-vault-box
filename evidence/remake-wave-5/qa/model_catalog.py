"""Loopback-only model/story gate. No promo checks or writes to docs."""
from datetime import datetime, timezone
import json
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
import verify as v


def main():
    out=v.QA/'runs/local'/(datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')+'-model-catalog');out.mkdir()
    print(out,flush=True)
    paths=['assets/gallery/models/index.json','assets/gallery/stories.json']; errors=[]
    with v.gallery(None) as url, v.sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',args=['--enable-unsafe-swiftshader']);ctx=browser.new_context(service_workers='block');page=ctx.new_page()
        def guard(route):
            u=urlsplit(route.request.url)
            if u.scheme in ('blob','data') or (u.scheme=='http' and u.netloc==urlsplit(url).netloc and route.request.method=='GET'):route.continue_()
            else:errors.append('blocked '+route.request.url);route.abort()
        ctx.route('**/*',guard);page.on('pageerror',lambda e:errors.append(str(e)));page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
        page.goto(url+'#eswatini');v.expect(page.locator('#model-host canvas')).to_be_visible(timeout=45000);page.locator('#close').click();v.expect(page.locator('#model-host canvas')).to_have_count(0);v.expect(page.locator('.design')).to_have_count(201)
        models,stories=[v.load(v.DOCS/p) for p in paths];prev=[json.loads(v.git('show',v.BASE+':docs/'+p)) for p in paths];ledger={r['id']:r for r in v.load(v.QA.parent/'model-ledger.json')}
        counts=Counter(); change=set(v.IDS); assert change==set(ledger); assert len(models)==201 and models.keys()==stories.keys()==prev[0].keys()==prev[1].keys()
        for old,now in zip(prev,(models,stories)):assert {s for s in now if now[s]!=old[s]}==change
        with (out/'bindings.jsonl').open('w',encoding='utf8') as f:
            for p in paths:
                b=(v.DOCS/p).read_bytes(); page.evaluate(v.ASSETS_JS,[['static',p,v.sha(b),len(b),None,None]])
            for s,m in sorted(models.items()):
                st=stories[s];assert (st['design_version'],st['model_sha256'],st['provenance']['commit'],st['provenance']['model_path'])==(m['design_version'],m['sha256'],m['source_commit'],m['source_path'])
                if s in change:assert (m['design_version'],m['sha256'])==(s+'-v2',ledger[s]['glb']['sha256'])
                poster=m['poster'];glb,im=page.evaluate(v.ASSETS_JS,[['glb',m['src'],m['sha256'],m['bytes'],None,None],['poster',poster,m['poster_sha256'],(v.DOCS/poster).stat().st_size,None,None]])
                f.write(json.dumps(dict(id=s,version=m['design_version'],story_sha256=st['model_sha256'],source_commit=m['source_commit'],glb=glb,poster=im))+'\n');counts['bound']+=1;counts['selected' if s in change else 'frozen']+=1
        assert counts=={'bound':201,'selected':10,'frozen':191} and not errors,(counts,errors)
        (out/'report.json').write_text(json.dumps(dict(counts=counts,base=v.BASE,browser=browser.version,errors=errors,scope='loopback only; no promo acceptance',passed=True),indent=2));print('PASS',counts);browser.close()

if __name__=='__main__':main()
