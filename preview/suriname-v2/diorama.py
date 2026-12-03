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
cloth=mat('Cedar interlock',(.8,.6,.4),.35);maptex(cloth,'weave.png','Base Color')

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

ced=mat('Oiled cedar',(.48,.238,.087));och=mat('Ochre painted siding',(.81,.55,.20));trim=mat('Cool grey trim',(.24,.32,.33));dark=mat('Deep louvre',(.033,.064,.060));metal=mat('Patinated spires',(.12,.25,.24),.38,.33);cream=mat('Cream fascia',(.88,.77,.51));moss=mat('Forest moss',(.08,.21,.074));x=-.54;y=-.06
land('Cathedral / plinth',x,y,.88,.80,z0,.048,ced);cube('Cathedral / long nave',(x,y,2.273),(1.13,1.08,.45),och,lid);roof('Cathedral / nave pitched roof',x,y,2.49,1.21,1.19,.30,trim)
for side in [-1,1]:
 a=x+.49*side;b=-.52
 cube('Cathedral / square tower',(a,b,2.39),(.31,.32,.74),och,lid)
 for zz in [2.19,2.49,2.69,2.77]:cube('Cathedral / projecting cornice',(a,b,zz),(.345,.36,.026),cream,lid,.003)
 for dx in [-.115,.115]:cube('Cathedral / upright batten',(a+dx,b-.164,2.42),(.021,.013,.49),trim,lid,.002)
 for dx in [-.046,.046]:
  cube('Cathedral / belfry louvre',(a+dx,b-.167,2.62),(.065,.016,.12),dark,lid,.005)
  for zz in [2.588,2.621,2.654]:cube('Cathedral / louvre blade',(a+dx,b-.178,zz),(.061,.013,.009),ced,lid,.001)
 ring('Cathedral / spire',a,b,.242,.242,[(1,2.77),(.72,2.82),(.36,2.98),(.044,3.10)],metal,4,0)
for dx in [-.21,0,.21]:
 cube('Cathedral / nave portal',(x+dx,-.609,2.20),(.143,.023,.29),dark,lid,.025);roof('Cathedral / portal hood',x+dx,-.631,2.341,.184,.073,.087,cream)
for zz in [2.42,2.46,2.50]:cube('Cathedral / facade sill',(x,-.621,zz),(.64,.028,.014),ced,lid,.002)
for side in [-1,1]:
 for j in range(5):cube('Cathedral / clerestory window',(x+side*.569,-.27+j*.172,2.36),(.019,.083,.17),dark,lid,.011)
land('Forest / hummock',.98,.16,.72,.72,z0,.08,moss)
for i,(a,b,h,r) in enumerate([(.45,.50,.36,.20),(.76,.62,.71,.23),(1.06,.63,.60,.24),(1.32,.37,.57,.21),(1.46,.08,.41,.23),(.89,.19,.49,.21),(1.09,-.23,.38,.22),(.70,-.16,.29,.16)]):tree(a,b,2.04,h,r,i)
