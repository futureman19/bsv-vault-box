from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
if R.name.startswith('angola'):
 g=6*np.sin(.18*y+1.7*np.sin(x*.012))+4*np.sin(.8*y+.9*np.sin(.025*x))+6*np.cos(.042*y+2*np.sin(x*.009))+2*n;rgb=[82,43,28]
else:
 g=5*np.sin(.041*x+.052*y+2*np.cos(y*.017))+3*np.cos(.081*x-.14*y)+4*n-22*(n>1.85);rgb=[198,137,126]
Image.fromarray(np.uint8(np.clip(g[:,:,None]+rgb,0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(145+2*g,0,255))).save(P/'rough.png')
if R.name.startswith('angola'):
 im=Image.new('RGB',(512,256),'#8d2724');d=ImageDraw.Draw(im)
 for i in range(-64,513,64):
  d.polygon([(i,0),(i+42,0),(i+12,118),(i+50,256),(i+11,256),(i-21,123)],fill='#231b1a');d.line([(i+48,0),(i+21,118),(i+57,246)],fill='#d39249',width=4)
 for j in [7,20,235,248]:d.line((0,j,512,j),fill='#daa254',width=3)
 k=3*((x%3)==0)-4*((y%4)==0)+2*n;Image.fromarray(np.uint8(np.clip(np.array(im)+k[:,:,None],0,255))).save(P/'weave.png')
