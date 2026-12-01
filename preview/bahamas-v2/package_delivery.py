from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parent
required='bahamas.glb bahamas.blend bahamas-v2.html poster.png poster.jpg mechanism.blend author.py coast.py build.py template.html verify_theme.py verify_source.py verify_browser.py verify_extended.py verify_parity.py viewer.js viewer.bundle.js motion.mjs tests.mjs source-check.json browser-check.json extended-check.json parity-check.json theme-check.json design-brief.md promo-status.json'.split()
gethash=lambda data: hashlib.sha256(data).hexdigest()
files={p.relative_to(R).as_posix():p for p in R.rglob('*') if p.is_file() and p.name not in ['inventory.json','delivery-check.json'] and not p.suffix in ['.zip','.blend1','.pyc'] and not any(d in p.parts for d in ['__pycache__','node_modules'])}
assert set(required)<=files.keys(); assert files['bahamas-v2.html'].stat().st_size<5_000_000
inventory={k:dict(bytes=p.stat().st_size,sha256=gethash(p.read_bytes())) for k,p in sorted(files.items())};inv=R/'inventory.json';inv.write_text(json.dumps(inventory,indent=2));files[inv.name]=inv
z=R/'bahamas-v2-source.zip'
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as arc:
 for k,p in sorted(files.items()):arc.write(p,k)
with zipfile.ZipFile(z) as arc:
 assert len(arc.namelist())==len(files) and set(arc.namelist())==set(files) and not arc.testzip();assert json.loads(arc.read('inventory.json'))==inventory
 for k,p in files.items():assert arc.read(k)==p.read_bytes()
summary=dict(zip_entries=len(files),zip_bytes=z.stat().st_size,zip_sha256=gethash(z.read_bytes()),all_entries_read_back=True,glb_bytes=inventory['bahamas.glb']['bytes'],html_bytes=inventory['bahamas-v2.html']['bytes']);print(summary);(R/'delivery-check.json').write_text(json.dumps(summary,indent=2))
