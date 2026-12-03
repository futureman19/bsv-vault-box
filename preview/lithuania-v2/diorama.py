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
cloth=mat('Woven straw fillet',(.9,.8,.7),.30);maptex(cloth,'weave.png','Base Color')
for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5

lake=mat('Galve deep blue',(.026,.175,.30),.17);land=mat('Reed green shore',(.21,.30,.13));brick=mat('Trakai red brick',(.53,.156,.067));tile=mat('Russet roof tile',(.33,.064,.035));trim=mat('Stone foundation',(.49,.394,.303));dark=mat('Deep window reveal',(.042,.029,.022));amber=mat('Baltic amber cabochon',(.90,.331,.031),.16,.12)
ring('Island / lake',0,0,1.65,.96,[(1,1.973),(.98,2.012)],lake,64,.016);ring('Island / shoreline',-.06,.11,1.08,.59,[(1,2.001),(.95,2.085),(.88,2.109)],land,64,.05)
for x,y,w,depth,h in [(-.66,.16,.15,.57,.24),(.60,.14,.15,.58,.24),(-.02,-.135,1.29,.11,.21),(.0,.43,1.30,.11,.22)]:cube('Castle / curtain',(x,y,2.095+h/2),(w,depth,h),brick,lid,.006)
for x,y in [(-.69,-.15),(.62,-.15),(.61,.43)]:
 ring('Castle / corner tower',x,y,.153,.153,[(1.10,2.08),(1.04,2.19),(.94,2.47),(1.07,2.50)],brick,22,0);ring('Castle / conical roof',x,y,.185,.185,[(1,2.49),(.97,2.52),(.025,2.79)],tile,22,0);cube('Castle / tower slit',(x,y-.146,2.38),(.033,.013,.066),dark,lid,.003)
for x,y,w,dep,h in [(-.35,.26,.27,.50,.47),(.26,.31,.31,.43,.44),(-.06,.37,.34,.31,.72)]:
 cube('Castle / palace',(x,y,2.09+h/2),(w,dep,h),brick,lid,.009);roof('Castle / pitched gable',x,y,2.09+h,w+.06,dep+.06,.195,tile)
 for k in [-1,1]:cube('Castle / paired window',(x+w*.22*k,y-dep/2-.003,2.09+h-.103),(.047,.012,.085),dark,lid,.005)
for j in range(13):
 t=j/12;cube('Bridge / timber deck',(-.20+.025*j,-.90+.060*j,2.059),(.21,.056,.038),wood,lid,.003)
 if j%3==0:
  for dx in [-.102,.102]:cube('Bridge / pile',(-.20+.025*j+dx,-.90+.060*j,2.047),(.023,.026,.14),wood,lid,.003)
for sy in [-1,1]:
 for x in [-1.45,-.95,-.49,.49,.95,1.45]:egg('Amber / inset oval',(x,sy*1.248,.78),(.093,.017,.073),amber,None)
