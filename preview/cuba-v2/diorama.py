def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o

for sy in [-1,1]:cube('Case / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),field,bevel=.018)
for sx in [-1,1]:
 cube('Case / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),field,bevel=.012,axis='Y')
 for sy in [-1,1]:egg('Foot / brass button',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)
pink=mat('Rose enamel',(.86,.23,.34),.24,.23);ivory=mat('Ivory hardtop',(.90,.76,.51),.29);chrome=mat('Polished nickel',(.73,.72,.65),.20,.84);glass=mat('Smoked marine glass',(.034,.119,.145),.17,.4);tire=mat('Rubber',(.016,.015,.018),.71);teal=mat('Havana teal plaster',(.037,.41,.35),.74);sand=mat('Arcade limestone',(.73,.56,.32),.76);stone=mat('Street cobbles',(.33,.25,.22),.72)
def box(n,xyz,dim,m,b=.018):return cube(n,xyz,dim,m,lid,b)
box('Street plinth',(0,0,1.997),(3.30,1.87,.063),stone,.03)
for j in range(4):
 x=-1.26+j*.84;box('Arcade column',(x,.53,2.36),(.14,.33,.7),sand);box('Arcade foot',(x,.53,2.085),(.22,.40,.11),ivory);box('Arcade capital',(x,.53,2.646),(.22,.39,.11),ivory)
for j in range(3):
 x=-.84+j*.84;r=.35;N=14;V=[];F=[]
 for k in range(N+1):
  a=k*math.pi/N;xx=x+r*math.cos(a);zz=2.65+r*math.sin(a);V.extend([(xx,.36,zz),(xx,.36,3.087),(xx,.71,3.087),(xx,.71,zz)])
 for k in range(N):
  for q in range(4):
   a=k*4+q;b=k*4+(q+1)%4;F.append((a,b,b+4,a+4))
 F.extend([(3,2,1,0),tuple(range(4*N,4*N+4))]);mesh('Arcade pierced bay',V,F,teal)
 for k in range(11):
  a=.018+k*math.pi/11;b=(k+1)*math.pi/11-.018;v=[(x+rr*math.cos(ang),yy,2.65+rr*math.sin(ang)) for yy in [.33,.372] for rr,ang in [(r,a),(r+.074,a),(r+.074,b),(r,b)]];mesh('Arcade cut voussoir',v,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],ivory)
for j in range(4):box('Arcade upper pier',(-1.26+j*.84,.53,2.87),(.14,.35,.435),teal)
box('Arcade crown',(0,.53,3.10),(2.74,.42,.085),sand);box('Arcade cream cornice',(0,.53,3.16),(2.83,.46,.057),ivory)
# Rounded cross-sections of the coachwork, varying width and height along wheelbase.
y=-.43
def coach(n,sections,m):
 v=[];f=[]
 for x,w,b,t in sections:
  for yy,z in [(-w*.86,b),(-w,b+.04),(-w,t-.045),(-.82*w,t),(.82*w,t),(w,t-.045),(w,b+.04),(.86*w,b)]:v.append((x,y+yy,z))
 for i in range(len(sections)-1):
  for j in range(8):a=i*8+j;b=i*8+(j+1)%8;f.append((a,b,b+8,a+8))
 f.extend([tuple(reversed(range(8))),tuple(range(len(v)-8,len(v)))]);return mesh(n,v,f,m)
coach('Motor rose body',[(-1.24,.25,2.19,2.43),(-1.14,.34,2.17,2.49),(-.72,.356,2.17,2.51),(-.21,.345,2.17,2.49),(.65,.35,2.17,2.49),(1.06,.34,2.19,2.49),(1.22,.30,2.22,2.46)],pink)
coach('Motor wraparound glazing',[(-.51,.27,2.48,2.57),(-.27,.286,2.48,2.83),(.36,.283,2.48,2.83),(.68,.261,2.48,2.58)],glass)
egg('Motor ivory roof',(.051,y,2.82),(.49,.308,.060),ivory)
for sy in [-1,1]:
 yy=y+sy*.35;tube('Motor chrome spear',[(-1.17,yy,2.36),(-.26,yy,2.37),(.60,yy,2.395),(1.18,y+sy*.30,2.474)],[.013,.018,.018,.009],chrome);tube('Motor window pillar',[(.08,y+sy*.287,2.51),(.09,y+sy*.282,2.81)],[.021,.021],ivory)
 coachpart=egg('Motor rear fin',(.94,y+sy*.267,2.50),(.32,.075,.079),pink,rot=-.25)
 for x in [-.78,.80]:
  for nm,offset,r,depth,ma in [('tire',0,.188,.105,tire),('whitewall',.062,.146,.017,ivory),('hub',.078,.098,.020,chrome)]:
   bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=r,depth=depth,rotation=(math.pi/2,0,0),location=(x,yy+sy*offset,2.213));o=bpy.context.object;o.name='Motor '+nm;o.data.materials.append(ma);parent(o)
 egg('Motor headlamp',(-1.242,y+sy*.21,2.414),(.033,.066,.060),ivory);egg('Motor tail lamp',(1.202,y+sy*.26,2.50),(.026,.05,.039),pink)
for x in [-1.25,1.23]:box('Motor bumper',(x,y,2.236),(.075,.69,.072),chrome)
for j in range(5):box('Motor radiator slat',(-1.25,y+(j-2)*.068,2.326),(.022,.029,.078),chrome,.005)
