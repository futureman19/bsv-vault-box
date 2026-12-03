from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
g=3*n+4*np.sin(.07*y+.8*np.cos(.035*x));rgb=[199,177,141]
Image.fromarray(np.uint8(np.clip(g[:,:,None]+rgb,0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(125+3*g,0,255))).save(P/'rough.png')
im=np.where(((x//24+y//85)%2)[:,:,None],np.array([169,35,38]),np.array([241,230,205]));im[:5]=[181,143,69];im[-5:]=[181,143,69];Image.fromarray(im.astype('uint8')).save(P/'weave.png')