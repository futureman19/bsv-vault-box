from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True);W,H=512,256;y,x=np.mgrid[:H,:W];rng=np.random.default_rng(19);n=rng.normal(0,1.7,(H,W));grain=np.sin(.49*y+2*np.sin(x*.024+y*.051)+.8*np.sin(x*.062-y*.086));shade=n+grain*5+4*np.sin(.11*y+.65*np.cos(x*.023));
im=Image.fromarray(np.uint8(np.clip(np.array([65,35,25])+shade[:,:,None]*[1.5,.8,.6],0,255)));d=ImageDraw.Draw(im)
for b in [55,163]:
 d.rectangle((0,b,W,b+38),fill='#30221e')
 for j in range(-1,17):
  a=j*32; cols=['#bc3837','#e9dcbf','#31684a'] if j%2 else ['#43815e','#efe4cd','#a63632']
  for k,col in zip([0,4,9],cols):d.polygon([(a+k,b+19),(a+16,b+k+2),(a+32-k,b+19),(a+16,b+36-k)],fill=col)
 for h in [0,37]:d.line((0,b+h,W,b+h),fill='#d8be98',width=2)
a=np.asarray(im).astype(float);a+=((x+y)%3==0)[:,:,None]*5-((x-y)%3==0)[:,:,None]*5;im=Image.fromarray(a.clip(0,255).astype('uint8'))
im.save(P/'shell.png');Image.fromarray(np.uint8(np.clip(113+shade*2,0,255))).save(P/'rough.png')
