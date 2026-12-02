from pathlib import Path
import numpy as np
from PIL import Image
P=Path(__file__).resolve().parent/'maps';P.mkdir(exist_ok=True);y,x=np.mgrid[:256,:512];rnd=np.random.default_rng(723);n=rnd.normal(0,3,x.shape);vein=np.sin(y*.09+np.sin(x*.025)*3+np.sin(y*.14)*.8);grain=n+4*np.sin(x*.032+np.cos(y*.034))+2*np.cos(y*.075)+3*vein-14*(rnd.random(x.shape)<.035);img=np.array((224,197,162))[None,None,:]+grain[:,:,None]

Image.fromarray(np.uint8(img.clip(0,255))).save(P/'shell.png');Image.fromarray(np.uint8((178+n*4+vein*13).clip(0,255))).save(P/'rough.png')
