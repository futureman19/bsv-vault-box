from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,math
R=Path(__file__).resolve().parent/'maps';R.mkdir(exist_ok=True);y,x=np.mgrid[:256,:512];rng=np.random.default_rng(271)
g=8*np.sin(.72*y+2*np.sin(x*.022+y*.04))+7*np.sin(.16*y+1.6*np.cos(x*.013)) +rng.normal(0,2,(256,512));wood=np.clip(np.array([148,83,47])+g[:,:,None]*[1,.8,.63],0,255).astype('uint8');im=Image.fromarray(wood);im.save(R/'timber.png');Image.fromarray(np.uint8(np.clip(132+1.3*g,0,255))).save(R/'rough.png');F=im.copy();D=ImageDraw.Draw(F)
for h,c in [(27,'#46271c'),(23,'#e7c589'),(20,'#106760'),(17,'#432f30')]:D.rectangle((0,129-h,512,129+h),fill=c)
for j in range(-1,18):
 cx=j*32;D.polygon([(cx-16,129),(cx,114),(cx+16,129),(cx,144)],fill='#dcac77');D.polygon([(cx-11,129),(cx,119),(cx+11,129),(cx,139)],fill='#23867b' if j%2 else '#ab5c64');D.line((cx-5,129,cx+5,129),fill='#fff1d1',width=2)
F.save(R/'field.png')