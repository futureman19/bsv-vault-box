from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
g=3*n+6*np.sin(.078*y+1.6*np.cos(.024*x)) + 8*np.exp(-((np.sin(.029*y+.8*np.cos(.021*x)))/.14)**2);rgb=[197,154,103]
Image.fromarray(np.uint8(np.clip(g[:,:,None]+rgb,0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(125+3*g,0,255))).save(P/'rough.png')
u=(x%64-31.5)/32;v=(y%128-63.5)/64;a=np.arctan2(v,u);r=np.hypot(u,v);im=np.zeros((*x.shape,3),dtype='uint8');im[:]=[222,207,163];im[(r<.63+.22*np.cos(4*a))]=[28,100,100];im[r<.39+.14*np.cos(4*a)]=[185,159,74];im[r<.22]=[28,78,99];im[(abs(u)+abs(v)>1.30)]=[34,110,115];im[(abs(u)>.94)|(abs(v)>.94)]=[113,106,81]
Image.fromarray(im).save(P/'weave.png')
