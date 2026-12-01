from pathlib import Path
from PIL import Image
import numpy as np
R=Path(__file__).resolve().parent/'maps';R.mkdir(exist_ok=True);rng=np.random.default_rng(501);y,x=np.mgrid[:192,:256];v=(np.sin(x*.063+y*.087+np.sin(y*.09)*1.8)+np.sin(x*.018-y*.14+np.cos(x*.06)))*3+rng.normal(0,1.4,x.shape);panes=((x//32+y//48)%3-1)*3;v+=panes
for name,base,k in [('shell',[235,227,210],1),('rough',[108,108,108],1.6),('liner',[40,52,65],.45)]:Image.fromarray(np.uint8(np.clip(np.array(base)+v[:,:,None]*k,0,255))).save(R/(name+'.png'))
