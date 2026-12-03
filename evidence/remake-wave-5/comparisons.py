from PIL import Image,ImageDraw,ImageOps
from pathlib import Path
import json
F=Path(__file__).resolve().parent
rows=json.loads((F/'model-ledger.json').read_bytes()); assert len(rows)==10
out=Image.new('RGB',(1440,1400),'#f4eee4'); d=ImageDraw.Draw(out)
for i,r in enumerate(rows):
 x=i//5*720;y=i%5*280;s=r['id'];d.text((x+8,y+4),s.upper()+'  |  MODEL (left) / PROMOTION (right)',fill='black');
 for j,p in enumerate([F.parent.parent/r['poster']['path'],F/'native'/('eritrea-call11' if s=='eritrea' else s)/'promo.png']):
  im=ImageOps.contain(Image.open(p).convert('RGB'),(354,250));out.paste(im,(x+360*j+(360-im.width)//2,y+24))
out.save(F/'comparisons-final.jpg',quality=94)
for j in range(2):out.crop((j*720,0,(j+1)*720,1400)).save(F/f'comparison-final-{j+1}.jpg',quality=94)
