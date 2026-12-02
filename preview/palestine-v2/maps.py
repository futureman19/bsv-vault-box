from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True);W,H=512,256
im=Image.new('RGB',(W,H),'#d8b381');d=ImageDraw.Draw(im)
d.rectangle((0,0,W,75),fill='#242427');d.rectangle((0,76,W,147),fill='#ece3cc');d.rectangle((0,148,W,194),fill='#235e49');d.rectangle((0,195,W,256),fill='#a62c35')
for j in range(4):
 for i in range(-2,35):
  a=i*16+(j%2)*8;b=76+j*16;d.polygon([(a,b),(a+7,b),(a+7,b+4),(a+12,b+9),(a+8,b+8),(a+11,b+14),(a+4,b+8),(a,b+8),(a-4,b+12),(a,b+4)],fill='#232927')
for base in (52,170,211):
 for i in range(-1,33):
  for step in range(8):
   a=i*32+step*4;b=base+4*min(step,8-step)-8;d.line((a,b,a+3,b+3),fill='#f0d0a3',width=1);d.line((a,b+3,a+3,b),fill='#edb39d',width=1)

y,x=np.mgrid[:H,:W];noise=np.random.default_rng(23).normal(0,2,(H,W))+2*((x%3)==0)-3*((y%4)==0);Image.fromarray(np.uint8(np.clip(np.array(im)+noise[:,:,None],0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(135+3*noise,0,255))).save(P/'rough.png')
