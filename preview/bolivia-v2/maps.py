from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent/'maps';P.mkdir(exist_ok=True);y,x=np.mgrid[:256,:512];rnd=np.random.default_rng(723);n=rnd.normal(0,3,x.shape);vein=np.sin(y*.09+np.sin(x*.025)*3+np.sin(y*.14)*.8);grain=n+4*np.sin(x*.032+np.cos(y*.034))+2*np.cos(y*.075)+3*vein-14*(rnd.random(x.shape)<.035);img=np.array((238,240,234))[None,None,:]+grain[:,:,None]
palette=['652746','b43859','f99838','e6b84f','196a6b','4cade0','523b84','be3463','ec6d48','823e62']; bounds=[0,6,12,14,18,22,24,29,34,39,44];
for i,h in enumerate(palette):
 mask=(y>=132+bounds[i])&(y<132+bounds[i+1]); rgb=[int(h[j:j+2],16) for j in (0,2,4)];img[mask]=rgb+(n[mask]+5*(x[mask]%3==0)-5*(y[mask]%3==0))[:,None]
mask=(y>=149)&(y<=154)&((np.abs(x%16-8)+np.abs(y-152)*2)<5);img[mask]=[250,217,145]
Image.fromarray(np.uint8(img.clip(0,255))).save(P/'shell.png');Image.fromarray(np.uint8((178+n*4+vein*13).clip(0,255))).save(P/'rough.png')
