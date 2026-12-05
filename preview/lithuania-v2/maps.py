from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
phase=y*.21+2*np.sin(x*.016+.4*np.sin(y*.033));g=2*n+7*np.sin(phase)+4*np.sin(phase*3.9)+12*np.exp(-(np.sin(phase*.25)/.18)**2);rgb=[83,49,31]
Image.fromarray(np.uint8(np.clip(g[:,:,None]+rgb,0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(125+3*g,0,255))).save(P/'rough.png')
a=(x+y//3)%14;b=(x-y//3)%14;over=((x+y//3)//14+(x-y//3)//14)%2;g=np.where(over,15*np.cos(a*.40),15*np.cos(b*.40))+1.8*n;im=np.clip(np.array([162,123,65])+g[:,:,None]*[1,.85,.55],0,255).astype('uint8');im[(y<9)|(y>246)]=[118,81,38]
Image.fromarray(im).save(P/'weave.png')
