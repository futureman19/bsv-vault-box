from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True);W,H=512,256;y,x=np.mgrid[:H,:W];rng=np.random.default_rng(19);n=rng.normal(0,1.7,(H,W));grain=np.sin(.49*y+2*np.sin(x*.024+y*.051)+.8*np.sin(x*.062-y*.086));shade=n+grain*5+4*np.sin(.11*y+.65*np.cos(x*.023));
im=Image.fromarray(np.uint8(np.clip(np.array([70,37,23])+shade[:,:,None]*[1.4,.9,.6],0,255)));d=ImageDraw.Draw(im)
for b in [47,181]:
 d.rectangle((0,b-3,W,b+27),fill='#42251a');d.line((0,b-3,W,b-3),fill='#ad723c',width=2);d.line((0,b+27,W,b+27),fill='#aa6b34',width=2)
 for j in range(-1,17):
  a=j*32;d.polygon([(a,b+12),(a+16,b+1),(a+32,b+12),(a+16,b+24)],fill='#b96a32');d.polygon([(a+4,b+12),(a+16,b+5),(a+28,b+12),(a+16,b+20)],fill='#35271d');d.line([(a+10,b+12),(a+16,b+8),(a+22,b+12),(a+16,b+16),(a+10,b+12)],fill='#9c8740',width=2)
im.save(P/'shell.png');Image.fromarray(np.uint8(np.clip(106+shade*2.2,0,255))).save(P/'rough.png')
