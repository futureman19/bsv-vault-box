from pathlib import Path
from PIL import Image
import numpy as np
r=Path(__file__).resolve().parent;d=r/'maps';d.mkdir(exist_ok=True);y,x=np.mgrid[:256,:512];n=np.random.default_rng(36).normal(0,1,x.shape);eg=r.name.startswith('equatorial');g=(5*np.sin(y*.32+2*np.sin(x*.016))+4*np.cos(y*.098+1.7*np.cos(x*.012))+3*n) if eg else (8*np.sin(y*.089+2*np.cos(x*.013))+6*np.sin(y*.3+.9*np.sin(x*.015))+4*n);rgb=[72,41,29] if eg else [159,103,71]
def save(name,a):Image.fromarray(np.uint8(np.clip(a,0,255))).save(d/name)
save('shell.png',rgb+g[:,:,None]);save('rough.png',142+2*g);u=(x if eg else x+y//3);v=(y//2 if eg else x-y//3);a=u%16;b=v%16;over=((u//16+v//16)%2)==0;strand=np.where(over,np.sin(np.pi*a/16),np.sin(np.pi*b/16));pig=np.where(over,((u//16)%5<2),((v//16)%6==0));col=np.array([157,109,66] if eg else [188,144,85])+ (33*strand-18-34*pig+2*n+2*np.sin(2.6*np.where(over,a,b)))[:,:,None];save('weave.png',col)
