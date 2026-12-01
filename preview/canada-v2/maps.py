from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
import numpy as np, random
R=Path(__file__).parent/'maps';R.mkdir(exist_ok=True);g=np.random.default_rng(394);r=random.Random(394)
y,x=np.mgrid[:256,:512];cloud=np.asarray(Image.fromarray(g.integers(0,255,(16,30),dtype='uint8')).resize((512,256),Image.Resampling.BICUBIC),float);v=(cloud-128)*.10+3*np.sin(y*.9+np.sin(x*.04))+g.normal(0,2,x.shape);im=Image.fromarray(np.clip(np.array([221,215,197])+v[:,:,None],0,255).astype('uint8'));d=ImageDraw.Draw(im)
for i in range(470):
 a,b=r.randrange(512),r.randrange(256);w=r.randrange(2,33);c=r.randrange(58,174);d.polygon([(a,b),(a+w*.52,b-1),(a+w,b),(a+w*.7,b+r.choice([1,1,2])),(a+2,b+1)],fill=(c,c-3,c-9))
im.save(R/'birch.png');Image.fromarray(np.clip(153+v*1.25,0,255).astype('uint8')).save(R/'rough.png');im.resize((128,64)).save(R/'birch-end.png')
