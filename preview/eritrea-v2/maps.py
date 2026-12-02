from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
g=3*np.sin(.023*x+.018*y)+2*n;rgb=[224,216,194]
row=y//65;p=((x+(row%2)*41)//84);grain=6*np.sin(x*.11+np.cos(y*.13))+8*n-32*(n>1.50)+9*np.sin(4*p+row);grain-=23*((y%65<3)|((x+row%2*41)%84<3));band=np.array([198,119,94])+grain[:,:,None]
for j in [9,18,237,246]:band[j:j+3]=[56,117,135]
Image.fromarray(np.uint8(np.clip(g[:,:,None]+rgb,0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(143+3*g,0,255))).save(P/'rough.png');Image.fromarray(np.uint8(np.clip(band,0,255))).save(P/'weave.png')
