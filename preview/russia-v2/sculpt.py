from math import sin,cos,pi,tau
maptex(wood,'lacquer.png','Base Color');birch=mat('Birch / paper bark',(.85,.8,.67));maptex(birch,'birch.png','Base Color');maptex(birch,'birch-rough.png','Roughness',True)
snow=mat('Winter / pearl snow',(.84,.9,.96),.7);ivory=mat('Porcelain / warm ivory',(.92,.80,.61),.33);brick=mat('Tower / oxblood brick',(.31,.039,.023),.44);green=mat('Malachite enamel',(.009,.25,.14),.22,.3);red=mat('Cinnabar enamel',(.50,.015,.012),.22,.27);blue=mat('Lapis enamel',(.014,.079,.36),.24,.29);fur=mat('Bear / umber',(.105,.043,.019),.76);mane=mat('Bear / cinnamon',(.16,.071,.031),.78);dark=mat('Obsidian',(.011,.007,.005),.36);twig=mat('Birch / dark twig',(.09,.065,.05),.72)
# Mesh batches use shared vertices at poles and cap endpoints.
class Batch:
 def __init__(self): self.v=[];self.f=[];self.ms=[];self.mi=[]
 def ring(self,pts):
  i=len(self.v);self.v.extend(pts);return list(range(i,i+len(pts)))
 def face(self,f,m):
  if m not in self.ms:self.ms.append(m)
  self.f.append(tuple(f));self.mi.append(self.ms.index(m))
 def bridge(self,a,b,m):
  n=max(len(a),len(b));
  for i in range(n):
   f=list(dict.fromkeys([a[i%len(a)],a[(i+1)%len(a)],b[(i+1)%len(b)],b[i%len(b)]]));self.face(f,m(i) if callable(m) else m)
 def obj(self,name,p=lid):
  me=bpy.data.meshes.new(name);me.from_pydata(self.v,[],self.f);me.update();o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o)
  for m in self.ms:me.materials.append(m)
  for f,i in zip(me.polygons,self.mi):f.material_index=i;f.use_smooth=True
  if p:parent(o,p)
  return o
 def ball(self,pt,r,m,n=20,h=12):
  x,y,z=pt;rx,ry,rz=r;a=self.ring([(x,y,z-rz)])
  for i in range(1,h+1):
   u=-pi/2+pi*i/h;b=self.ring([(x,y,z+rz)] if i==h else [(x+rx*cos(u)*cos(j*tau/n),y+ry*cos(u)*sin(j*tau/n),z+rz*sin(u)) for j in range(n)]);self.bridge(a,b,m);a=b
 def cord(self,pts,rs,m,n=6):
  pts=list(map(Vector,pts));a=None
  for i,(c,r) in enumerate(zip(pts,rs)):
   t=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized();s=t.cross(Vector((0,0,1)) if abs(t.z)<.85 else Vector((0,1,0))).normalized();v=t.cross(s);b=self.ring([c+r*(s*cos(j*tau/n)+v*sin(j*tau/n)) for j in range(n)])
   if a:self.bridge(a,b,m)
   else:self.face(b[::-1],m)
   a=b
  self.face(a,m)
# Front, back and sides are individually fitted; scroll plane slightly proud of lacquer.
for side in range(4):
 long=side<2;sg=(-1,1)[side%2];length=3.72 if long else 2.44
 def surf(u,z,push):return (u,sg*(1.24+push),z) if long else (sg*(1.86+push),u,z)
 band=cube('Birch plinth / panel',surf(0,.285,.002),(length,.024,.235) if long else (.024,length,.235),birch,bevel=.007,axis='X' if long else 'Y');layer=band.data.uv_layers.active
 for lp in band.data.loops:
  v=band.data.vertices[lp.vertex_index].co;layer.data[lp.index].uv=((v.x if long else v.y)/length+.5,v.z/.235+.5)
 e=Batch()
 for z in (.164,.409,.446,1.48):e.cord([surf(-length/2+.02,z,.009),surf(length/2-.02,z,.009)],[.012]*2,gold,8)
 for k in range(4 if long else 3):
  count=4 if long else 3;cx=(k+.5-count/2)*length/count;unit=length/count
  for flip in [-1,1]:
   pts=[]
   for j in range(32):
    t=j/31;ang=-pi/2+t*tau*1.25;r=(1-.84*t);pts.append(surf(cx+flip*(.24+.195*r*cos(ang))*unit,.97+.34*r*sin(ang),.013))
   e.cord(pts,[.016-.010*j/31 for j in range(32)],gold)
   for z,sign in [(.63,1),(1.31,-1)]:
    pts=[surf(cx+flip*unit*.26*t,z+sign*.10*sin(pi*t),.013) for t in [j/12 for j in range(13)]];e.cord(pts,[.008]*13,gold)
  e.ball(surf(cx,.97,.013),(.035,.035,.061),gold,10,6)
 e.obj('Chased scroll panel '+str(side),None)
e=Batch()
for x in [-1.49,1.49]:
 for y in [-.94,.94]:e.ball((x,y,-.035),(.19,.17,.144),gold)
e.obj('Gold bun feet',None)
# Undulating snow cushion; irregular margins, not a rectangular white tile.
e=Batch();N=72;x0,y0=0,0;prev=e.ring([(0,0,2.06)])
for k in range(1,8):
 f=k/7;pts=[]
 for j in range(N):
  a=tau*j/N;xx=1.63*math.copysign(abs(cos(a))**.65,cos(a))*f;yy=.98*math.copysign(abs(sin(a))**.65,sin(a))*f;z=2.055+.022*sin(4*xx+yy)*cos(5*yy)-.073*f**7;pts.append((xx,yy,z))
 b=e.ring(pts);e.bridge(b,prev,snow);prev=b
b=e.ring([(x,y,1.974) for x,y,z in pts]);e.bridge(b,prev,snow);e.face(b[::-1],snow);e.obj('Snow / wind pillow')
for idx,(x,y,rad,h,col,accent) in enumerate([(-.68,.41,.27,.65,green,ivory),(.07,.58,.34,.96,red,gold),(.84,.37,.255,.56,blue,ivory)]):
 e=Batch();z=2.03
 def lathe(profile,m,n=40,swirl=0,striped=False):
  a=None
  for zz,rr in profile:
   phase=swirl*(zz-profile[0][0])/(profile[-1][0]-profile[0][0]);pts=[]
   for j in range(n):
    th=tau*j/n+phase;r=rr*(1+(.046*cos(j*tau*8/n) if striped else 0));pts.append((x+r*cos(th),y+r*sin(th),zz))
   b=e.ring(pts)
   if a:e.bridge(a,b,(lambda j: accent if j%5==0 else m) if striped else m)
   else:e.face(b[::-1],m)
   a=b
  e.face(a,m)
 lathe([(z,rad*.93),(z+.06,rad),(z+.09,rad*.80),(z+h*.78,rad*.68)],brick,16)
 for frac in [.12,.66,.75]:lathe([(z+h*frac,rad*.83),(z+h*frac+.025,rad*.85)],ivory,24)
 for j in range(8):
  th=tau*j/8;e.cord([(x+rad*.74*cos(th),y+rad*.74*sin(th),z+h*.14),(x+rad*.69*cos(th),y+rad*.69*sin(th),z+h*.65)],[.025,.021],ivory,8)
 q=z+h*.76;hh=h*.73;lathe([(q+t*hh,rad*r) for t,r in [(0,.66),(.10,.86),(.24,1),(.40,1.01),(.57,.83),(.73,.51),(.87,.24),(1,.072)]],col,40,.74 if idx!=1 else -.72,True);e.ball((x,y,q+hh+.02),(.034,.034,.052),gold,12,8);e.obj('Onion dome '+str(idx+1))
# Continuous loft: rump, arched back, shoulder hump, neck and brow taper to muzzle.
e=Batch();yc=-.49;a=None
for xx,z,ry,rz in [(.84,2.50,.06,.09),(.73,2.53,.23,.27),(.54,2.54,.30,.31),(.28,2.55,.32,.30),(.03,2.56,.33,.33),(-.18,2.60,.32,.37),(-.34,2.65,.27,.31),(-.48,2.65,.22,.22),(-.63,2.65,.21,.20),(-.76,2.61,.17,.15),(-.91,2.58,.11,.083),(-.97,2.59,.073,.052)]:
 b=e.ring([(xx,yc+ry*cos(tau*j/24),z+rz*sin(tau*j/24)) for j in range(24)])
 if a:e.bridge(b,a,mane if xx<-.70 else fur)
 else:e.face(b,fur)
 a=b
e.face(a[::-1],mane);e.ball((-.979,yc,2.61),(.056,.087,.057),dark)
for s in [-1,1]:
 e.ball((-.54,yc+s*.155,2.806),(.084,.058,.088),fur);e.ball((-.739,yc+s*.153,2.682),(.029,.023,.027),dark)
 for hind in [0,1]:
  x=.54 if hind else -.21;step=s*(.15 if hind else -.17);y=yc+s*.17;e.cord([(x,y,2.58),(x+(.08 if hind else -.045),y*1.0,2.36),(x+step,y,2.13),(x+step-.045,y,2.10)],[.142,.123,.084,.082],fur,14);e.ball((x+step-.075,y,2.107),(.135,.092,.074),fur,16,8)
e.obj('Bear / walking brown bear')
for i,(x,y,h) in enumerate([(-1.36,.13,.74),(-1.30,.55,.94),(-1.07,.70,.69),(1.24,.01,.78),(1.39,.32,1.03),(1.20,.69,.86)]):
 e=Batch();lean=random.uniform(-.13,.13);base=2.025
 def trunk(t):return Vector((x+lean*t*t,y+.043*sin(t*2),base+h*t))
 e.cord([trunk(j/5) for j in range(6)],[.043,.04,.035,.029,.021,.008],ivory,9)
 for j in range(7):
  t=.13+j*.113;pt=trunk(t);pt.y-=.035*(1-t*.7);e.ball(pt,(.034*(1-t*.5),.007,.011),twig,8,4)
 for j in range(5):
  s=(-1)**j;t=.33+.13*j;a=trunk(t);b=a+Vector((s*.105,.03,.10));c=b+Vector((s*.054,-.02,.13));e.cord([a,b,c],[.015,.011,.0035],ivory,7);e.cord([b,b+Vector((s*.085,.035,.05))],[.009,.003],twig,6)
 e.obj('Birch grove / trunk '+str(i+1))