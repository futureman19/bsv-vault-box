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
cloth=mat('Tripolitan floral tile',(.9,.8,.7),.30);maptex(cloth,'weave.png','Base Color')
for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5

sand=mat('Hamada ochre',(.69,.411,.164));cream=mat('Weathered pale marble',(.86,.76,.57));vein=mat('Honey limestone',(.60,.42,.24));pool=mat('Oasis malachite',(.022,.30,.20),.15);leaf=[mat('Date leaf olive',(.16,.29,.062)),mat('Date leaf emerald',(.036,.205,.073))];bark=mat('Palm bark',(.27,.14,.054))
for x,y,rx,ry,h in [(-.58,.07,1.1,.72,.10),(.48,.54,1.12,.44,.25),(-.77,-.72,.85,.25,.13)]:
 levels=[(1,1.972),(.96,2.01),(.69,2.02+h*.35),(.30,2.02+h*.8),(.06,2.02+h)];ring('Dune / swept crest',x,y,rx,ry,levels,sand,48,.043)
ring('Oasis / green water',.94,-.40,.61,.37,[(1,1.974),(.98,2.009)],pool,52,.062)
# Triumphal arch bay in stacked piers with individual wedge voussoirs.
x0=-.66;y0=.15;spring=2.64
for x in [x0-.39,x0+.39]:
 for k in range(4):cube('Ruin / coursed pier',(x,y0,2.11+.15*k),(.23 if k in [0,3] else .20,.32,.148),cream,lid,.005)
for j in range(13):
 a=math.pi*j/13+.001;b=math.pi*(j+1)/13-.001;v=[(x0+r*math.cos(t),y0+dy,spring+r*math.sin(t)) for dy in [-.16,.16] for r,t in [(.282,a),(.49,a),(.49,b),(.282,b)]];mesh('Ruin / arch voussoir',v,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],cream if j%4 else vein)
for x,y,h in [(-1.45,-.42,.59),(-1.08,-.48,.35),(-.69,-.52,.25),(-1.43,.52,.67),(-.08,.50,.45),(.23,.54,.32)]:
 ring('Ruin / column shaft',x,y,.089,.089,[(1.42,1.975),(1.42,2.10),(1.06,2.13),(.84,2.04+h),(.98,2.07+h)],cream,18,0)
 if h>.45:cube('Ruin / column capital',(x,y,2.085+h),(.21,.21,.05),vein,lid,.006)
for k,(x,y,h) in enumerate([(.64,-.13,.83),(1.38,-.29,.66)]):
 tx=x+.065;z=2.0+h;tube('Oasis / leaning trunk',[(x,y,1.975),(x+.02,y+.02,2.30),(tx,y,z)],[.064,.049,.035],bark,sides=12)
 for j in range(11):
  a=j*math.tau/11+k+.12*math.sin(j);vs=[];fs=[];L=.39+.07*math.cos(j*2);dx=math.cos(a);dy=math.sin(a)
  for t in [0,.19,.41,.62,.82,1]:
   w=.005+.047*math.sin(math.pi*t);zz=z+.16*math.sin(math.pi*t)-.12*t;xx=tx+L*dx*t;yy=y+L*dy*t;vs.extend([(xx-dy*w,yy+dx*w,zz),(xx,yy,zz+.018),(xx+dy*w,yy-dx*w,zz)])
  for h1 in range(5):
   for q in range(2):i=h1*3+q;fs.append((i,i+1,i+4,i+3))
  mesh('Oasis / folded frond',vs,fs,leaf[j%2])
