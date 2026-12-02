from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True);W,H=512,256;y,x=np.mgrid[:H,:W];rng=np.random.default_rng(19);n=rng.normal(0,1.7,(H,W));grain=np.sin(.49*y+2*np.sin(x*.024+y*.051)+.8*np.sin(x*.062-y*.086));shade=n+grain*5+4*np.sin(.11*y+.65*np.cos(x*.023));
shade=n*3+6*np.sin(.09*x+.063*y+1.5*np.sin(.031*y))+2*np.cos(y*.59+x*.39);im=Image.fromarray(np.uint8(np.clip(np.array([65,69,72])+shade[:,:,None],0,255)));d=ImageDraw.Draw(im)
for b in [60,176]:
 d.rectangle((0,b,W,b+13),fill='#302e2d');d.line((0,b,W,b),fill='#92413d',width=2)
 for j in range(-2,W,5):
  h=b+4+abs((j//5)%6-3);d.ellipse((j,h,j+2,h+3),fill='#d0af81' if (j//5)%4 else '#9d312b')
im.save(P/'shell.png');Image.fromarray(np.uint8(np.clip(113+shade*2,0,255))).save(P/'rough.png')
