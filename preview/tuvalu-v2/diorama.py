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
cloth=mat('Pandanus and shell band',(.8,.6,.4),.35);maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5

sea=mat('Lagoon blue',(.018,.36,.43),.21);surf=mat('Reef shelf',(.10,.64,.59),.32);sand=mat('Coral sand',(.9,.74,.46));trunk=mat('Coconut bark',(.27,.13,.055));leaf=[mat('Palm leaf deep',(.035,.19,.065)),mat('Palm leaf sun',(.12,.34,.083))];hull=mat('Canoe timber',(.28,.085,.028));shell=mat('Shell nacre',(.89,.85,.72),.2,.18);z=2.013
ring('Atoll / reef shelf',0,0,1.58,.91,[(1,1.975),(1,z)],surf,80,.032);ring('Atoll / lagoon',0,0,1.44,.80,[(1,z-.002),(1,z+.008)],sea,80,.032)
# Tapering curved islets follow the lagoon rim with a navigable gap.
for start,end in [(-.48,3.30),(3.53,4.44),(4.69,5.47)]:
 vs=[];fs=[];N=42
 for j in range(N):
  q=j/(N-1);a=start+(end-start)*q;w=.028+.185*math.sin(math.pi*q)**.6*(1+.19*math.cos(a*8));
  for s,h in [(-1,.001),(-.58,.038),(0,.075),(.68,.047),(1,.001)]:vs.append(((1.35+s*w)*math.cos(a),(.72+s*w)*math.sin(a),z+h*min(1,w/.12)))
 for j in range(N-1):
  for k in range(4):i=5*j+k;fs.append((i,i+1,i+6,i+5))
 mesh('Atoll / sandbank',vs,fs,sand)
for i,a in enumerate([.26,1.05,2.98]):
 x=1.35*math.cos(a);y=.72*math.sin(a);dx=[-.12,.15,.12][i];h=[.68,.91,.76][i];top=z+.07+h;tube('Palm / curved trunk',[(x+dx*t*t,y+.04*t,z+.042+h*t) for t in [0,.25,.55,.8,1]],[.065,.052,.046,.038,.033],trunk);X=x+dx;Y=y+.04
 for k in range(9):
  ang=k*math.tau/9+i;L=.38+.08*math.cos(2*k);vs=[];fs=[]
  for j in range(13):
   t=j/12;r=L*t;w=.004+.078*math.sin(math.pi*t)**.75*(.73 if j%2 else 1);H=top+.115*math.sin(t*math.pi)-.16*t*t
   for s in [-1,0,1]:vs.append((X+r*math.cos(ang)-s*w*math.sin(ang),Y+r*math.sin(ang)+s*w*math.cos(ang),H-abs(s)*w*.42))
  for j in range(12):
   for k2 in [0,1]:k0=j*3+k2;fs.append((k0,k0+3,k0+4,k0+1))
  mesh('Palm / folded frond',vs,fs,leaf[k%2]);
 for j in range(3):egg('Palm / coconut',(X+.041*math.cos(j*2.1),Y+.041*math.sin(j*2.1),top-.049),(.043,.043,.052),trunk)
# V section with true open cockpit, upswept ends, two yokes and slim float.
vs=[];fs=[]
for j in range(23):
 t=j/11-1;w=.009+.135*(1-abs(t)**1.7);h=z+.14+.11*t**4
 for f,dz in [(-1,0),(-.5,-.079),(0,-.12),(.5,-.079),(1,0),(.79,.002),(0,-.072),(-.79,.002)]:vs.append((.78*t,-.15+f*w,h+dz))
for j in range(22):
 for k in range(8):a=j*8+k;b=j*8+(k+1)%8;fs.append((a,b,b+8,a+8))
fs.extend([tuple(range(7,-1,-1)),tuple(range(176,184))]);mesh('Canoe / dugout hull',vs,fs,hull)
tube('Canoe / outrigger float',[(-.62,-.48,z+.09),(-.43,-.49,z+.05),(.41,-.49,z+.05),(.64,-.48,z+.095)],[.012,.038,.038,.012],trunk)
for x in [-.33,.32]:tube('Canoe / crossbeam',[(x,-.49,z+.071),(x,-.31,z+.147),(x,-.054,z+.151)],[.021,.022,.02],trunk)
for sy in [-1,1]:
 for s in [-1,1]:
  for j in range(5):egg('Shell / nacre inlay',(s*(.43+j*.28),1.251*sy,.78),(.072,.013,.036),shell,None,.42*s)
