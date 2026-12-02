from pathlib import Path
from PIL import Image
import numpy as np
R=Path(__file__).resolve().parent/'maps';R.mkdir(exist_ok=True);Y,X=np.mgrid[:256,:512];u=(X+.5)/512;v=(Y+.5)/256
s=np.zeros((256,512,3))+[12,35,88];w=[247,240,224];r=[191,19,57];dx=u-.5;dy=v-.5
for k in [-1,1]:
 dist=(dy-k*dx)/1.118;s[np.abs(dist)<.10]=w;s[(-dist*np.sign(dx)>0)&(-dist*np.sign(dx)<.067)]=r
s[(abs(dx)<.0833)|(abs(dy)<.1667)]=w;s[(abs(dx)<.05)|(abs(dy)<.10)]=r
shade=np.sin(u*25+v*13)*1.5;Image.fromarray(np.uint8(np.clip(s+shade[:,:,None],0,255))).save(R/'shell.png');Image.fromarray(np.uint8(55+12*np.sin(u*44+v*18)+4*np.cos(v*57))).save(R/'rough.png')
