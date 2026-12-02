from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
R=Path(__file__).resolve().parent/'maps';R.mkdir(exist_ok=True);y,x=np.mgrid[:256,:512];rng=np.random.default_rng(42);noise=rng.normal(0,1.7,x.shape);d=Image.new('RGB',(512,256),'#152742');p=ImageDraw.Draw(d)
def med(cx,cy,r,c):
 pts=[(0,-7),(2,-7),(2,-5),(4,-5),(4,-3),(6,-3),(6,-1),(8,-1),(8,1),(6,1),(6,3),(4,3),(4,5),(2,5),(2,7),(0,7),(-2,7),(-2,5),(-4,5),(-4,3),(-6,3),(-6,1),(-8,1),(-8,-1),(-6,-1),(-6,-3),(-4,-3),(-4,-5),(-2,-5),(-2,-7)];p.polygon([(cx+a*r/8,cy+b*r/8) for a,b in pts],fill=c)
for yy in [42,211]:
 p.rectangle((0,yy-12,512,yy+12),fill='#912e31');p.line((0,yy-14,512,yy-14),fill='#d9ac67',width=2);p.line((0,yy+14,512,yy+14),fill='#d9ac67',width=2)
 for xx in range(0,530,16):med(xx,yy,7,'#d9ac67');med(xx,yy,3,'#223951')
for xx in range(-32,550,74):
 for rr,cc in [(36,'#c79a5e'),(32,'#882e36'),(23,'#b64840'),(16,'#e7bc78'),(11,'#243a55'),(5,'#ce7157')]:med(xx,126,rr,cc)
 for yy in [79,173]:med(xx+37,yy,8,'#b07847');med(xx+37,yy,4,'#942f39')
arr=np.asarray(d).astype(float)+(noise+1.9*np.sin(2*x)+1.7*np.cos(2*y))[:,:,None];Image.fromarray(np.uint8(np.clip(arr,0,255))).save(R/'shell.png');Image.fromarray(np.uint8(np.clip(127+noise*5+9*np.cos(y*1.8),0,255))).save(R/'rough.png')