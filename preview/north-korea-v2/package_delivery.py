import hashlib,json,zipfile
from pathlib import Path
r=Path(__file__).resolve().parent
files={p.relative_to(r).as_posix():p for p in r.rglob('*') if p.is_file() and not any(x in p.parts for x in ['__pycache__','node_modules']) and p.name not in ['inventory.json','delivery-check.json'] and p.suffix not in ['.zip','.blend1']}
required=set('north-korea.blend mechanism.blend north-korea.glb north-korea-v2.html author.py sculpt.py maps.py maps/lacquer.png maps/satin.png poster.png poster.jpg build.py browser-check.json theme-check.json parity-check.json source-check.json hinge-attachment-check.json snap-check.json extended-check.json desktop-open.png desktop-closed.png mobile-open.png mobile-closed.png mobile-nojs.png mobile-fallback.png motion-output.txt promo-status.json'.split());assert required<=files.keys(),required-files.keys();h=lambda b:hashlib.sha256(b).hexdigest();inv={k:{'sha256':h(v.read_bytes()),'bytes':v.stat().st_size} for k,v in sorted(files.items())};(r/'inventory.json').write_text(json.dumps(inv,indent=2));z=r/'north-korea-v2-source.zip'
with zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED) as out:
 for k,p in sorted(files.items()):out.write(p,k)
 out.write(r/'inventory.json','inventory.json')
with zipfile.ZipFile(z) as inp:
 assert len(inp.namelist())==len(files)+1 and set(inp.namelist())==set(files)|{'inventory.json'} and inp.testzip() is None
 for k,it in json.loads(inp.read('inventory.json')).items():assert len(inp.read(k))==it['bytes'] and h(inp.read(k))==it['sha256']
result={'zip':z.name,'bytes':z.stat().st_size,'sha256':h(z.read_bytes()),'verified_payloads':len(files),'viewer':inv['north-korea-v2.html'],'glb':inv['north-korea.glb'],'poster':inv['poster.png'],'promo':'blocked (provider zero rate allowance)'};(r/'delivery-check.json').write_text(json.dumps(result,indent=2));print(result)
