from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
u=x%64;v=y%64;g=n*3+2*np.sin(x*2)+2*np.sin(y*2);im=np.zeros((256,512,3))+[86,46,31];light=[224,203,156];och=[188,128,65];mask=np.abs(np.abs(u-32)+np.abs(v-32)-24)<3;stripes=(x//64)%2==1;im[mask&~stripes]=light;im[stripes&((u%16)<3)&(v>12)&(v<52)]=och;im[(v<3)|((v>5)&(v<8))]=light;im+=g[:,:,None];accent=np.zeros_like(im)+[149,92,54]+g[:,:,None]
Image.fromarray(np.clip(im,0,255).astype('uint8')).save(P/'shell.png');Image.fromarray(np.clip(155+g*2,0,255).astype('uint8')).save(P/'rough.png');Image.fromarray(np.clip(accent,0,255).astype('uint8')).save(P/'weave.png')
