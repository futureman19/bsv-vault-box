def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o

cream=mat('Carved ivory marble',(.86,.80,.68),.33);teal=mat('Polished teal',(.007,.18,.17),.32);clay=mat('Fired terracotta',(.49,.11,.041),.63);saffron=mat('Marigold',(.88,.32,.018),.46)
for sy in [-1,1]:cube('Case / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),wood,bevel=.012)
for sx in [-1,1]:
 cube('Case / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),wood,bevel=.012,axis='Y')
 for sy in [-1,1]:egg('Foot / turned gold',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)
def lathe(n,x,y,z,profile,m,N=24,flutes=False):
 vs=[];fs=[]
 for h,r in profile:
  for j in range(N):
   t=j*math.tau/N;rr=r*(.91 if flutes and j%2 else 1);vs.append((x+rr*math.cos(t),y+rr*math.sin(t),z+h))
 for i in range(len(profile)-1):
  for j in range(N):a=i*N+j;b=i*N+(j+1)%N;fs.append((a,b,b+N,a+N))
 k=len(vs)-N;fs.extend([tuple(reversed(range(N))),tuple(range(k,k+N))]);o=mesh(n,vs,fs,m)
 for f in o.data.polygons[:-2]:f.use_smooth=not flutes
 return o
plum=mat('Shadow / portal stone',(.065,.031,.052),.55);pink=mat('Lotus / rose quartz',(.82,.29,.25),.42)
cube('Garden / teal stone court',(0,0,1.991),(3.28,1.95,.046),teal,lid,.03);cube('Taj / marble plinth',(0,.13,2.041),(2.51,1.37,.068),cream,lid,.014)
Y=.18;cube('Taj / mausoleum block',(0,Y,2.32),(1.02,.73,.50),cream,lid,.06)
# Dark stone inset profiles suggest iwans without pretending to pierce the core.
for face in range(4):
 for side in [-1,0,1]:
  w=.16 if side==0 else .083;h=.35 if side==0 else .22;u=side*(.34 if face<2 else .24);base=2.077;v=[]
  for dx,dz in [(-1,0),(1,0),(1,.60),(.91,.77),(.66,.87),(0,1),(-.66,.87),(-.91,.77),(-1,.60)]:
   a=u+dx*w;b=base+h*dz;v.append((a,Y+(-.366 if face==0 else .366),b) if face<2 else ((-.511 if face==2 else .511),Y+a,b))
  mesh('Taj / pointed portal inlay',v,[tuple(range(len(v)))],plum)
  tube('Taj / stone arch edging',v[1:]+v[:1],[.011]*len(v),teal,sides=6)
prof=[(0,.70),(.09,.73),(.16,.75),(.24,.88),(.38,1),(.51,1.02),(.65,.92),(.79,.72),(.94,.42),(1.05,.17),(1.13,.047)]
def onion(n,x,y,z,r,h):lathe(n,x,y,z,[(a*h,b*r) for a,b in prof],cream);lathe('Taj / gilded finial',x,y,z+1.12*h,[(0,.038*r),(.12*h,.053*r),(.24*h,.012*r)],gold,12)
onion('Taj / great onion dome',0,Y,2.561,.296,.43)
for sx in [-1,1]:
 for sy in [-1,1]:
  onion('Taj / roof pavilion',sx*.38,Y+sy*.244,2.56,.099,.128);x=sx*1.12;y=.13+sy*.54
  lathe('Taj / corner minaret',x,y,2.073,[(0,.077),(.04,.078),(.055,.065),(.26,.054),(.268,.071),(.286,.069),(.294,.052),(.48,.042),(.49,.06),(.51,.06),(.52,.041),(.63,.036),(.64,.056),(.66,.055),(.672,.04)],cream);onion('Taj / minaret canopy',x,y,2.739,.050,.061)
# Front lotus is made of pointed, cupped petals, not flattened ellipsoids.
for xx in [-.77,0,.77]:
 yy=-.74;size=1 if xx==0 else .62
 for layer in [0,1]:
  for j in range(9):
   t=math.tau*(j+.5*layer)/9;v=[]
   for rad,off,h in [(.018,0,.015),(.12,-.052,.042),(.13,0,.075),(.215,0,.093),(.12,.052,.042)]:
    rad*=size*(1-.35*layer);off*=size;v.append((xx+rad*math.cos(t)-off*math.sin(t),yy+rad*math.sin(t)+off*math.cos(t),2.01+size*(h+layer*.033)))
   mesh('Lotus / carved petal',v,[(0,1,2),(1,3,2),(2,3,4),(0,2,4)],pink if not layer else cream)
 egg('Lotus / marigold heart',(xx,yy,2.055+.015*size),(.049*size,.049*size,.04*size),saffron)
