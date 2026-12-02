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
cream=mat('Limewash',(.91,.84,.66));ink=mat('Tarred timber',(.055,.078,.085));copper=mat('Oxide tile',(.34,.089,.048));water=mat('Canal glaze',(.038,.245,.30),.17);cloth=mat('Cobalt sprig porcelain',(.9,.9,.87),.19);maptex(cloth,'weave.png','Base Color')
for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
ring('Nyhavn / canal',-.32,-.31,1.36,.52,[(1,1.973),(.98,2.019)],water,48,.015)
cube('Nyhavn / quay',(-.49,.23,2.02),(2.30,.51,.1),cream,lid);colors=[(.70,.25,.12),(.83,.55,.12),(.28,.48,.56),(.73,.32,.28),(.62,.73,.53)]
for j,h in enumerate([.53,.68,.57,.65,.49]):
 x=-1.39+j*.433;y=.34;m=mat('Harbor paint '+str(j),colors[j]);w=.419;d=.39;z=2.062
 cube('Nyhavn / facade',(x,y,z+h/2),(w,d,h),m,lid,.005);roof('Nyhavn / pitched roof',x,y,z+h,w+.021,d+.035,.15,copper);cube('Nyhavn / chimney',(x+.075,y+.10,z+h+.106),(.061,.072,.15),m,lid,.004)
 for ix in [-1,0,1]:
  for iy in [0,1,2]:
   xx=x+ix*.119;zz=z+.09+iy*(h-.19)/2;cube('Nyhavn / window surround',(xx,.140,zz),(.078,.015,.103),cream,lid,0);cube('Nyhavn / window glass',(xx,.128,zz),(.052,.013,.076),ink,lid,0)
for i in range(8):cube('Nyhavn / quay bollard',(-1.50+i*.285,-.024,2.08),(.048,.048,.14),ink,lid,.004)
x=1.10;y=.025;ring('Mill / tapered tower',x,y,.33,.32,[(1,1.971),(.96,2.26),(.78,2.32),(.54,2.68)],cream,12,0);ring('Mill / gallery',x,y,.36,.35,[(1,2.27),(1,2.32)],ink,12,0);ring('Mill / onion cap',x,y,.235,.22,[(.9,2.65),(1,2.70),(.89,2.77),(.48,2.84),(.16,2.90)],ink,16,0)
X=x;Y=-.232;Z=2.68;tube('Mill / axle',[(X,Y-.035,Z),(X,y,Z)],[.065,.065],copper)
for j in range(4):
 a=.62+j*math.pi/2;u=math.cos(a);v=math.sin(a)
 def pos(t,q):return (X+u*t-v*q,Y-.01,Z+v*t+u*q)
 tube('Mill / sail spar',[pos(.015,0),pos(.55,0)],[.024,.014],ink);tube('Mill / sail rim',[pos(.23,.093),pos(.545,.093)],[.012,.012],ink)
 for t in [.23,.29,.355,.42,.485,.545]:tube('Mill / lattice rung',[pos(t,0),pos(t,.096)],[.009,.009],cream,sides=6)
