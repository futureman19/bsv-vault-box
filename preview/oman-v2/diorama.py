def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o

for sy in [-1,1]:cube('Case / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),wood,bevel=.012)
for sx in [-1,1]:
 cube('Case / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),wood,bevel=.012,axis='Y')
 for sy in [-1,1]:egg('Foot / turned gold',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)

def ring(n,cx,cy,rx,ry,levels,m,N=56,irreg=.03):
 vs=[];fs=[]
 for scale,z in levels:
  for j in range(N):
   t=math.tau*j/N;w=1+irreg*(math.sin(3*t+.4)+.55*math.cos(7*t));vs.append((cx+rx*w*scale*math.cos(t),cy+ry*w*scale*math.sin(t),z))
 for k in range(len(levels)-1):
  for j in range(N):a=k*N+j;b=k*N+(j+1)%N;fs.append((a,b,b+N,a+N))
 fs.extend([tuple(reversed(range(N))),tuple(range(len(vs)-N,len(vs)))]);return mesh(n,vs,fs,m)
def roof(n,x,y,z,w,d,h,m):
 v=[(x+a*w,y+b*d,z+c*h) for b in [-.5,.5] for a,c in [(-.5,0),(.5,0),(0,1)]];return mesh(n,v,[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],m)
cloth=mat('Craft inlay',(.8,.6,.4),.47);maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5


from math import sin,cos,pi,exp,sqrt
Z=1.975
def ground(n,fn,m):
 N,L=72,14;vs=[(0,0,fn(0,0))];fs=[]
 for k in range(1,L+1):
  for j in range(N):
   a=j*math.tau/N; u=cos(a);v=sin(a);w=1+.016*sin(7*a)+.012*cos(11*a);x=1.72*math.copysign(abs(u)**.68,u)*k/L*w;y=1.05*math.copysign(abs(v)**.68,v)*k/L*w;vs.append((x,y,fn(x,y)))
 for j in range(N):fs.append((0,1+j,1+(j+1)%N))
 for k in range(L-1):
  for j in range(N):
   a=1+k*N+j;b=1+k*N+(j+1)%N;fs.append((a,a+N,b+N,b))
 for j in range(N):
  x,y,_=vs[-N] if False else vs[1+(L-1)*N+j];vs.append((x,y,Z-.002))
 for j in range(N):
  a=1+(L-1)*N+j;b=1+(L-1)*N+(j+1)%N;fs.append((a,a+N,b+N,b))
 fs.append(tuple(reversed(range(len(vs)-N,len(vs)))));o=mesh(n,vs,fs,m);return o
silver=mat('Hammered silver',(.77,.80,.82),.25,.86)
def tree(n,x,y,z,scale,baobab=False):
 bark=mat(n+' bark',(.26,.155,.079));leaf=[mat(n+' leaves '+str(i),c) for i,c in enumerate([(.11,.22,.052),(.18,.29,.063),(.23,.32,.085)])];S=scale
 def pt(a,b,c):return (x+a*S,y+b*S,z+c*S)
 def limb(ps,rs):tube(n+' / limb',[pt(*v) for v in ps],[v*S for v in rs],bark,sides=11)
 limb([(0,0,-.025),(-.035,.01,.15),(.015,.005,.42),(.03,0,.60)],[.22 if baobab else .105,.17 if baobab else .079,.121 if baobab else .057,.073 if baobab else .033]);
 for j in range(7):
  a=.91*j;r=.26+.034*cos(3*j);h=.76+.075*sin(j*2.3);mid=(r*.54*cos(a),r*.54*sin(a),.56+.09*sin(j));end=(r*cos(a),r*sin(a),h);limb([(.018,0,.42),mid,end],[.075,.048,.024]);
  for t in [-1,1]:
   px=end[0]+.11*cos(a+t*.82);py=end[1]+.11*sin(a+t*.82);ph=h+.097+.038*cos(j+t);limb([end,(px,py,ph)],[.027,.009]);egg(n+' / foliage',pt(px,py,ph),(.126*S,.107*S,(.064 if baobab else .08)*S),leaf[(j+t)%3])

limestone=mat('Wadi limestone',(.61,.43,.29));pale=mat('Limestone ledges',(.81,.66,.45));wadi=mat('Canyon floor',(.44,.33,.21));water=mat('Coastal enamel',(.052,.31,.34),.25);hull=mat('Dhow teak',(.235,.089,.034));sail=mat('Unbleached sail',(.94,.83,.59));
def H(x,y):return 2.010+.013*(1+sin(5*x+2*y))
ground('Shams / valley',H,wadi)
for i,(cx,cy,rx,ry,h) in enumerate([(-.77,.45,.81,.42,.52),(-.94,-.30,.60,.27,.34),(.20,.74,.57,.21,.29)]):
 for j,(a,b,z0,z1) in enumerate([(1,.92,0,.22),(.92,.81,.22,.28),(.81,.76,.28,.55),(.76,.69,.55,.62),(.69,.54,.62,.88),(.54,.47,.88,1)]):
  ring('Shams / incised cliff',cx+.045*z0,cy,rx,ry,[(a,2.025+h*z0),(b,2.025+h*z1)],pale if j%2 else limestone,27,.14)
tree('Frankincense',.93,.48,H(.93,.48),.73)
x,y=.50,-.45;ring('Dhow / estuary',x,y,.87,.34,[(1,2.025),(.97,2.055)],water,55,.05)
vs=[];fs=[]
for j in range(13):
 t=j/12;xx=x+(t-.5)*1.14;w=.015+.139*sin(pi*t)**.76;h=2.214+.137*abs(2*t-1)**2
 for yw,zz in [(-w,h),(-w*.6,h-.107),(0,h-.17),(w*.6,h-.107),(w,h)]:vs.append((xx,y+yw,zz))
for j in range(12):
 for k in range(5):fs.append((5*j+k,5*(j+1)+k,5*(j+1)+(k+1)%5,5*j+(k+1)%5))
fs.extend([(4,3,2,1,0),(60,61,62,63,64)]);mesh('Dhow / sheer hull',vs,fs,hull)
tube('Dhow / mast',[(x-.07,y,2.20),(x-.09,y,2.90)],[.022,.014],hull);tube('Dhow / sloping yard',[(x-.50,y,2.57),(x+.29,y,2.96)],[.012,.009],hull)
mesh('Dhow / lateen sail',[(x-.48,y,2.575),(x+.27,y,2.94),(x+.1,y,2.32),(x-.02,y-.085,2.607)],[(0,1,3),(1,2,3),(2,0,3)],sail)
for sy in (-1,1):
 for x in [-1.42,-.71,.71,1.42]:
  for k in range(2):
   pts=[(x+.18*cos(t*.095),sy*1.254,.77+.145*sin(t*.095)+.030*k) for t in range(-21,20)];tube('Silver / curved inlay',pts,[.012]*len(pts),silver,None,7)
