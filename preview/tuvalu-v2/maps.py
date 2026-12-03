from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)

def save(f,a):Image.fromarray(np.uint8(np.clip(a,0,255))).save(P/f)
u=x+2*y;v=x-2*y;alt=((u//16+v//16)%2)==0
fiber=np.where(alt,12*np.cos(u*np.pi/8)+2*np.sin(u*2),13*np.cos(v*np.pi/8)+2*np.sin(v*2))+2*n
save('shell.png',[183,151,96]+fiber[:,:,None]);save('rough.png',142+fiber*1.6)
im=[64,111,101]+fiber[:,:,None];mask=((abs((x%64)-32)/21+abs(y-128)/64)<1);im[mask]=([234,223,192]+fiber[:,:,None]*.35)[mask];im[(y%236)<6]=[216,192,134];save('weave.png',im)
