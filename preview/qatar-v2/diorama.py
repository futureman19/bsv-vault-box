# Qatar lid: Doha corniche. A crescent bay whose shoreline runs as a thin quay
# kerb along the foot of the skyline, seven recognisable towers standing on that
# quay, a lateen dhow afloat and a standing oryx on the sand.
# Everything is lid-owned; nothing overhangs the lid.
# Helpers from author.py: mat, cube, tube, parent, uv, select, lid, bpy, math, random, Vector

TAU=math.tau
def mk(nm,verts,faces,material,smooth=True,P=lid):
 me=bpy.data.meshes.new(nm);me.from_pydata(verts,[],faces);me.update()
 o=bpy.data.objects.new(nm,me);bpy.context.collection.objects.link(o);me.materials.append(material)
 for f in me.polygons:f.use_smooth=smooth
 if P:parent(o,P)
 return o

def ring(n,cx,cy,rx,ry,phase=0.0):
 return [(cx+rx*math.cos(phase+i*TAU/n),cy+ry*math.sin(phase+i*TAU/n)) for i in range(n)]

def rect(cx,cy,hx,hy):
 return [(cx-hx,cy-hy),(cx+hx,cy-hy),(cx+hx,cy+hy),(cx-hx,cy+hy)]

def egg(nm,loc,d,material,P=lid):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=22,ring_count=14,location=loc);o=bpy.context.object;o.name=nm;o.scale=d;o.data.materials.append(material)
 for f in o.data.polygons:f.use_smooth=True
 if P:parent(o,P)
 return o

def loft(nm,sections,material,smooth=True,P=lid):
 # sections: [(z,[(x,y),...])] with equal point counts
 s=len(sections[0][1]);verts=[];faces=[]
 for z,pts in sections:verts.extend([(x,y,z) for x,y in pts])
 for i in range(len(sections)-1):
  for j in range(s):
   a=i*s+j;b=i*s+(j+1)%s;faces.append((a,b,b+s,a+s))
 faces.append(tuple(reversed(range(s))));faces.append(tuple(((len(sections)-1)*s+j) for j in range(s)))
 return mk(nm,verts,faces,material,smooth,P)

def rotcube(nm,loc,dim,material,rz=0.,bevel=.004,P=lid):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc,rotation=(0,0,rz));o=bpy.context.object;o.name=nm;o.dimensions=dim;select(o)
 bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);o.data.materials.append(material);uv(o)
 if bevel:
  m=o.modifiers.new('Soft machined edges','BEVEL');m.width=min(bevel,min(dim)*.3);m.segments=2;bpy.ops.object.modifier_apply(modifier=m.name)
 if P:parent(o,P)
 return o

# --- Body: sandstone shell, pearl inlay bands, deep maroon stripe -------------
for sy in [-1,1]:
 cube('Body / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),sandstone,bevel=.018)
 cube('Stripe / maroon',(0,sy*1.251,.95),(3.71,.022,.36),maroon,bevel=.003)
 cube('Inlay / pearl upper',(0,sy*1.250,1.32),(3.71,.020,.105),pearl,bevel=.003)
 cube('Inlay / seam upper low',(0,sy*1.246,1.262),(3.71,.012,.011),dark)
 cube('Inlay / seam upper high',(0,sy*1.246,1.378),(3.71,.012,.011),dark)
 cube('Inlay / pearl lower',(0,sy*1.250,.55),(3.71,.020,.105),pearl,bevel=.003)
 cube('Inlay / seam lower low',(0,sy*1.246,.492),(3.71,.012,.011),dark)
 cube('Inlay / seam lower high',(0,sy*1.246,.608),(3.71,.012,.011),dark)
for sx in [-1,1]:
 cube('Body / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),sandstone,bevel=.012,axis='Y')
 cube('Stripe / maroon end',(sx*1.87,0,.95),(.02,2.48,.36),maroon,bevel=.003)
 cube('Inlay / pearl upper end',(sx*1.87,0,1.32),(.02,2.48,.105),pearl,bevel=.003)
 cube('Inlay / seam upper end low',(sx*1.866,0,1.262),(.012,2.48,.011),dark)
 cube('Inlay / seam upper end high',(sx*1.866,0,1.378),(.012,2.48,.011),dark)
 cube('Inlay / pearl lower end',(sx*1.87,0,.55),(.02,2.48,.105),pearl,bevel=.003)
 cube('Inlay / seam lower end low',(sx*1.866,0,.492),(.012,2.48,.011),dark)
 cube('Inlay / seam lower end high',(sx*1.866,0,.608),(.012,2.48,.011),dark)
for sx in [-1,1]:
 for sy in [-1,1]:
  bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=1.,location=(sx*1.47,sy*.91,-.077))
  f=bpy.context.object;f.name='Foot / brass button';f.scale=(.245,.222,.184);f.data.materials.append(gold)
  select(f);bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);bpy.ops.object.shade_smooth()

def bayslab(nm,ptsA,ptsB,z0,z1,material,P=lid):
 # ptsA = curved shoreline, ptsB = outer edge: a closed slab strip
 n=len(ptsA);verts=[]
 for p in ptsA:verts.append((p[0],p[1],z0))
 for p in ptsB:verts.append((p[0],p[1],z0))
 for p in ptsA:verts.append((p[0],p[1],z1))
 for p in ptsB:verts.append((p[0],p[1],z1))
 A,B,A2,B2=0,n,2*n,3*n;faces=[]
 for i in range(n-1):
  faces.append((A2+i,B2+i,B2+i+1,A2+i+1))
  faces.append((A+i,A+i+1,B+i+1,B+i))
  faces.append((A+i,A+i+1,A2+i+1,A2+i))
  faces.append((B+i,B2+i,B2+i+1,B+i+1))
 faces.append((A,B,B2,A2));faces.append((A+n-1,A2+n-1,B2+n-1,B+n-1))
 return mk(nm,verts,faces,material,False,P)

# --- Shore: sand platform, crescent bay, pale quay kerb -----------------------
# The back shore sits 0.09 behind the towers' front faces, so the only land
# between the water and the skyline is the raised kerb: the bay hugs the quay
# across the whole frontage and the crescent tips sweep forward into the sand.
Z0=2.047
cube('Ground / corniche sand',(0,0,2.012),(3.34,2.06,.070),dune,p=lid,bevel=.055)
egg('Ground / dune ridge',(0,.84,Z0-.02),(1.06,.29,.078),dune)
CX,RX=0.,1.42
def back(x):return -.02-.50*min(abs((x-CX)/RX),1.)**3
def front(x):return -1.005+.085*min(abs((x-CX)/RX),1.)**2
def quay(x,d,s=.09):return back(x)+s+d*.5
xs=[-1.42+2.84*i/48 for i in range(49)]
# A low sand beach pushed out into the bay's right tip, so the oryx stands on
# sand with water on three sides instead of vanishing into the shore.
egg('Ground / beach spit',(1.24,-.625,2.030),(.410,.275,.060),dune)
bayslab('Water / corniche bay',[(x,back(x)) for x in xs],[(x,front(x)) for x in xs],Z0-.005,Z0+.013,teal)
bayslab('Promenade / quay kerb',[(x,back(x)+.055) for x in xs],[(x,back(x)) for x in xs],Z0+.002,Z0+.031,pale)

# --- Dhow: curved teak hull afloat, raked mast, lateen sail, stern cabin ------
DX,DY,DZ=.05,-.760,Z0+.013
def dhow_hull(nm,cx,cy,z0,L,W,D,m):
 st=11;verts=[];faces=[]
 for i in range(st):
  t=i/(st-1);x=cx-L/2+L*t;g=1-(2*t-1)**2
  w=W*g**.55+.010;dep=D*(.34+.66*g**.8);lift=.055*g
  rail=z0+.012+lift
  verts.extend([(x,cy,z0-dep),(x,cy-w*.52,z0-dep*.40),(x,cy-w,rail),(x,cy+w,rail),(x,cy+w*.52,z0-dep*.40)])
 for i in range(st-1):
  for j in range(5):
   a=i*5+j;b=i*5+(j+1)%5;faces.append((a,b,b+5,a+5))
 faces.extend([tuple(reversed(range(5))),tuple((st-1)*5+j for j in range(5))])
 return mk(nm,verts,faces,m,True,lid)
dhow_hull('Dhow / teak hull',DX,DY,DZ,.66,.112,.082,hull)
bpy.ops.mesh.primitive_cube_add(size=1,location=(DX+.215,DY,DZ+.068));c=bpy.context.object
c.name='Dhow / stern cabin';c.dimensions=(.118,.076,.060);select(c);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);c.data.materials.append(hull);parent(c,lid)
tube('Dhow / raked mast',[(DX+.026,DY,DZ+.052),(DX-.065,DY,DZ+.586)],[.011,.0068],hull,sides=7,p=lid)
tube('Dhow / lateen yard',[(DX+.345,DY,DZ+.562),(DX-.245,DY,DZ+.262)],[.0085,.0055],hull,sides=6,p=lid)
SA=[(DX+.322,DY,DZ+.546),(DX-.222,DY,DZ+.268),(DX-.026,DY,DZ+.0585)]
egg('Shadow / contact dhow',(DX,DY,Z0+.016),(.36,.118,.008),dark)
verts=[];faces=[]
for k,yy in ((0,-.004),(1,.004)):
 for v in SA:verts.append((v[0],v[1]+yy,v[2]))
faces=[(0,1,2),(4,3,5),(0,3,4,1),(1,4,5,2),(2,5,3,0)]
mk('Dhow / sail',verts,faces,sail,False,lid)

# --- Oryx: white coat, black face and legs, long straight ringed horns --------
# Scaled to the dhow so it survives to 400 px, standing on the open sand at
# the right-hand shore, in profile so the horns and black leg markings read.
OX,OY,OZ=1.26,-.640,2.070
def oegg(nm,loc,d,m,P=lid,rot=0.):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=22,ring_count=14,location=loc);o=bpy.context.object;o.name=nm;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if P:parent(o,P)
 return o
oegg('Oryx / body',(OX,OY,OZ+.335),(.280,.074,.076),oryx_fur)
oegg('Oryx / shoulder',(OX-.080,OY,OZ+.392),(.092,.072,.044),oryx_fur)
oegg('Shadow / contact oryx',(OX+.010,OY-.002,OZ+.003),(.310,.105,.005),shadow)
for lx,ly in ((-.170,-.052),(-.170,.052),(.178,-.049),(.178,.049)):
 tube('Oryx / leg',[(OX+lx,OY+ly,OZ+.320),(OX+lx*1.02,OY+ly*1.16,OZ+.004)],[.028,.018],oryx_fur,sides=8,p=lid)
 tube('Oryx / leg marking',[(OX+lx*1.01,OY+ly*1.03,OZ+.190),(OX+lx*1.02,OY+ly*1.16,OZ+.003)],[.034,.023],mark,sides=8,p=lid)
for s in (-1,1):
 cube('Oryx / flank stripe',(OX+.010,OY+s*.070,OZ+.330),(.250,.008,.038),mark,lid,bevel=.004)
tube('Oryx / neck',[(OX-.210,OY,OZ+.390),(OX-.336,OY,OZ+.500)],[.050,.032],oryx_fur,sides=9,p=lid)
oegg('Oryx / head',(OX-.380,OY,OZ+.520),(.068,.032,.036),oryx_fur)
oegg('Oryx / face mask',(OX-.418,OY,OZ+.512),(.044,.030,.032),mark)
oegg('Oryx / muzzle',(OX-.460,OY,OZ+.496),(.024,.019,.017),mark)
for s in (-1,1):
 tube('Oryx / ear',[(OX-.342,OY+s*.026,OZ+.546),(OX-.322,OY+s*.046,OZ+.594)],[.014,.004],mark,sides=6,p=lid)
tube('Oryx / tail',[(OX+.276,OY,OZ+.356),(OX+.338,OY,OZ+.246)],[.013,.006],mark,sides=6,p=lid)
oegg('Oryx / tail tuft',(OX+.344,OY,OZ+.230),(.018,.013,.026),mark)
# Horns: one ribbed tube each, so the rings are real geometry along the horn.
for s in (-1,1):
 pts=[];rad=[]
 for i in range(19):
  t=i/18;p0=(OX-.402,OY+s*.014,OZ+.546);p1=(OX-.206,OY+s*.040,OZ+.762)
  pts.append((p0[0]+(p1[0]-p0[0])*t,p0[1]+(p1[1]-p0[1])*t,p0[2]+(p1[2]-p0[2])*t))
  rad.append((.0285 if i%2 else .0190)*(1-.58*t))
 tube('Oryx / horn',pts,rad,horn,sides=9,p=lid)

# --- Skyline: seven towers standing on the quay, front faces to the water -----
# 1. Twisted tower: octagonal dark-glass shaft spiralling 90 degrees with four
#    steel ridges following the twist.
TX,TY=(1.10,quay(1.10,.316,.10))
sect=[]
for i in range(16):
 t=i/15.;r=.158-.058*t;ph=t*math.pi/2
 sect.append((Z0+.630*t,ring(8,TX,TY,r,r,ph)))
loft('Tower / twisted glass shaft',sect,glass,smooth=False)
for k in range(4):
 pts=[];rs=[]
 for i in range(9):
  t=i/8.;r=.158-.058*t+.004;ph=t*math.pi/2+k*TAU/4
  pts.append((TX+r*math.cos(ph),TY+r*math.sin(ph),Z0+.630*t));rs.append(.0085-.003*t)
 tube('Tower / twist ridge',pts,rs,steel,sides=5,p=lid)

# 2. Torch tower: slender column flaring into an open crown, built as a solid
#    flared basket with a dark mouth so it reads as a torch, not an antenna.
TX,TY=(-.55,quay(-.55,.172))
sect=[(Z0+.470*t,ring(10,TX,TY,.086-.012*t,.086-.012*t)) for t in (0.,.33,.66,1.)]
loft('Tower / torch column',sect,glass,smooth=False)
sect=[(Z0+.428,ring(10,TX,TY,.090,.090)),(Z0+.500,ring(10,TX,TY,.122,.122)),(Z0+.570,ring(10,TX,TY,.162,.162)),(Z0+.628,ring(10,TX,TY,.198,.198))]
loft('Tower / torch crown',sect,steel,smooth=False)
sect=[(Z0+.556,ring(10,TX,TY,.148,.148)),(Z0+.624,ring(10,TX,TY,.190,.190))]
loft('Tower / torch mouth',sect,dark,smooth=False)

# 3. Wide slab tower with light mullions set on its faces.
TX,TY=(-.10,quay(-.10,.150))
cube('Tower / slab wide',(TX,TY,Z0+.180),(.460,.150,.300),glass,lid,bevel=.006)
for k in range(7):
 cube('Tower / wide mullion',(TX-.18+k*.062,TY-.078,Z0+.180),(.013,.010,.296),steel,lid,bevel=.001)
for k in range(3):
 cube('Tower / wide side mullion',(TX-.232,TY-.117+k*.057,Z0+.180),(.010,.013,.296),steel,lid,bevel=.001)

# 4. Tall slender slab, mullioned, nearly three times the low slab.
TX,TY=(.40,quay(.40,.135))
cube('Tower / slab tall',(TX,TY,Z0+.480),(.210,.135,.900),glass,lid,bevel=.006)
for k in range(4):
 cube('Tower / tall mullion',(TX-.085+k*.055,TY-.070,Z0+.480),(.011,.010,.896),steel,lid,bevel=.001)
cube('Tower / tall crown',(TX,TY,Z0+.930),(.230,.150,.028),steel,lid,bevel=.004)

# 5. Pointed-arch tower: mullioned glass slab with an ogive crown and a dark
#    pointed opening at its foot.
TX,TY=(.72,quay(.72,.124))
sect=[]
for t,hx,hy in ((0.,.100,.062),(.55,.100,.062),(.78,.086,.054),(.90,.060,.040),(.97,.028,.020),(1.,.006,.004)):
 sect.append((Z0+.720*t,rect(TX,TY,hx,hy)))
loft('Tower / pointed arch shaft',sect,glass,smooth=False)
for k in range(3):
 cube('Tower / arch mullion',(TX-.074+k*.064,TY-.064,Z0+.290),(.012,.010,.500),steel,lid,bevel=.001)
sect=[(Z0+.020,rect(TX,TY-.064,.046,.006)),(Z0+.130,rect(TX,TY-.064,.046,.006)),(Z0+.168,rect(TX,TY-.064,.026,.006))]
loft('Tower / arch opening',sect,dark,False)
tube('Tower / arch finial',[(TX,TY,Z0+.720),(TX,TY,Z0+.794)],[.012,.004],steel,sides=6,p=lid)

# 6. Cantilever tower: glass core whose steel deck hangs out over the bay on a
#    single raking strut.
TX,TY=(-1.05,quay(-1.05,.170))
cube('Tower / cantilever core',(TX,TY,Z0+.300),(.165,.170,.600),glass,lid,bevel=.006)
cube('Tower / cantilever mass',(TX-.260,TY,Z0+.320),(.440,.180,.240),glass,lid,bevel=.006)
cube('Tower / cantilever deck',(TX-.340,TY,Z0+.455),(.520,.215,.048),steel,lid,bevel=.008)
cube('Tower / cantilever pod',(TX-.520,TY,Z0+.395),(.090,.150,.066),glass,lid,bevel=.005)
tube('Tower / cantilever strut',[(TX,TY,Z0+.560),(TX-.470,TY-.070,Z0+.472)],[.011,.008],steel,sides=6,p=lid)
tube('Tower / cantilever strut',[(TX,TY,Z0+.560),(TX-.470,TY+.070,Z0+.472)],[.011,.008],steel,sides=6,p=lid)

# 7. Heritage fanous on the quay between the torch and the overhanging deck:
#    stone drum, dark doorway, pearl dome and brass finial.
FX,FY=-.80,quay(-.80,.190)
sect=[(Z0+.030+.215*t,ring(8,FX,FY,.118,.118,math.pi/8)) for t in (0,1)]
loft('Tower / fanous drum',sect,sandstone,smooth=False)
cube('Tower / fanous doorway',(FX,FY-.118,Z0+.108),(.058,.020,.130),dark,lid,bevel=.003)
egg('Tower / fanous dome',(FX,FY,Z0+.258),(.132,.132,.092),pearl)
tube('Tower / fanous finial',[(FX,FY,Z0+.330),(FX,FY,Z0+.382)],[.011,.004],gold,sides=6,p=lid)

# --- Souq: five low stalls in a row on the back shore behind the towers -----
for sx,sy,rz in ((-.25,.420,-.03),(-.40,.436,-.07),(-.55,.418,-.10),(-.70,.442,-.05),(-.85,.424,-.09)):
 cube('Souq / low block',(sx,sy,Z0+.038),(.150,.088,.076),sandstone,lid,bevel=.008)
 rotcube('Souq / shade awning',(sx,sy-.048,Z0+.012),(.146,.026,.024),dark,rz,.002)
