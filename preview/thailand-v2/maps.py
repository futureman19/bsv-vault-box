from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True);W,H=512,256;y,x=np.mgrid[:H,:W];rng=np.random.default_rng(19);n=rng.normal(0,1.7,(H,W));grain=np.sin(.49*y+2*np.sin(x*.024+y*.051)+.8*np.sin(x*.062-y*.086));shade=n+grain*5+4*np.sin(.11*y+.65*np.cos(x*.023));
im=Image.fromarray(np.uint8(np.clip(np.array([9,63,48])+shade[:,:,None]*.36,0,255)));d=ImageDraw.Draw(im)
for j in range(6):
 for k in range(-2,13):
  a=k*48+(j%2)*24;b=j*48-10
  pts=[(a,b+40),(a-5,b+33),(a-4,b+25),(a+3,b+14),(a+4,b+23),(a+10,b+17),(a+24,b+7),(a+29,b),(a+27,b+13),(a+18,b+24),(a+16,b+31),(a+14,b+27),(a+12,b+36),(a+7,b+40)]
  d.polygon(pts,fill='#d8a849');d.line([(a+2,b+35),(a+3,b+29),(a+12,b+24),(a+21,b+14)],fill='#5d5029',width=2);d.arc((a-2,b+26,a+13,b+39),30,265,fill='#ffe29d',width=2)
for b in [45,202]:d.line((0,b,W,b),fill='#c1984c',width=2)
im.save(P/'shell.png');Image.fromarray(np.uint8(np.clip(106+shade*2.2,0,255))).save(P/'rough.png')
