from pathlib import Path
import json, hashlib, zipfile
from PIL import Image, ImageDraw, ImageFont
root=Path(__file__).resolve().parents[2]; out=Path(__file__).parent
ids='croatia denmark eritrea estonia eswatini france equatorial-guinea guyana honduras hungary'.split(); rows=[]
sheet=Image.new('RGB',(1200,5*340),(22,24,30)); draw=ImageDraw.Draw(sheet)
for i,s in enumerate(ids):
 d=root/'preview'/(s+'-v2'); h=d/(s+'-v2.html'); g=d/(s+'.glb'); z=d/(s+'-v2-source.zip'); poster=d/'poster.png'; assert h.stat().st_size<5000000 and g.read_bytes()[:4]==b'glTF';
 with zipfile.ZipFile(z) as a:
  names=a.namelist(); assert len(set(names))==len(names) and {g.name,h.name,s+'.blend',poster.name}.issubset(names); assert all(a.read(n)==(d/n).read_bytes() for n in names if not n.endswith('/'))
 for n in ('browser-check','delivery-check','parity-check','source-check'): assert json.loads((d/(n+'.json')).read_bytes())
 im=Image.open(poster).convert('RGB'); im.thumbnail((592,308)); x=i%2*600;y=i//2*340;sheet.paste(im,(x+(600-im.width)//2,y));draw.text((x+(600-im.width)//2,y+310),s.replace('-', ' ').title(),fill='white',font=ImageFont.load_default(size=20))
 if s=='eswatini':
  # Keep the previous top gutter through the next JPEG block boundary;
  # otherwise chroma subsampling bleeds a few pixels into the row above.
  from io import BytesIO
  import subprocess
  previous=Image.open(BytesIO(subprocess.check_output(['git','show','aae32208299edec47a4439834985fcba312b3360:preview/eswatini-v2/poster.png'],cwd=root))).convert('RGB'); previous.thumbnail((592,308)); sheet.paste(previous.crop((0,0,previous.width,24)),(x+(600-previous.width)//2,y))
 def rec(p): return dict(path=p.relative_to(root).as_posix(),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
 rows.append(dict(id=s,preview=d.relative_to(root).as_posix(),html=rec(h),glb=rec(g),poster=rec(poster),source_zip=rec(z),promo=None,promo_comparison=None));print(s,g.stat().st_size,h.stat().st_size)
sheet.save(out/'model-posters.jpg',quality=91);(out/'model-ledger.json').write_text(json.dumps(rows,indent=2)+'\n');assert len(rows)==10