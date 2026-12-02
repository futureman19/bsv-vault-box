from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
g=3.9*np.cos(x*.43)+1.2*n+1.3*np.sin(y*.12);rgb=[222,226,218]
Image.fromarray(np.uint8(np.clip(g[:,:,None]+rgb,0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(125+3*g,0,255))).save(P/'rough.png')
im=Image.fromarray(np.uint8(np.clip(np.array([228,231,219])+g[:,:,None],0,255)));d=ImageDraw.Draw(im);blue='#204873'
for j in range(-1,10):
 q=j*64;d.line([(q+k,126+int(35*np.sin(k*np.pi/32))) for k in range(65)],fill=blue,width=3)
 for k,dr in [(9,-1),(35,1)]:
  a=q+k;b=126+int(35*np.sin(k*np.pi/32));d.line((a,b,a+8,b+dr*41),fill=blue,width=3);d.polygon([(a+2,b+dr*12),(a-8,b+dr*20),(a-9,b+dr*33),(a+4,b+dr*24)],fill=blue)
  for t in range(5):
   xx=a+8+5*np.cos(t*1.256);yy=b+dr*45+10*np.sin(t*1.256);d.ellipse((xx-3,yy-6,xx+3,yy+6),fill=blue)
for yy in [15,22,233,240]:d.line((0,yy,512,yy),fill=blue,width=2)
im.save(P/'weave.png')