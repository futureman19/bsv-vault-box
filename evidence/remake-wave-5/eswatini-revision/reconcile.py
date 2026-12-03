from pathlib import Path
import subprocess, hashlib, json, io
from PIL import Image, ImageDraw, ImageFont, ImageChops
here=Path(__file__).resolve().parent; root=here.parents[2]; wave=here.parent; d=root/'preview/eswatini-v2'
old='aae32208299edec47a4439834985fcba312b3360'; live='475433996a7aa89b5c73f1275b43c731824494a1'
def blob(rev,path):return subprocess.check_output(['git','show',rev+':'+path],cwd=root)
def sha(b):return hashlib.sha256(b).hexdigest()
pub=json.loads(blob(live,'docs/assets/gallery/models/index.json'))['eswatini']; assert sha(blob(live,'docs/'+pub['src']))==pub['sha256'] and sha((here/'live.jpg').read_bytes())==pub['poster_sha256']; assert (here/'rejected.jpg').read_bytes()==blob(old,'preview/eswatini-v2/poster.jpg')
board=Image.new('RGB',(1800,1060),'#181c20'); pen=ImageDraw.Draw(board); font=ImageFont.load_default(size=31)
for i,(name,path) in enumerate([('Live v1',here/'live.jpg'),('Rejected draft v2',here/'rejected.jpg'),('Revised draft v2',d/'poster.jpg')]):
 im=Image.open(path).convert('RGB'); x=i*600; pen.text((x+20,15),name,font=font); hero=im.copy();hero.thumbnail((594,550));board.paste(hero,(x+(600-hero.width)//2,65));
 for y,box,label in [(645,(.17,.14,.82,.49),'Lid detail'),(892,((.28,.54,.80,.68) if i==0 else (.25,.64,.77,.80)),'Body detail')]:
  p=im.crop(tuple(round(k*(im.width if j%2==0 else im.height)) for j,k in enumerate(box)));p.thumbnail((580,210));scale=min(580/p.width,210/p.height);p=p.resize((round(p.width*scale),round(p.height*scale)),Image.Resampling.LANCZOS);board.paste(p,(x+(600-p.width)//2,y));pen.text((x+16,y-28),label,font=ImageFont.load_default(size=18))
board.save(here/'three-way.jpg',quality=93)
base=json.loads(blob(old,'evidence/remake-wave-5/model-ledger.json'));rows=json.loads((wave/'model-ledger.json').read_bytes());assert len(rows)==10 and [r for r in rows if r['id']!='eswatini']==[r for r in base if r['id']!='eswatini']; a=Image.open(io.BytesIO(blob(old,'evidence/remake-wave-5/model-posters.jpg'))).convert('RGB');b=Image.open(wave/'model-posters.jpg').convert('RGB');diff=ImageChops.difference(a,b).getbbox();assert diff and diff[0]>=0 and diff[1]>=680 and diff[2]<=600 and diff[3]<=1020,diff
(here/'provenance.json').write_text(json.dumps(dict(public_commit=live,public_index_entry=pub,rejected_commit=old,revised=next(r for r in rows if r['id']=='eswatini'),changed_contact_sheet_pixels_bounds=diff,other_nine_ledger_entries_identical=True),indent=2))
