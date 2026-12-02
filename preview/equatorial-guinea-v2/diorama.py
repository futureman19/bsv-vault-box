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
cloth=mat('Woven fibre',(.46,.29,.11));maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long woven band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end woven band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5

sea=mat('Bioko / Atlantic shallows',(.028,.285,.30),.23);sand=mat('Warm volcanic beach',(.42,.29,.15));green=[mat('Forest '+str(i),c,.85) for i,c in enumerate([(.034,.118,.067),(.068,.218,.092),(.115,.284,.107),(.19,.32,.14)])];scute=mat('Carapace / olive enamel',(.205,.24,.077),.34);skin=mat('Flippers / sea sage',(.18,.27,.14));ink=mat('Turtle eyes',(.016,.019,.014));plate=mat('Scute highlights',(.39,.34,.13));
ring('Bioko / ocean',0,0,1.65,.96,[(1,1.968),(.99,2.016)],sea,irreg=.035)
ring('Bioko / beach',-.45,.18,1.12,.64,[(1,2.004),(.92,2.06)],sand,irreg=.055)
vs=[];fs=[];N=52;L=14
for k in range(L):
 v=1-k/L
 for j in range(N):
  t=math.tau*j/N;w=1+.058*math.cos(t*3)+.042*math.sin(5*t);x=-.53+.19*(1-v)+1.04*v*w*math.cos(t);y=.19+.07*(1-v)+.60*v*w*math.sin(t);z=2.037+.92*(1-v)**1.48+.054*math.sin(5*t+1.4*v)*math.sin(v*math.pi)+.035*math.cos(9*t)*math.sin(v*math.pi);vs.append((x,y,z))
  if k:a=(k-1)*N+j;b=(k-1)*N+(j+1)%N;fs.append((a,b,b+N,a+N))
vs.append((-.34,.26,2.965));fs.extend([((L-1)*N+j,(L-1)*N+(j+1)%N,len(vs)-1) for j in range(N)]);o=mesh('Basile / volcanic massif',vs,fs,green[0]);[o.data.materials.append(m) for m in green[1:]]
for f in o.data.polygons:
 c=f.center;f.material_index=min(3,max(0,int((c.z-2.02)*3.6+.57*math.sin(8*c.x+5*c.y))));f.use_smooth=True
for j in range(44):
 k=random.randint(1,7);x,y,z=vs[k*N+random.randrange(N)];rad=random.uniform(.065,.12);egg('Basile / canopy', (x,y,z), (rad,rad*.87,rad*.75),green[random.randrange(1,4)])
for cx,cy,size,angle in [(.62,-.43,1,-.49),(1.05,.21,.74,.25)]:
 def part(n,x,y,z,s,m,yaw=0):
  c=math.cos(angle);h=math.sin(angle);o=egg('Turtle / '+n,(cx+size*(c*x-h*y),cy+size*(h*x+c*y),2.016+size*z),tuple(size*v for v in s),m);o.rotation_euler.z=angle+yaw;return o
 part('carapace',0,0,.064,(.257,.174,.106),scute);part('head',.254,0,.075,(.097,.074,.065),skin)
 for q in [-1,1]:
  part('eye',.295,q*.053,.104,(.014,.011,.013),ink);part('front flipper',.105,q*.183,.025,(.077,.175,.031),skin,q*.55);part('hind flipper',-.166,q*.131,.019,(.086,.087,.027),skin,-q*.35)
 for a,b in [(0,0),(-.105,0),(.105,0),(-.051,.082),(.051,.082),(-.051,-.082),(.051,-.082)]:part('scute',a,b,.064+.101*math.sqrt(1-(a/.257)**2-(b/.174)**2),(.058,.046,.012),plate)
