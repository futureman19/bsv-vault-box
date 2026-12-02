from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,math
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True);q=R.name=='qatar-v2';y,x=np.mgrid[:256,:512];rng=np.random.default_rng(705);noise=rng.normal(0,2.4,x.shape);h=y+.031*x+4*np.sin(x/57)+3*np.sin(x/93+y/38);shade=noise+4*np.sin(h/8)+2*np.sin(h/1.5)+3*np.cos(h/19);im=Image.fromarray(np.uint8(np.clip(np.array([203,169,128] if q else [229,223,204])+shade[:,:,None],0,255)));d=ImageDraw.Draw(im)
for b in [47,179]:
 d.rectangle((0,b-13,512,b+13),fill='#65273c' if q else '#236562');d.line((0,b-15,512,b-15),fill='#bd965a',width=2);d.line((0,b+15,512,b+15),fill='#bd965a',width=2)
 for j in range(-1,17):
  a=j*32;d.polygon([(a,b),(a+15,b-10),(a+30,b),(a+15,b+10)],fill='#dfdfcb' if q else '#e5d6ac');d.polygon([(a,b),(a+15,b-10),(a+10,b),(a+15,b+10)],fill='#b6c6be' if q else '#b59b6f');d.polygon([(a+10,b),(a+15,b-5),(a+20,b),(a+15,b+5)],fill='#f6e9d9' if q else '#226b68')
im.save(P/'shell.png');Image.fromarray(np.uint8(np.clip(120+noise*3+9*np.sin(h/8),0,255))).save(P/'rough.png')
