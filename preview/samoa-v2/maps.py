from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True);W,H=512,256
im=Image.new('RGB',(W,H),'#d8b381');d=ImageDraw.Draw(im)
for j in range(4):
 for i in range(-1,9):
  a=i*64;b=j*64;d.rectangle((a+1,b+1,a+63,b+63),outline='#452719',width=3);d.polygon([(a+32,b+4),(a+60,b+32),(a+32,b+60),(a+4,b+32)],fill='#954d2d',outline='#302019');d.polygon([(a+32,b+13),(a+51,b+32),(a+32,b+51),(a+13,b+32)],fill='#d8b381');d.polygon([(a+32,b+17),(a+44,b+32),(a+32,b+47),(a+20,b+32)],fill='#39251d');
  for k in range(3,19,5):d.line((a+4,b+k,a+k,b+4),fill='#483126',width=2);d.line((a+60,b+64-k,a+64-k,b+60),fill='#483126',width=2)
d.rectangle((0,166,W,195),fill='#2d211d');
for a in range(-24,512,24):
 d.polygon([(a,170),(a+20,170),(a+20,189)],fill='#d1a173');d.line([(a,174),(a+17,191),(a+5,191)],fill='#aa6440',width=2)

y,x=np.mgrid[:H,:W];noise=np.random.default_rng(23).normal(0,2,(H,W))+2*((x%3)==0)-3*((y%4)==0);Image.fromarray(np.uint8(np.clip(np.array(im)+noise[:,:,None],0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(135+3*noise,0,255))).save(P/'rough.png')
