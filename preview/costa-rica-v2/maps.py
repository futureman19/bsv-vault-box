from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,math
R=Path(__file__).resolve().parent/'maps';R.mkdir(exist_ok=True);y,x=np.mgrid[:256,:512];rng=np.random.default_rng(271)
g=8*np.sin(.72*y+2*np.sin(x*.022+y*.04))+7*np.sin(.16*y+1.6*np.cos(x*.013)) +rng.normal(0,2,(256,512));wood=np.clip(np.array([43,66,53])+g[:,:,None]*[1,.8,.63],0,255).astype('uint8');im=Image.fromarray(wood);im.save(R/'timber.png');Image.fromarray(np.uint8(np.clip(132+1.3*g,0,255))).save(R/'rough.png');F=im.copy();D=ImageDraw.Draw(F)
D.rectangle((0,0,512,256),fill='#ad271e')
for mid in (68,174):
 for h,c in [(43,'#25181a'),(39,'#efad3e'),(36,'#284e45'),(32,'#be3127')]:D.rectangle((0,mid-h,512,mid+h),fill=c)
 for j in range(-1,10):
  cx=j*64+(32 if mid==68 else 0);D.ellipse((cx-27,mid-27,cx+27,mid+27),fill='#352630',outline='#ffb23c',width=2)
  for k in range(8):
   a=math.tau*k/8;pts=[(cx+r*math.cos(a+b),mid+r*math.sin(a+b)) for r,b in [(4,0),(14,-.31),(24,0),(14,.31)]];D.polygon(pts,fill=['#f2ac24','#28aaa1','#eb7246','#87b844'][k%4])
  D.ellipse((cx-5,mid-5,cx+5,mid+5),fill='#ffe2a7')
F.save(R/'field.png')