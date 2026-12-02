def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o
for sy in (-1,1):cube('Case / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),wood,bevel=.018)
for sx in (-1,1):
 cube('Case / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),wood,bevel=.012,axis='Y')
 for sy in (-1,1):egg('Foot / brass button',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)
iron=mat('Sumi / lacquered iron',(.022,.016,.024),.24,.50);cord=mat('Cord / russet silk',(.32,.045,.039),.66);pink=mat('Sakura / shell pink',(.96,.43,.55),.49);heart=mat('Sakura / pollen',(.95,.53,.13));bronze=mat('Sakura / bronze bark',(.19,.089,.048),.57,.3)
# Curved lamellae: neck guard open in front, bowl full, flared lip.
hx,hy=-.49,-.14
def ringmesh(n,rings,m,arc=2*math.pi,phase=0):
 v=[];f=[];N=32;closed=abs(arc-math.tau)<.001;stride=N if closed else N+1
 for rx,ry,z in rings:
  for j in range(stride):
   a=phase+arc*j/N;v.append((hx+rx*math.cos(a),hy+ry*math.sin(a),z))
 for k in range(len(rings)-1):
  for j in range(N):a=k*stride+j;b=k*stride+(j+1)%stride;f.append((a,b,b+stride,a+stride))
 return mesh(n,v,f,m)
cube('Kabuto / stand',(hx,hy,2.19),(.47,.38,.44),iron,lid,.04)
for k in range(4):
 r=.69-.043*k;z=1.984+.103*k;ringmesh('Kabuto / flaring neck lames',[(r,r*.83,z),(r-.012,r*.83-.012,z+.019),(r-.076,r*.83-.059,z+.119)],iron,4.88,-.87);ringmesh('Kabuto / silk binding',[(r+.002,r*.83+.002,z+.010),(r-.006,r*.83-.006,z+.027)],cord,4.88,-.87)
rings=[(.53,.455,2.36),(.52,.445,2.51),(.44,.38,2.66),(.30,.25,2.78),(.12,.10,2.84),(.055,.05,2.847)];ringmesh('Kabuto / helmet bowl',rings,iron);egg('Kabuto / crown fitting',(hx,hy,2.845),(.079,.066,.026),gold)
for j in range(18):
 a=j*math.tau/18;tube('Kabuto / radial rib',[(hx+x*math.cos(a),hy+y*math.sin(a),z) for x,y,z in rings],[.012]*len(rings),gold,sides=5)
egg('Kabuto / visor',(hx,hy-.31,2.396),(.55,.31,.058),iron)
for sign in [-1,1]:
 pts=[(hx+sign*x,hy-.48+y,z) for x,y,z in [(0,0,2.48),(.16,-.012,2.55),(.34,0,2.76),(.48,.038,3.016),(.31,.020,2.86),(.13,-.015,2.70),(0,0,2.61)]];mesh('Kabuto / swept crest',pts,[tuple(range(len(pts)))],gold)
# Three miniature flared roofs with lifted corners and gold eave lips.
px,py=.98,.39;cube('Pagoda / stone plinth',(px,py,2.03),(.72,.68,.11),gold,lid,.018)
for k in range(3):
 z=2.08+.32*k;r=.43-.062*k;cube('Pagoda / storey',(px,py,z+.11),(r*1.19,r*1.19,.25),cord,lid,.015)
 for sign in [-1,1]:cube('Pagoda / facade upright',(px+sign*.44*r,py-.60*r,z+.11),(.038,.032,.23),gold,lid,.004)
 v=[];f=[]
 for scale,dz,lift in [(1,0,.07),(1,.025,.07),(.72,.065,.025),(.32,.166,.005)]:
  for ax,ay in [(-1,-1),(0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0)]:v.append((px+r*scale*ax,py+r*scale*ay,z+.22+dz+lift*abs(ax*ay)))
 for k2 in range(3):
  for j in range(8):a=k2*8+j;b=k2*8+(j+1)%8;f.append((a,b,b+8,a+8))
 f.append(tuple(range(24,32)));roof=mesh('Pagoda / lifted eaves',v,f,iron);roof.data.materials.append(gold)
 for poly in list(roof.data.polygons)[:8]:poly.material_index=1
tube('Pagoda / finial',[(px,py,3.09),(px,py,3.32)],[.043,.009],gold)
# Blossom branch enters from front-right; five individually folded petals per flower.
pts=[(.10,-.99,1.985),(.51,-.84,2.017),(.90,-.73,2.073),(1.20,-.52,2.13),(1.52,-.34,2.24)];tube('Sakura / bough',pts,[.047,.044,.034,.026,.014],bronze)
for i in range(9):
 k=i%4;a=Vector(pts[k]).lerp(Vector(pts[k+1]),.18+.28*(i//4));b=a+Vector((.07*(1 if i%2 else -1),(.15+.05*(i%3))*(1 if i%2 else -1),.055+.029*(i%3)));tube('Sakura / twig',[a,b],[.019,.009],bronze)
 for j in range(5):
  t=j*math.tau/5+i*.46;u=Vector((math.cos(t),math.sin(t),.29));v=Vector((-math.sin(t),math.cos(t),0));front=[b,b+.068*u+.046*v,b+.129*u+.028*v,b+.114*u,b+.129*u-.028*v,b+.068*u-.046*v,b+.071*u+Vector((0,0,.026))];mesh('Sakura / notched petal',front,[(q,(q+1)%6,6) for q in range(6)],pink)
 egg('Sakura / pollen',b+Vector((0,0,.025)),(.032,.032,.031),heart)
# Original asymmetrical flying crane silhouettes; gold relief on both case faces.
bird=[(-.65,-.17),(-.25,-.04),(-.54,.26),(-.67,.52),(-.43,.39),(-.31,.43),(-.08,.24),(.07,.10),(.25,.12),(.46,.33),(.53,.34),(.68,.30),(.54,.28),(.46,.27),(.27,.025),(.09,-.028),(-.13,-.08),(-.50,-.25),(-.34,-.12)]
for sy in [-1,1]:
 for j,(x,z,size) in enumerate([(-1.02,.91,.82),(.98,.79,.66)]):
  mesh('Crane / sprinkled-gold silhouette',[(x+u*size,sy*1.242,z+v*size) for u,v in bird],[tuple(range(len(bird)))],gold,None)
  for m in range(3):tube('Crane / trailing flight feather',[(x-.08*size,sy*1.244,z+.11*size),(x-(.31+.053*m)*size,sy*1.244,z+(.27+.048*m)*size)],[.008,.003],gold,None,5)
