def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o

cream=mat('Carved ivory marble',(.86,.80,.68),.33);teal=mat('Polished teal',(.007,.18,.17),.32);saffron=mat('Marigold',(.88,.32,.018),.46)
for sy in [-1,1]:cube('Case / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),wood,bevel=.012)
for sx in [-1,1]:
 cube('Case / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),wood,bevel=.012,axis='Y')
 for sy in [-1,1]:egg('Foot / turned gold',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)
def lathe(n,x,y,z,profile,m,N=24,flutes=False,jag=None):
 vs=[];fs=[]
 for k,(h,r) in enumerate(profile):
  for j in range(N):
   t=j*math.tau/N;rr=r*(.91 if flutes and j%2 else 1);vs.append((x+rr*math.cos(t),y+rr*math.sin(t),z+h+(jag[j] if jag and k==len(profile)-1 else 0)))
 for i in range(len(profile)-1):
  for j in range(N):a=i*N+j;b=i*N+(j+1)%N;fs.append((a,b,b+N,a+N))
 k=len(vs)-N;fs.extend([tuple(reversed(range(N))),tuple(range(k,k+N))]);o=mesh(n,vs,fs,m)
 for f in o.data.polygons[:-2]:f.use_smooth=not flutes
 return o
rock=mat('Limestone escarpment',(.44,.34,.20),.83);sage=mat('Olive leaves / dusty sage',(.20,.29,.105),.8);shade=mat('Olive leaves / shaded',(.095,.16,.047),.85);trunk=mat('Olive wood',(.21,.12,.066),.85)
N=48;vs=[];fs=[]
for i,(scale,z) in enumerate([(1,1.963),(.99,2.025),(.90,2.13),(.82,2.19)]):
 for j in range(N):
  t=j*math.tau/N;w=1+.035*math.sin(5*t)+.026*math.sin(13*t);vs.append((1.70*scale*w*math.copysign(abs(math.cos(t))**.64,math.cos(t)),.94*scale*w*math.copysign(abs(math.sin(t))**.64,math.sin(t)),z+(.014*math.sin(9*t+i) if i in [1,2] else 0)))
for i in range(3):
 for j in range(N):a=i*N+j;b=i*N+(j+1)%N;fs.append((a,b,b+N,a+N))
fs+=[tuple(range(3*N,4*N)),tuple(reversed(range(N)))];mesh('Hill / weathered limestone terrace',vs,fs,rock)
x=.24;y=.12
for i in range(3):cube('Temple / stylobate step',(x,y,2.20+i*.034),(2.06-i*.075,1.01-i*.055,.045),cream,lid,.004)
z=2.287
# Roofless ruin: no pitched roof, pediments or cornice. Six shafts on the long flanks are snapped
# at 30-60% of the 0.474 profile with a flat, slightly irregular top; every shaft under an architrave stands.
shaft=[(0,.039),(.12,.0385),(.43,.031),(.445,.033),(.46,.046),(.474,.047)]
broken={(3,0):.42,(7,0):.33,(12,0):.55,(5,7):.38,(10,7):.58,(14,7):.47}
for i in range(17):
 for j in range(8):
  if i not in (0,16) and j not in (0,7):continue
  profile=shaft;jag=None
  if (i,j) in broken:
   h=shaft[-1][0]*broken[(i,j)];r=shaft[1][1]+(h-shaft[1][0])/(shaft[2][0]-shaft[1][0])*(shaft[2][1]-shaft[1][1]);profile=shaft[:2]+[(h,r)]
   rng=random.Random(83+i*8+j);jag=[rng.uniform(-.008,.008) for _ in range(24)]
  lathe('Temple / fluted Doric shaft',x+(i-8)*.109,y+(j-3.5)*.108,z,profile,cream,24,True,jag)
# Architrave survives only across the two eight-column end colonnades.
for sx in [-1,1]:cube('Temple / architrave',(x+sx*8*.109,y,z+.50),(.104,.92,.070),cream,lid,.006,'Y')
# Olive shifted left/back (-.07,+.05) so the canopy clears the colonnade.
root=(-1.19,-.24,2.177);fork=(-1.23,-.23,2.45);tube('Olive / twisted bole',[root,(-1.16,-.24,2.30),fork],[.084,.059,.048],trunk)
for j in range(9):
 t=math.tau*j/9;tip=(-1.21+.235*math.cos(t),-.23+.18*math.sin(t),2.64+.08*math.sin(3*t));tube('Olive / bough',[fork,(-1.23+.11*math.cos(t),-.23+.09*math.sin(t),2.49),tip],[.03,.023,.009],trunk);egg('Olive / foliage cluster',tip,(.145,.114,.10),sage if j%3 else shade)
