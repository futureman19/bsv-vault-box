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

cloth=mat('Dyed lutindzi-inspired plait',(.5,.23,.12));maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long woven band',(0,sy*1.244,.78),(3.71,.012,1.10),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/1.10+.5
for sx in [-1,1]:
 o=cube('Sash / end woven band',(sx*1.863,0,.78),(.012,2.482,1.10),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/1.10+.5

rock=mat('Fissured umber quartzite',(.30,.184,.112),.88);light=mat('Warm fracture plane',(.44,.28,.16));grass=mat('Highveld olive',(.26,.32,.087));sun=mat('Dry ridge grass',(.41,.40,.14));water=mat('Gorge stream',(.035,.26,.25),.19)
def course(t):return .14*math.sin(4*t+.4)+.15*t
for side in [-1,1]:
 vs=[];fs=[];N=33;W=8
 for j in range(N):
  t=j/(N-1);y=-.98+1.94*t;env=.18+.82*math.sin(math.pi*t)**.7;inner=.17+.13*(1-env);outer=(1.03+.35*math.cos(5*t+side))*env+.28
  for k in range(W):
   u=k/(W-1);x=course(t)+side*(inner+(outer-inner)*u);z=1.97+env*((.48 if side<0 else .62)+.11*math.sin(11*t+side)+.06*math.sin(19*t+u*3))*math.sin(math.pi*u)**.64
   vs.append((x,y,z))
 for j in range(N-1):
  for k in range(W-1):
   a=j*W+k;quad=[a,a+1,a+W+1,a+W];quad=quad if side>0 else quad[::-1];fs.extend([(quad[0],quad[1],quad[2]),(quad[0],quad[2],quad[3])])
 for j in [0,N-1]:
  for k in range(W-1):
   a=j*W+k;b=a+1;i=len(vs);vs.extend([(vs[a][0],vs[a][1],1.955),(vs[b][0],vs[b][1],1.955)]);fs.append((a,b,i+1,i))
 o=mesh('Highveld / folded bank',vs,fs,rock)
 for m in [light,grass,sun]:o.data.materials.append(m)
 for f in o.data.polygons:
  if f.normal.z>.66:f.material_index=2+(math.sin(f.center.y*5+side)+.8*f.center.x>.4)
  elif f.normal.z>.35:f.material_index=1
vs=[]
for j in range(41):
 t=j/40;w=.14*(.35+.65*math.sin(math.pi*t)**.4);vs.extend([(course(t)+q*w,-1.01+2.02*t,1.985) for q in [-1,1]])
mesh('River / serpentine inlay',vs,[(j,j+1,j+3,j+2) for j in range(0,80,2)],water)
pts=[];r=[]
for k in range(19):
 a=k*math.pi/18;pts.append((.07+.73*math.cos(a),.12+.065*math.sin(a*2),2.18+.84*math.sin(a)+.035*math.sin(5*a)));r.append(.144+.025*math.cos(a*6)+.017*math.sin(a*9))
o=tube('Arch / invented stone span',pts,r,rock,sides=9);o.data.materials.append(light)
for f in o.data.polygons:f.use_smooth=False;f.material_index=int(f.normal.z>.55)
