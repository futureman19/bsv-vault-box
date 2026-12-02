from pathlib import Path
import numpy as np,math
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parent;GREECE=R.name.startswith('greece');P=R/'maps';P.mkdir(exist_ok=True);W=512;H=256;y,x=np.mgrid[:H,:W];t=x/W*math.tau;v=y/H*math.tau;noise=np.random.default_rng(24).normal(0,1,(H,W));wave=np.sin(2*t+2*v+.64*np.sin(3*v+t)+.19*np.sin(t+7*v));line=np.exp(-abs(wave)*24);shade=3*np.cos(t+v)+noise*1.8-line*26
im=Image.fromarray(np.uint8(np.clip(np.array([232,225,209] if GREECE else [126,30,48])[None,None,:]+shade[:,:,None],0,255)));d=ImageDraw.Draw(im)
if GREECE:
 for base in [46,173]:
  d.rectangle((0,base-5,W,base+30),fill='#f5ead3');d.line((0,base-6,W,base-6),fill='#ad563d',width=3);d.line((0,base+31,W,base+31),fill='#aa5337',width=3)
  for i in range(-1,17):
   a=i*32;d.line([(a,base+25),(a+26,base+25),(a+26,base+4),(a+7,base+4),(a+7,base+17),(a+19,base+17),(a+19,base+10)],fill='#174778',width=4);d.line([(a,base+25),(a,base),(a+32,base)],fill='#174778',width=3)
else:
 for row in range(4):
  for col in range(-1,9):
   a=col*64+32*(row%2);b=row*64;pts=[]
   for j in range(81):
    q=j*math.tau/80;h=(1-math.cos(q))/2;pts.append((a+16+13*math.sin(q)*(1-h*.63)+22*h*h,b+49-42*h))
   d.line(pts,fill='#e5b65c',width=2);d.ellipse((a+12,b+32,a+26,b+46),outline='#f9d590',width=2);d.ellipse((a+17,b+37,a+21,b+41),fill='#50968b');d.arc((a+22,b+10,a+39,b+33),20,165,fill='#d38a37',width=2)
 for b in (28,219):d.line((0,b,W,b),fill='#d19845',width=2)
im.save(P/'shell.png');Image.fromarray(np.uint8(np.clip(105+noise*3+18*line,0,255))).save(P/'rough.png')
