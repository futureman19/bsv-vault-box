from pathlib import Path
from PIL import Image,ImageDraw,ImageOps
r=Path(__file__).resolve().parent;out=Image.new('RGB',(1200,800),'#14191e');pen=ImageDraw.Draw(out)
for f,rect,label in [('poster.png',(0,24,490,520),'Blender source'),('desktop-closed.png',(485,24,1200,510),'Offline desktop / closed'),('mobile-closed.png',(0,540,244,800),'Touch / closed'),('mobile-open.png',(250,540,506,800),'Touch / open'),('desktop-open-rear.png',(510,540,1200,800),'Open / rear hardware')]:
 im=Image.open(r/f).convert('RGB');im.thumbnail((rect[2]-rect[0],rect[3]-rect[1]));out.paste(im,(rect[0],rect[1]));pen.text((rect[0]+4,rect[1]-18),label,fill='white')
out.save(r/'comparison.jpg',quality=89)

Image.open(r/'poster.png').convert('RGB').crop((95,45,650,355)).save(r/'lid-detail.jpg',quality=94)
