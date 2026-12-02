from pathlib import Path
import numpy as np, math
from PIL import Image, ImageDraw
P=Path(__file__).resolve().parent/'maps';P.mkdir(exist_ok=True);W,H=512,256;y,x=np.mgrid[:H,:W];noise=np.random.default_rng(102).normal(0,1,(H,W))
vein=np.sin(y*.23+1.9*np.sin(x*.022)+.8*np.cos(x*.062+y*.028));tone=4*vein+3*np.sin(x*.04+y*.06)+noise*3.2-10*(noise<-1.65);rgb=np.array([210,182,133])+tone[:,:,None];im=Image.fromarray(np.uint8(np.clip(rgb,0,255)));d=ImageDraw.Draw(im)
for cy in [72,184]:
 d.rectangle((0,cy-17,W,cy+17),fill='#175143');
 for x0 in range(-32,W+32,32):
  steps=[(0,-12),(4,-12),(4,-8),(8,-8),(8,-4),(12,-4),(12,4),(8,4),(8,8),(4,8),(4,12),(-4,12),(-4,8),(-8,8),(-8,4),(-12,4),(-12,-4),(-8,-4),(-8,-8),(-4,-8),(-4,-12),(0,-12)]
  d.line([(x0+a,cy+b) for a,b in steps],fill='#e6b85e',width=2);d.rectangle((x0-3,cy-3,x0+3,cy+3),fill='#a8ab77')
 for off in [-20,20]:d.line((0,cy+off,W,cy+off),fill='#9a7337',width=2)
rough=142+noise*6+6*vein
im.save(P/'shell.png');Image.fromarray(np.uint8(np.clip(rough,0,255))).save(P/'rough.png')
