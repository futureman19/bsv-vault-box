"""From the repo checkout: assemble actual-render comparison, ZIP and verify recovered viewer."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import hashlib,json,zipfile,struct,subprocess,sys,tempfile
R=Path(__file__).resolve().parent; B=R.with_name('uganda-v2'); E=R.parents[1]/'evidence/remake-wave-7'; E.mkdir(exist_ok=True,parents=True)
def load(p):return json.loads(p.read_bytes())
def digest(b):return hashlib.sha256(b).hexdigest()
def info(p):return {'path':p.name,'bytes':p.stat().st_size,'sha256':digest(p.read_bytes())}
def font(size):
 try:return ImageFont.truetype('segoeui.ttf',size)
 except OSError:return ImageFont.load_default(size=size)
board=Image.new('RGB',(1480,1280),'#121a19'); d=ImageDraw.Draw(board)
d.text((30,12),'UGANDA   /   Silverback at the forest edge',font=font(36),fill='#f2edda');d.text((32,67),'Actual Blender renders  /  No promotional artwork',font=font(21),fill='#adc3af')
for i,(folder,version,crop) in enumerate([(B,'V2   /   Previous model',(195,121,477,328)),(R,'V3   /   Revised model',(278,147,686,446))]):
 im=Image.open(folder/'poster.png').convert('RGB'); x=24+732*i;d.text((x,125),version,font=font(28),fill='#eac190'); hero=ImageOps.contain(im,(700,572),Image.Resampling.LANCZOS);board.paste(hero,(x+(700-hero.width)//2,175));tile=ImageOps.contain(im.crop(crop),(700,460),Image.Resampling.LANCZOS);board.paste(tile,(x+(700-tile.width)//2,792));
d.text((26,747),'LID DETAIL   /   Enlarged crops from the renders above',font=font(20),fill='#adc3af');board.save(R/'uganda-model-review.jpg',quality=93);(E/'uganda-model-review.jpg').write_bytes((R/'uganda-model-review.jpg').read_bytes())
archive=R/'uganda-v3-source.zip';files=sorted(p for p in R.rglob('*') if p.is_file() and p!=archive and '__pycache__' not in p.parts and p.suffix not in ('.blend1','.pyc'));members={p.relative_to(R).as_posix():info(p) for p in files};assert {'uganda.glb','uganda.blend','uganda-v3.html','uganda-model-review.jpg','poster.png','maps/shell.png','author.py','diorama.py'}.issubset(members)
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in files:z.write(p,p.relative_to(R).as_posix())
with tempfile.TemporaryDirectory() as t,zipfile.ZipFile(archive) as z:
 assert z.testzip() is None and sorted(z.namelist())==sorted(members);z.extractall(t); T=Path(t);assert all(digest((T/n).read_bytes())==v['sha256'] for n,v in members.items());subprocess.run([sys.executable,'verify_browser.py'],cwd=T,check=True,stdout=subprocess.DEVNULL);recovery=load(T/'browser-check.json')
def model(folder,v):
 b=(folder/'uganda.glb').read_bytes();g=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]]);return {'assets':{n:info(folder/p) for n,p in [('glb','uganda.glb'),('html',f'uganda-v{v}.html'),('poster','poster.png'),('source','uganda.blend'),('archive',f'uganda-v{v}-source.zip')]},'triangles':sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives']),'materials':len(g['materials']),'meshes':len(g['meshes'])}
report={'baseline':'209fe9d8b9746fcae0c8a0ebbab5842d39714408','previous':model(B,2),'candidate':model(R,3),'qa':{n:load(R/(n+'.json')) for n in ['source-check','parity-check','reexport-check','browser-check','extended-check','viewer-qa']},'archive_recovery':{'members':members,'crc_verified':True,'fresh_extraction_bytes_verified':True,'offline_browser':recovery},'review':info(R/'uganda-model-review.jpg'),'disposition':'Owner visual approval required; rear digits are subtle at gallery scale. No promo update or release. Call 18 stale; 23-24 reserved.'};(E/'uganda-model-revision.json').write_text(json.dumps(report,indent=2),encoding='utf-8');print(report['candidate'],len(members))
