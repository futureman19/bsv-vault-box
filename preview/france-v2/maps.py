from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,math,random
R=Path(__file__).resolve().parent;P=R/'maps';P.mkdir(exist_ok=True);y,x=np.mgrid[:256,:512];rng=np.random.default_rng(224);noise=rng.normal(0,1,x.shape);random.seed(83)
def store(a,n): Image.fromarray(np.uint8(np.clip(a,0,255))).save(P/n)
g=noise*1.3+np.sin(y*.47)*1.4;store(np.array([228,216,185])+g[:,:,None],'shell.png');store(143+2.9*g,'rough.png')
im=Image.new('RGB',(512,256),'#f1e6ce');d=ImageDraw.Draw(im);ink='#263b60';faint='#5c7190'
for cx,cy in [(60,96),(190,192),(318,96),(445,192)]:
 # Original miniature engraved pastoral vignette: pavilion, poplars, hill hatching.
 for k in range(8):
  d.arc((cx-60+k*3,cy-9+k*3,cx+61-k*3,cy+19+k*2),183,350,fill=faint,width=1)
 d.rectangle((cx-12,cy-21,cx+14,cy-1),outline=ink,width=2);d.polygon([(cx-17,cy-21),(cx-1,cy-36),(cx+18,cy-21)],outline=ink,fill=faint);d.arc((cx-3,cy-16,cx+6,cy-5),180,360,fill=ink,width=2);d.line((cx-3,cy-11,cx-3,cy-2),fill=ink,width=2)
 for t in [-41,-31,28,39]:
  h=random.randrange(29,57);d.line((cx+t,cy-2,cx+t,cy-h),fill=ink,width=2)
  for yy in range(4,h,3):
   w=2+5*math.sin(math.pi*yy/h);d.line((cx+t-w,cy-yy+3,cx+t,cy-yy-2,cx+t+w,cy-yy+1),fill=ink)
 for k in range(15):
  xx=cx-41+6*k;yy=cy+23+9*math.sin(k*.42);d.line((xx,yy,xx+7,yy-3),fill=faint);d.ellipse((xx+1,yy-6,xx+5,yy-3),fill=ink)
for yy in (5,10,245,250):d.line((0,yy,512,yy),fill=ink,width=2)
store(np.array(im)+g[:,:,None],'weave.png')