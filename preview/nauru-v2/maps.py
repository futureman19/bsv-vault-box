from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
g=2.9*n+4*np.sin(.085*y+2*np.cos(.041*x));rng=np.random.default_rng(921);shell=np.clip(g[:,:,None]+[232,222,202],0,255).astype('uint8');im=Image.fromarray(shell);draw=ImageDraw.Draw(im)
for i in range(1600):
 xx=int(rng.integers(512));yy=int(rng.integers(256));r=rng.choice([1,1,2,3]);draw.ellipse((xx,yy,xx+r*1.4,yy+r),fill=(194,179,151));draw.point((xx+1,yy),fill=(165,146,115))
im.save(P/'shell.png');Image.fromarray(np.uint8(np.clip(144+3*g,0,255))).save(P/'rough.png');wave=np.sin(.13*y+.8*np.cos(.059*x)+.2*np.sin(.12*x));band=np.clip(np.array([59,152,140])+np.maximum(0,wave-.80)[:,:,None]*460+n[:,:,None]*2,0,255).astype('uint8');band[:12]=[174,136,77];band[-12:]=[174,136,77];Image.fromarray(band).save(P/'weave.png')