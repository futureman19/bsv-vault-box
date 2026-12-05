from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
phase=.29*y+2.4*np.sin(x*.015+y*.07)+.34*np.sin(x*.037)
g=7*np.sin(phase)+5*np.sin(.115*y+.8*np.sin(.022*x))+1.9*n;rgb=[77,45,32]
Image.fromarray(np.uint8(np.clip(g[:,:,None]+rgb,0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(115+2*g,0,255))).save(P/'rough.png')
xx=np.abs((x%64)-32);yy=np.abs((y%128)-64)/2;dist=xx+yy;pat=((dist>22)&(dist<30))|(dist<8)|((y%128)<6);im=np.where(pat[:,:,None],[238,222,193],[125,23,40]);im=np.clip(im+((x%4==0)*3-(y%4==0)*2)[:,:,None],0,255)
Image.fromarray(im.astype('uint8')).save(P/'weave.png')
