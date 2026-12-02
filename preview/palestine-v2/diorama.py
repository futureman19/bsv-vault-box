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
soil=mat('Sun-warmed limestone',(.48,.35,.19));earth=mat('Olive pasture',(.25,.28,.105));bark=mat('Twisted heartwood',(.165,.091,.045));sage=mat('Silver olive tips',(.31,.39,.19));deep=mat('Dark olive leaves',(.12,.22,.072));stone=mat('Chalk joints',(.60,.48,.31));
for k,(cx,cy,rx,ry) in enumerate([(0,0,1.65,.95),(.18,.09,1.32,.72),(.34,.16,.93,.48)]):
 z=1.969+.103*k;ring('Terrace / retaining wall',cx,cy,rx,ry,[(1,z),(.99,z+.094)],soil);ring('Terrace / grass ledge',cx,cy,rx,ry,[(.995,z+.086),(.97,z+.112)],earth)
 # Individual limestones along the sunward retaining wall, with unequal joints.
 for j in range(12):
  t=math.pi+(j+.5)*math.pi/12;w=1+.03*(math.sin(3*t+.4)+.55*math.cos(7*t));o=egg('Terrace / irregular block',(cx+rx*w*math.cos(t),cy+ry*w*math.sin(t),z+.049),(.106,.045,.041),stone);o.rotation_euler.z=math.atan2(ry*math.cos(t),-rx*math.sin(t))
root=(.32,.15,2.274);fork=(.25,.15,2.61);tube('Olive / ancient bole',[root,(.39,.14,2.43),fork],[.155,.11,.083],bark,sides=13)
for i in range(7):
 t=i*math.tau/7;tip=(.26+.60*math.cos(t),.15+.36*math.sin(t),2.84+.08*math.sin(2*t));mid=(.25+.26*math.cos(t),.15+.18*math.sin(t),2.66);tube('Olive / spreading limb',[fork,mid,tip],[.082,.052,.018],bark)
 for j in range(4):
  a=t+j*1.57;q=(tip[0]+.19*math.cos(a),tip[1]+.15*math.sin(a),tip[2]+.08*math.sin(a)+.035);tube('Olive / twig',[tip,q],[.018,.007],bark,sides=6);vs=[];fs=[]
  for l in range(28):
   angle=random.uniform(0,math.tau);rr=random.random()**.5;x=q[0]+.225*rr*math.cos(angle);y=q[1]+.15*rr*math.sin(angle);z=q[2]+.116*(1-rr)+random.uniform(-.055,.055);a=random.uniform(0,math.tau);dx=.084*math.cos(a);dy=.084*math.sin(a);u=len(vs);vs.extend([(x-dx,y-dy,z-.025),(x-dy*.29,y+dx*.29,z),(x+dx,y+dy,z+.03),(x+dy*.29,y-dx*.29,z),(x,y,z+.017)]);fs.extend([(u+s,u+(s+1)%4,u+4) for s in range(4)])
  mesh('Olive / lance leaf spray',vs,fs,sage if (i+j)%3 else deep)
