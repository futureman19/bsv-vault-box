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
cloth=mat('Basket plait',(.8,.6,.4),.35);maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5


z0=1.976
def land(n,x,y,a,b,z,h,m):return ring(n,x,y,a,b,[(.96,z),(1,z+.012),(.94,z+h)],m,48,.05)
leaf=[mat('Canopy / '+str(i),c,.81) for i,c in enumerate([(.045,.18,.071),(.09,.28,.095),(.17,.34,.09),(.028,.12,.06)])];bark=mat('Trunk',(.14,.066,.023),.8)
def tree(x,y,z,h,r,i):
 tube('Forest / branching trunk',[(x+.022,y,z),(x,y,z+h*.65),(x+.04,y,z+h*.9)],[r*.25,r*.14,r*.08],bark,sides=7)
 for j in range(3):
  a=j*2.17+i;dx=r*.45*math.cos(a);dy=r*.47*math.sin(a);egg('Forest / crown',(x+dx,y+dy,z+h*(.86+.07*j)),(r*(.72+.07*j),r*.78,r*(.52+.06*j)),leaf[(i+j//2)%4])

sand=mat('Ivory reef sand',(.78,.65,.42));water=mat('Deep teal lagoon',(.012,.30,.33),.19);reef=mat('Reef shallows',(.077,.55,.49),.27);rock=mat('Scoria',(.098,.086,.076));fern=mat('Volcanic scrub',(.104,.266,.105));plume=mat('Midnight plumage',(.014,.021,.026),.45);bib=mat('Cream breast',(.84,.81,.70));red=mat('Gular accent',(.42,.043,.022));shell=mat('Polished shell ivory',(.91,.85,.70),.3)
land('Lagoon / reef shelf',0,.02,1.62,.89,z0,.037,sand);land('Lagoon / turquoise shallows',.06,.03,1.48,.81,2.012,.025,reef);land('Lagoon / deep water',.09,.05,1.37,.70,2.036,.013,water)
# Irregular layered cone narrows to a raised rim and depressed caldera.
x,y=-.61,.09
ring('Volcano / apron',x,y,.78,.55,[(1,2.038),(.91,2.12),(.61,2.27),(.51,2.33)],fern,43,.09)
ring('Volcano / crater',x,y,.78,.55,[(.53,2.30),(.40,2.43),(.31,2.58),(.21,2.62),(.14,2.49)],rock,43,.09)
for i in range(11):
 a=i*.49+.3;rx=.65*math.cos(a);ry=.43*math.sin(a);egg('Coast / brush',(x+rx,y+ry,2.14),(.09,.09,.073),leaf[i%4])
for i in range(5):
 x=.36+i*.21;y=.46-.11*math.sin(i*.65);land('Coast / reef cay',x,y,.19,.093,2.038,.038,sand);egg('Coast / mangrove',(x,y,2.106),(.12,.064,.075),leaf[i%4])
# Slim wave-shaped brass support for a fully modeled airborne silhouette.
x,y,z=.60,-.16,2.54
tube('Frigatebird / brass flight stand',[(.86,-.08,2.046),(.76,-.10,2.17),(.71,-.12,2.38),(x,y,z)],[.024,.018,.013,.012],gold)
egg('Frigatebird / body',(x,y,z),(.089,.258,.084),plume);egg('Frigatebird / breast',(x,y-.12,z-.024),(.074,.126,.059),bib);egg('Frigatebird / throat',(x,y-.21,z+.016),(.056,.076,.053),red);egg('Frigatebird / head',(x,y-.254,z+.068),(.060,.092,.063),plume);tube('Frigatebird / hooked bill',[(x,y-.312,z+.075),(x,y-.425,z+.074),(x,y-.442,z+.045)],[.029,.014,.006],shell,sides=7)
for sign in [-1,1]:
 def blade(n,pts):
  # Fore edge and sweeping trailing edge form a thin solid airfoil.
  vs=[];fs=[]
  for dx,dy,dz,w in pts:vs.extend([(x+sign*dx,y+dy-w*.47,z+dz),(x+sign*dx,y+dy,z+dz+.019),(x+sign*dx,y+dy+w*.53,z+dz),(x+sign*dx,y+dy,z+dz-.009)])
  for k in range(len(pts)-1):
   for j in range(4):a=4*k+j;b=4*k+(j+1)%4;fs.append((a,b,b+4,a+4))
  fs.extend([(0,3,2,1),tuple(range(len(vs)-4,len(vs)))]);return mesh(n,vs,fs,plume)
 blade('Frigatebird / sickle wing',[(.045,-.02,.015,.19),(.23,-.074,.102,.23),(.42,-.16,.175,.165),(.60,-.068,.154,.096),(.81,.087,.109,.015)])
 blade('Frigatebird / forked tail',[(.015,.145,.005,.101),(.062,.26,.004,.091),(.174,.48,.032,.014)])
for sign in [-1,1]:
 pts=[(sign*(.26+.061*j),-1.26,.82-.10*math.sin(j*math.pi/23)) for j in range(24)];tube('Shell string / dark fibre',pts,[.014]*24,plume,None,7)
 for j,(a,b,c) in enumerate(pts):
  bpy.ops.mesh.primitive_torus_add(major_segments=12,minor_segments=5,major_radius=.022,minor_radius=.011,location=(a,b-.010,c),rotation=(0,math.pi/2-.34,0));o=bpy.context.object;o.name='Shell string / pierced bead';o.data.materials.append(shell if j%5!=0 else red)
