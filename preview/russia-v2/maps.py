from PIL import Image,ImageDraw,ImageFilter
import numpy as np
from pathlib import Path
R=Path(__file__).resolve().parent/'maps';R.mkdir(exist_ok=True);g=np.random.default_rng(945)
y,x=np.mgrid[:96,:512];n=g.normal(0,2,(96,512))+2*np.sin(y*.4+np.sin(x*.06))
a=np.uint8(np.clip(np.array([221,207,182])+n[:,:,None],0,255)); im=Image.fromarray(a);d=ImageDraw.Draw(im)
for i in range(235):
 u=int(g.integers(0,512));v=int(g.integers(0,96));l=int(g.integers(2,23));h=int(g.choice([1,1,2,3]));d.polygon([(u,v),(u+l*.6,v-1),(u+l,v),(u+l*.35,v+h)],fill=g.choice([(70,55,49),(115,97,85),(143,123,104)],axis=0).tolist() if False else (int(g.integers(80,133)),86,76))
im.save(R/'birch.png');Image.fromarray(np.uint8(124+n*4)).save(R/'birch-rough.png');Image.fromarray(np.uint8(np.clip(np.array([111,10,30])+np.sin(x*.05+np.sin(y*.08))[:,:,None]*np.array([6,1,2])+g.normal(0,1,(96,512,1)),0,255))).save(R/'lacquer.png')