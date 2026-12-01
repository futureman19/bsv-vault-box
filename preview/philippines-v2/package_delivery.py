from pathlib import Path
import hashlib,json,zipfile
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parent;Z=R/'philippines-v2-source.zip';ignore={'inventory.json','delivery-check.json',Z.name};H=lambda b:hashlib.sha256(b).hexdigest()
files={p.relative_to(R).as_posix():H(p.read_bytes()) for p in sorted(R.rglob('*')) if p.is_file() and not {'__pycache__','node_modules'}.intersection(p.parts) and p.name not in ignore};required={'philippines-v2.html','philippines.glb','philippines.blend','mechanism.blend','poster.png','poster.jpg','author.py','template.html','viewer.js','viewer.bundle.js','browser-check.json','source-check.json','parity-check.json','theme-check.json','extended-check.json','maps.py','maps/shell.png','maps/rough.png','maps/liner.png','promo-status.json','model-review.jpg'};assert required<=files.keys();(R/'inventory.json').write_text(json.dumps(files,indent=2))
with zipfile.ZipFile(Z,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for n in [*files,'inventory.json']:z.write(R/n,n)
with zipfile.ZipFile(Z) as z, TemporaryDirectory(dir=R) as td:
 assert set(z.namelist())==set(files)|{'inventory.json'} and len(z.namelist())==len(files)+1 and z.testzip() is None;assert json.loads(z.read('inventory.json'))==files;assert all(H(z.read(n))==v for n,v in files.items());z.extract('philippines-v2.html',td)
 with sync_playwright() as p:
  b=p.chromium.launch(channel='msedge');c=b.new_context(offline=True);pg=c.new_page();pg.goto((Path(td)/'philippines-v2.html').as_uri());pg.wait_for_function('pilot.ready');pg.locator('#open').click();pg.wait_for_function('pilot.progress===1');b.close()
record=dict(entries=len(files)+1,verified_all_entries=True,recovered_viewer_opened_offline=True,zip_bytes=Z.stat().st_size,sha256=H(Z.read_bytes()));(R/'delivery-check.json').write_text(json.dumps(record,indent=2));print(record)
