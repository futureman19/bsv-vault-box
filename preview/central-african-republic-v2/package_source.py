from pathlib import Path
import hashlib,json,zipfile,tempfile
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parent; target=R/'central-african-republic-v2-source.zip';excluded={target.name,'delivery-check.json','inventory.json'}
paths={p.relative_to(R).as_posix():p for p in R.rglob('*') if p.is_file() and p.name not in excluded and not any(x in ('node_modules','__pycache__') for x in p.parts) and not p.name.endswith('.blend1')}
assert set('central-african-republic-v2.html central-african-republic.glb central-african-republic.blend mechanism.blend poster.png diorama.py author.py maps.py verify_theme.py verify_source.py verify_browser.py parity-check.json browser-check.json theme-check.json source-check.json extended-check.json comparison.jpg feature-closeup.png desktop-closed.png desktop-open.png mobile-closed.png mobile-open.png mobile-fallback.png mobile-nojs.png motion-output.txt hinge-attachment-check.json'.split())<=paths.keys()
sha=lambda data:hashlib.sha256(data).hexdigest();inv={n:sha(p.read_bytes()) for n,p in sorted(paths.items())};(R/'inventory.json').write_text(json.dumps(inv,indent=2));paths['inventory.json']=R/'inventory.json'
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
 for n,p in sorted(paths.items()):z.write(p,n)
with zipfile.ZipFile(target) as z:
 assert sorted(z.namelist())==sorted(paths) and not z.testzip();assert all(z.read(n)==p.read_bytes() for n,p in paths.items())
 with tempfile.TemporaryDirectory(dir=R) as tmp,sync_playwright() as pw:
  html=Path(z.extract('central-african-republic-v2.html',tmp));b=pw.chromium.launch(channel='msedge',headless=True);c=b.new_context(offline=True);p=c.new_page();p.goto(html.as_uri());p.wait_for_function('pilot.ready');p.locator('#open').click();p.wait_for_function('pilot.progress===1');p.locator('#reset').click();p.wait_for_function('pilot.progress===0');b.close()
report=dict(archive_bytes=target.stat().st_size,archive_sha256=sha(target.read_bytes()),archive_members=len(paths),all_members_byte_equal=True,recovered_html_offline_open_reset=True,html_bytes=(R/'central-african-republic-v2.html').stat().st_size,glb_bytes=(R/'central-african-republic.glb').stat().st_size);(R/'delivery-check.json').write_text(json.dumps(report,indent=2));print(report)
