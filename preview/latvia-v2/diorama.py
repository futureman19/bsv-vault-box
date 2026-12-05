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
cloth=mat('Lielvarde-inspired belt',(.8,.6,.4),.35);maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5

brick=mat('Oxide brick',(.49,.105,.045));bone=mat('Carved ivory limestone',(.87,.73,.54));night=mat('Baltic midnight glazing',(.036,.093,.118),.25);tile=mat('Oxidized copper roof',(.071,.19,.16));amber=mat('Honey amber cabochons',(.87,.27,.028),.18,.22);white=mat('Ivory plumage',(.91,.86,.71));black=mat('Black primaries',(.019,.023,.024));red=mat('Vermilion',(.56,.064,.028));z=1.977
for j,(x,y,w,d,h) in enumerate([(-.36,.04,.94,.77,.61),(-1.17,.20,.60,.61,.48)]):
 face=y-d/2;cube('Blackheads / brick hall',(x,y,z+h/2),(w,d,h),brick,lid,.009);roof('Blackheads / steep roof',x,y,z+h,w+.018,d,.46 if not j else .34,tile)
 for k in range(5):
  ww=w*(1-k*.184);hh=.097 if not j else .072;zz=z+h+k*hh;cube('Blackheads / gable step',(x,face-.016,zz+hh/2),(ww,.085,hh+.002),brick,lid,.002);cube('Blackheads / stone coping',(x,face-.021,zz+hh),(ww+.025,.10,.023),bone,lid,.002)
  for sg in (-1,1):egg('Blackheads / gable bead',(x+sg*(ww*.48),face-.02,zz+hh+.021),(.021,.021,.033),bone)
 for f in (.12,.54,.95):cube('Blackheads / sill',(x,face-.009,z+h*f),(w+.022,.034,.027),bone,lid,.003)
 for f in [.30,.745]:
  for xx in [-.32,-.105,.105,.32]:
   xx=x+w*xx;zz=z+h*f;cube('Blackheads / architrave',(xx,face-.021,zz),(w*.141,.038,h*.32),bone,lid,.012);cube('Blackheads / sash',(xx,face-.045,zz),(w*.101,.015,h*.255),night,lid,.012)
 egg('Blackheads / clock bezel',(x,face-.079,z+h+.16),(.105,.021,.105),gold);egg('Blackheads / clock dial',(x,face-.101,z+h+.16),(.084,.011,.084),night);tube('Blackheads / clock hands',[(x-.043,face-.114,z+h+.18),(x,face-.114,z+h+.16),(x+.007,face-.114,z+h+.218)],[.006]*3,bone,sides=6)
 peak=z+h+5*(.097 if not j else .072);tube('Blackheads / finial',[(x,face-.023,peak),(x,face-.023,peak+.115)],[.025,.003],gold);egg('Blackheads / amber spire',(x,face-.023,peak+.054),(.027,.027,.033),amber)
# Bird faces outward across the open right half of the lid.
x,y=.86,-.08
for a in [-.075,.075]:
 tube('Stork / red leg',[(x+a,y,1.977),(x+a+.026,y+.017,2.18),(x+a-.04,y+.013,2.40)],[.018,.021,.024],red);tube('Stork / toe',[(x+a,y,1.989),(x+a+.11,y-.025,1.99)],[.018,.006],red)
egg('Stork / body',(x,y,2.45),(.31,.146,.155),white,rot=-.12)
for sy in [-1,1]:egg('Stork / folded wing',(x-.08,y+.099*sy,2.455),(.245,.068,.101),black,rot=-.16)
tube('Stork / neck',[(x+.16,y,2.48),(x+.235,y,2.57),(x+.22,y,2.66),(x+.199,y,2.78),(x+.24,y,2.86)],[.105,.081,.066,.059,.066],white,sides=12);egg('Stork / head',(x+.26,y,2.865),(.111,.075,.083),white);tube('Stork / beak',[(x+.323,y,2.873),(x+.466,y,2.856),(x+.61,y,2.82)],[.046,.029,.003],red,sides=8)
for sy in [-1,1]:egg('Stork / eye',(x+.293,y+.067*sy,2.89),(.019,.012,.018),black)
# Raised enamel diamonds over a wider woven-inspired band, on both broad faces.
for sy in [-1,1]:
 for x in [-1.44,-.99,-.54,.54,.99,1.44]:
  vs=[(x,sy*1.252,.89),(x+.105,sy*1.252,.78),(x,sy*1.252,.67),(x-.105,sy*1.252,.78),(x,sy*1.269,.78)];mesh('Belt / amber lozenge',vs,[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],amber,None)
