from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True); y,x=np.mgrid[:256,:512];rng=np.random.default_rng(25);n=rng.normal(0,1,x.shape)
g=4*np.sin(.064*y+.7*np.sin(.033*x))+2*n;rgb=[54,83,75]
colors=np.array([[145,36,42],[204,71,55],[239,190,129],[38,50,66],[162,35,48],[232,208,162],[64,103,106],[127,28,47]]);idx=np.digitize(x%72,[20,27,31,42,57,61,65]);stitch=6*np.cos((x%6-3)*.9+abs(y%8-4)*1.05)+2*n;band=colors[idx]+stitch[:,:,None]
Image.fromarray(np.uint8(np.clip(g[:,:,None]+rgb,0,255))).save(P/'shell.png');Image.fromarray(np.uint8(np.clip(143+3*g,0,255))).save(P/'rough.png');Image.fromarray(np.uint8(np.clip(band,0,255))).save(P/'weave.png')
