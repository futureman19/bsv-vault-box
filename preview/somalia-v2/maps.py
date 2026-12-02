from pathlib import Path
import numpy as np, math
from PIL import Image, ImageDraw
P=Path(__file__).resolve().parent/'maps';P.mkdir(exist_ok=True);W,H=512,256;y,x=np.mgrid[:H,:W];noise=np.random.default_rng(102).normal(0,1,(H,W))
# Alternating warp/weft highlights laid over a large stepped-lozenge pattern.
a=(x//4)%16;b=(y//4)%16;radius=abs(a-8)+abs(b-8);palette=np.array([[29,46,75],[48,93,95],[211,178,108],[221,213,181],[29,65,85]])
id=np.where(radius<3,2,np.where(radius<5,0,np.where(radius<7,3,np.where(radius<9,1,4))));id=np.where(((y//4)%24==0),2,id);warp=((x//4+y//4)%2)==0;tone=np.where(warp,4-abs(x%4-1)*8,4-abs(y%4-1)*9)+noise*2
im=Image.fromarray(np.uint8(np.clip(palette[id]+tone[:,:,None],0,255)));rough=162+tone*.8+noise*2
im.save(P/'shell.png');Image.fromarray(np.uint8(np.clip(rough,0,255))).save(P/'rough.png')
