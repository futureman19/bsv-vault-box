def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o

cream=mat('Ivory glaze',(.85,.73,.53),.33);blue=mat('Cobalt enamel',(.015,.068,.23),.27);pink=mat('Carmine glaze',(.80,.037,.14),.29);orange=mat('Tangerine',(.92,.225,.013),.41);ochre=mat('Saffron',(.97,.50,.027),.46);green=mat('Emerald',(.015,.24,.13),.33)
for sy in [-1,1]:cube('Body / long wall',(0,sy*1.145,.83),(3.72,.19,1.46),end,bevel=.018)
for sx in [-1,1]:
 cube('Body / end wall',(sx*1.745,0,.83),(.23,2.10,1.46),end,bevel=.012,axis='Y')
 for sy in [-1,1]:egg('Foot / brass button',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)
def profile(n,x,y,rings,m,sides=24,p=lid):
 vs=[];fs=[]
 for z,r in rings:
  vs.extend([(x+r*math.cos(math.tau*i/sides),y+r*math.sin(math.tau*i/sides),z) for i in range(sides)])
 for j in range(len(rings)-1):
  for i in range(sides):a=j*sides+i;b=j*sides+(i+1)%sides;fs.append((a,b,b+sides,a+sides))
 fs.extend([tuple(reversed(range(sides))),tuple(range(len(vs)-sides,len(vs)))]);o=mesh(n,vs,fs,m,p)
 if m==end:
  layer=o.data.uv_layers.new(name='Glazed profile')
  for poly in o.data.polygons:
   for li in poly.loop_indices:
    co=o.data.vertices[o.data.loops[li].vertex_index].co
    if abs(poly.normal.z)>.7:u,v=co.x,co.y
    else:u,v=(co.y if abs(poly.normal.x)>.7 else co.x),co.z
    layer.data[li].uv=(u/.46,v/.46)
 return o
# A two-tier rosette of fluted petals: each petal forms a shallow folded cup.
def bloom(x,y,size):
 egg("Marigold / calyx",(x,y,1.988),(size*.34,size*.34,size*.25),orange)
 for tier in range(3):
  vs=[];fs=[];N=13-tier*3
  for i in range(N):
   a=math.tau*(i+.43*tier)/N;st=len(vs)
   for u,v,z in [(.02,0,.10),(.44,-.22,.29),(.85,-.18,.49),(1,0,.42),(.87,.20,.51),(.43,.21,.31),(.57,0,.37)]:
    u*=size*(1-.24*tier);v*=size;vs.append((x+u*math.cos(a)-v*math.sin(a),y+u*math.sin(a)+v*math.cos(a),1.96+size*(z+.13*tier)))
   fs.extend((st+j,st+(j+1)%6,st+6) for j in range(6))
  mesh('Marigold / fluted petal whorl',vs,fs,[orange,ochre,orange][tier])
for side in [-1,1]:
 for i,(x,y,s) in enumerate([(.68,-.54,.27),(1.08,-.56,.30),(1.43,-.32,.26),(1.18,.08,.29),(.80,.17,.23),(1.48,.34,.18)]):bloom(x*side,y,s)
# Oval Talavera plinth, constricted jaw, broad temples, and piped decoration.
profile('Skull / footed dish',0,-.19,[(1.965,.41),(2.04,.50),(2.09,.49)],end,32)
egg('Skull / jaw',(0,-.25,2.23),(.32,.25,.21),cream);egg('Skull / cranium',(0,-.16,2.57),(.52,.37,.46),cream)
for sx in [-1,1]:
 x=sx*.215;egg('Skull / cheek',(sx*.33,-.37,2.39),(.16,.12,.14),cream);egg('Skull / flower socket',(x,-.483,2.60),(.142,.038,.14),blue)
 for a in range(10):
  t=a*math.tau/10;egg('Skull / icing petal',(x+.143*math.cos(t),-.492,2.60+.145*math.sin(t)),(.031,.026,.036),pink if a%2 else orange)
for i in range(7):cube('Skull / incisor',((i-3)*.073,-.485,2.25),(.068,.059,.105),cream,lid,.017)
egg('Skull / nasal mark',(0,-.488,2.43),(.062,.045,.073),blue);egg('Skull / forehead jewel',(0,-.453,2.82),(.064,.025,.082),pink)
for sx in [-1,1]:tube('Papel / pole',[(sx*1.56,.65,1.96),(sx*1.56,.65,3.15)],[.026,.023],gold)
def sag(x):return 3.14-.17*(1-(x/1.56)**2)
tube('Papel / cord',[(i*1.56/8,.65,sag(i*1.56/8)) for i in range(-8,9)],[.013]*17,gold)
for i in range(7):
 cx=(i-3)*.431;vs=[];fs=[]
 for row in range(8):
  for col in range(11):
   if (row,col) in {(2,5),(3,4),(3,5),(3,6),(4,5),(2,2),(2,8),(5,2),(5,8)} or row==7 and col%2:continue
   j=len(vs)
   for dc,dr in [(0,0),(1,0),(1,1),(0,1)]:
    x=cx+(col+dc-5.5)*.035;r=row+dr;vs.append((x,.649+.025*math.sin((x-cx)*14)*r/8,sag(x)-r*.044))
   fs.append((j+3,j+2,j+1,j))
 mesh('Papel / pierced banner',vs,fs,[pink,orange,blue,green,ochre,pink,blue][i])
