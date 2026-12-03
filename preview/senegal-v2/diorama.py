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

sand=mat('Warm saltbank',(.74,.56,.32));salt=mat('Salt crust',(.92,.83,.72));pink=mat('Retba rose enamel',(.83,.235,.34),.21); ripple=mat('Pale rose shallows',(.96,.42,.43),.26);ochre=mat('Goree ochre limewash',(.59,.194,.101));lime=mat('Weathered pale surround',(.81,.58,.35))
def H(x,y):return 2.014+.016*(1+sin(2*x+3*y))
ground('Retba / littoral',H,sand);x,y=.13,-.32
ring('Retba / saltbank',x,y,1.37,.60,[(1,2.012),(.985,2.069)],salt,72,.043);ring('Retba / pink water',x,y,1.32,.55,[(1,2.061),(.99,2.075)],pink,72,.043)
for i in range(7):
 xx=x-.56+i*.19;yy=y+.19*sin(i*2);pts=[(xx+t*.022,yy+.011*cos(t*.4),2.079) for t in range(7)];tube('Retba / light on water',pts,[.003,.006,.008,.008,.007,.004,.002],ripple,sides=6)
tree('Baobab',-.97,.40,H(-.97,.40),1.16,True)
x,y=.89,.49;z=H(x,y)-.04
for sg in [-1,1]:
 cube('Goree / wall pier',(x+sg*.291,y,z+.35),(.24,.23,.75),ochre,lid,.022);cube('Goree / reveal',(x+sg*.170,y-.095,z+.32),(.068,.09,.67),lime,lid,.009)
cube('Goree / lintel',(x,y,z+.676),(.79,.23,.13),ochre,lid,.017);cube('Goree / lintel edging',(x,y-.096,z+.626),(.38,.089,.062),lime,lid,.009);cube('Goree / threshold',(x,y,z+.049),(.39,.32,.086),lime,lid,.01)
for j in range(6):cube('Goree / worn coping',(x-.334+j*.134,y,z+.751),(.133,.25,.045),lime,lid,.008)
