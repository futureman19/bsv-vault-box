from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
g=4*n+2*np.cos(x*.8+np.sin(y*.4))+3*np.sin(y*.12+x*.05);rgb=[53,54,87]
Image.fromarray(np.uint8(np.clip(g[:,:,None]+rgb,0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(140+3*g,0,255))).save(P/'rough.png')
im=Image.new('RGB',(512,256),(40,40,63));p=ImageDraw.Draw(im)
for cy in [26,230]:
 p.line((0,cy,512,cy),fill=(180,173,151),width=4)
 for x in range(0,512,9):p.line((x,cy-12,x+4,cy-12),fill=(201,176,136),width=3)
for x in range(-32,546,64):
 for w,h in [(35,75),(25,54),(13,29)]:p.line([(x-w,128),(x,128-h),(x+w,128),(x,128+h),(x-w,128)],fill=(191,192,194),width=4)
im.save(P/'weave.png')
