from PIL import Image,ImageDraw
from pathlib import Path
import math,numpy as np
R=Path(__file__).parent/'maps';R.mkdir(exist_ok=True);mx=False
S=384;im=Image.new('RGB',(S,S),'#e8cfac');d=ImageDraw.Draw(im);T=96 if mx else 64
for j in range(-1,S//T+1):
 for i in range(-1,S//T+1):
  x,y=i*T+T/2,j*T+T/2
  def ring(rad,n,phase=0,alt=1):return [(x+rad*(alt if a%2 else 1)*math.cos(phase+a*math.tau/n),y+rad*(alt if a%2 else 1)*math.sin(phase+a*math.tau/n)) for a in range(n)]
  if mx:
   d.rectangle((x-T/2+1,y-T/2+1,x+T/2-2,y+T/2-2),fill='#fff0c8',outline='#25578f',width=2)
   for a in range(8):
    h=a*math.pi/4;points=[]
    for u,v in [(4,0),(16,7),(28,7),(39,0),(28,-7),(16,-7)]:points.append((x+u*math.cos(h)-v*math.sin(h),y+u*math.sin(h)+v*math.cos(h)))
    d.polygon(points,fill=('#164d89','#db476c','#e87522','#db476c')[(a+i+j)%4]);d.line([points[0],points[3]],fill='#f8ca7f',width=2)
   for rad,col in [(9,'#123659'),(5,'#ec962a')]:d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=col)
  else:
   d.polygon(ring(32,4,math.pi/4),fill='#14735f',outline='#eee0b4',width=2);d.polygon(ring(31,16,0,.53),fill='#1e456e',outline='#f3dfae',width=2);d.polygon(ring(12,8,math.pi/8),fill='#d4963a',outline='#e8dcb6');d.polygon(ring(6,4),fill='#176e63')
im.save(R/'tiles.png');g=np.random.default_rng(217);y,x=np.mgrid[:S,:S];noise=g.normal(0,1.9,(S,S))+2.1*np.sin(y*.17+2*np.sin(x*.04))+2.5*np.sin(y*.07+x*.018);bg=np.array([30,64,99] if mx else [178,97,68]);Image.fromarray(np.uint8(np.clip(bg+noise[:,:,None],0,255))).save(R/'ground.png');Image.fromarray(np.uint8(155+3*noise)).save(R/'rough.png')
