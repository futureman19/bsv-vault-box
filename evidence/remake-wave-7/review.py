"""Reconcile deliverable bytes and compose actual-model review sheets (no network)."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
from zipfile import ZipFile
import hashlib,json,base64
out=Path(__file__).resolve().parent
root=out.parents[1]
ids='niger oman senegal solomon-islands suriname uganda tuvalu tunisia atlantic-ocean southern-ocean'.split()
def meta(p):return dict(path=p.relative_to(root).as_posix(),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
def read(p):return json.loads(p.read_bytes())
rows=[]
for n in ids:
 f=root/'preview'/f'{n}-v2'; h=f/f'{n}-v2.html'; g=f/f'{n}.glb'; z=next(f.glob('*.zip')); poster=f/'poster.png'; old=root/'docs/assets/gallery/models'/f'{n}.jpg'; inventory=read(f/'inventory.json')
 with ZipFile(z) as a:
  names=a.namelist();assert len(names)==len(set(names));assert {h.name,g.name,n+'.blend',poster.name,'design-brief.md'}<=set(names)
  for name in names:assert a.read(name)==(f/name).read_bytes(),(n,name)
 for name,sha in inventory.items():assert meta(f/name)['sha256']==sha,(n,name)
 assert base64.b64encode(g.read_bytes()) in h.read_bytes() and h.stat().st_size<5000000
 s=read(f/'source-check.json');assert s['collision_samples']==81 and not s['collisions'] and read(f/'parity-check.json')['source_and_export_geometry_match']
 rows.append(dict(id=n,preview=f.relative_to(root).as_posix(),glb=meta(g),html=meta(h),source=meta(f/(n+'.blend')),zip=meta(z),poster=meta(poster),previous_poster=meta(old),comparison=meta(f/'comparison.jpg'),archive_entries=len(names),pose_samples=s['collision_samples'],visual_approval='pending',promo=None))
(out/'model-ledger.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf8')
for i in range(2):
 sheet=Image.new('RGB',(1120,1660),'#131820');d=ImageDraw.Draw(sheet);font=ImageFont.truetype('arial.ttf',24);small=ImageFont.truetype('arial.ttf',18)
 d.text((24,10),f'BoxSV  /  Wave 7 model review  /  {i+1} of 2',font=font,fill='white');d.text((24,49),'Previous model',font=small,fill='#e1c596');d.text((580,49),'Remade model  •  not promotional artwork',font=small,fill='#e1c596')
 for j,r in enumerate(rows[i*5:i*5+5]):
  y=82+j*312;d.text((24,y),r['id'].title(),font=font,fill='white');
  for k,role in enumerate(['previous_poster','poster']):
   im=ImageOps.contain(Image.open(root/r[role]['path']).convert('RGB'),(530,274));sheet.paste(im,(k*550+20+(530-im.width)//2,y+32+(274-im.height)//2))
 sheet.save(out/f'model-review-{i+1}.jpg',quality=91)
print('Verified',len(rows),'bundles and archives; review sheets written.')