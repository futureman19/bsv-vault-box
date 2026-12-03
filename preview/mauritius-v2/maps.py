from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
warp=np.mod(x,16);weft=np.mod(y,12);over=(x//16+y//12)%2==0
g=3*n+np.where(over,14*np.sin(np.pi*warp/16)-23*(warp<2),14*np.sin(np.pi*weft/12)-23*(weft<2));rgb=[178,143,87]
Image.fromarray(np.uint8(np.clip(g[:,:,None]+rgb,0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(140+3*g,0,255))).save(P/'rough.png')
im=Image.new('RGB',(512,256),(24,105,102));p=ImageDraw.Draw(im)
import math
for x in range(0,513,64):
 for k in range(6):
  a=k*math.tau/6;pts=[(x+int(r*math.cos(a+t)),128+int(2.5*r*math.sin(a+t))) for r,t in [(0,0),(16,-.18),(24,.08),(22,.42),(12,.55)]];p.polygon(pts,fill=(239,111+6*(k%2),83))
 p.ellipse((x-4,118,x+4,138),fill=(246,195,81))
for y in [17,238]:p.line((0,y,512,y),fill=(229,184,113),width=5)
im.save(P/'weave.png')
