# Qatar lid: Doha corniche. Sand shore, a crescent water inlay with a pale
# promenade, seven distinct towers, a lateen-sailed dhow on the water and a
# standing oryx on the sand. Everything is lid-owned; nothing overhangs.
# Helpers from author.py: mat, cube, tube, parent, lid, bpy, math, random, Vector

TAU=math.tau
def mk(nm,verts,faces,material,smooth=True,P=lid):
 me=bpy.data.meshes.new(nm);me.from_pydata(verts,[],faces);me.update()
 o=bpy.data.objects.new(nm,me);bpy.context.collection.objects.link(o);me.materials.append(material)
 for f in me.polygons:f.use_smooth=smooth
 if P:parent(o,P)
 return o

def ring(n,cx,cy,rx,ry,phase=0.0):
 return [(cx+rx*math.cos(phase+i*TAU/n),cy+ry*math.sin(phase+i*TAU/n)) for i in range(n)]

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
 faces.append(tuple(reversed(range(s))));faces.append(tuple((len(sections)-1)*s+j for j in range(s)))
 return mk(nm,verts,faces,material,smooth,P)

def band(nm,cx,cy,r0,r1,a0,a1,z0,z1,material,segs=44,P=lid):
 verts=[];faces=[]
 for i in range(segs+1):
  a=a0+(a1-a0)*i/segs
  for r in (r0,r1):verts.append((cx+r*math.cos(a),cy+r*math.sin(a),z0))
 for i in range(segs+1):
  a=a0+(a1-a0)*i/segs
  for r in (r0,r1):verts.append((cx+r*math.cos(a),cy+r*math.sin(a),z1))
 T=2*(segs+1)
 for i in range(segs):
  b,t=2*i,2*i+T
  faces.append((b,b+2,t+2,t));faces.append((b+1,t+1,t+3,b+3))
  faces.append((b,b+1,t+1,t));faces.append((b+2,t+2,t+3,b+3))
 faces.append((0,1,1+T,0+T));faces.append((2*segs+1,2*segs+T+1,2*segs+T,2*segs))
 return mk(nm,verts,faces,material,False,P)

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

# --- Shore: sand platform, crescent bay, pale quay blocks --------------------
Z0=2.047
cube('Ground / corniche sand',(0,0,2.012),(3.34,2.06,.070),dune,p=lid,bevel=.055)
egg('Ground / dune ridge',(0,.90,Z0-.02),(1.05,.30,.075),dune)
BCY=-1.55;RIN=1.00;YFRONT=-1.130;NS=40
arc=[]
for i in range(NS+1):
 a=math.radians(25+130*i/NS);x=RIN*math.cos(a);y=BCY+RIN*math.sin(a)
 arc.append((x,y,a))
bayslab('Water / corniche bay',[(x,y) for x,y,a in arc],[(x,YFRONT) for x,y,a in arc],Z0,Z0+.014,teal)
kerb=[]
for x,y,a in arc:
 d=math.hypot(x,y-BCY) or 1.
 kerb.append((x+(x/d)*.065,y+((y-BCY)/d)*.065))
bayslab('Promenade / quay kerb',kerb,[(x,y) for x,y,a in arc],Z0+.002,Z0+.030,pale)

# --- Dhow: curved teak hull on the water, raked mast, lateen sail ------------
DX,DY,DZ=.10,-.860,Z0+.014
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
dhow_hull('Dhow / teak hull',DX,DY,DZ,.60,.104,.078,hull)
bpy.ops.mesh.primitive_cube_add(size=1,location=(DX+.195,DY,DZ+.065));c=bpy.context.object
c.name='Dhow / stern cabin';c.dimensions=(.110,.072,.057);select(c);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);c.data.materials.append(hull);parent(c,lid)
tube('Dhow / raked mast',[(DX+.026,DY,DZ+.052),(DX-.065,DY,DZ+.546)],[.0105,.0065],hull,sides=7,p=lid)
tube('Dhow / lateen yard',[(DX+.312,DY,DZ+.527),(DX-.221,DY,DZ+.247)],[.008,.0052],hull,sides=6,p=lid)
SA=[(DX+.2925,DY,DZ+.5135),(DX-.2015,DY,DZ+.2535),(DX-.026,DY,DZ+.0585)]
egg('Shadow / contact dhow',(DX,DY,Z0+.016),(.34,.112,.008),dark)
verts=[];faces=[]
for k,yy in ((0,-.004),(1,.004)):
 for v in SA:verts.append((v[0],v[1]+yy,v[2]))
faces=[(0,1,2),(4,3,5),(0,3,4,1),(1,4,5,2),(2,5,3,0)]
mk('Dhow / sail',verts,faces,sail,False,lid)

# --- Oryx: white coat, black mask and leg markings, long ringed horns --------
OX,OY,OZ=1.34,-.36,Z0-.004
def egg(nm,loc,d,m,P=lid,rot=0.):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=22,ring_count=14,location=loc);o=bpy.context.object;o.name=nm;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if P:parent(o,P)
 return o
egg('Oryx / body',(OX,OY,OZ+.118),(.150,.058,.066),oryx_fur)
egg('Shadow / contact oryx',(OX+.02,OY-.004,OZ+.004),(.175,.088,.005),dark)
for lx,ly in ((.062,-.042),(.062,.042),(-.068,-.040),(-.068,.040)):
 tube('Oryx / leg',[(OX+lx,OY+ly,OZ+.090),(OX+lx*1.06,OY+ly*1.08,OZ+.008)],[.018,.013],oryx_fur,sides=8,p=lid)
for lx,ly in ((.062,-.042),(.062,.042)):
 cube('Oryx / leg marking',(OX+lx*1.04,OY+ly*1.05,OZ+.036),(.030,.026,.026),mark,lid,bevel=.003)
cube('Oryx / side stripe',(OX-.015,OY,OZ+.098),(.112,.120,.014),mark,lid,bevel=.003)
tube('Oryx / neck',[(OX+.082,OY,OZ+.130),(OX+.124,OY,OZ+.186)],[.028,.020],oryx_fur,sides=9,p=lid)
egg('Oryx / head',(OX+.152,OY,OZ+.198),(.048,.027,.030),oryx_fur)
egg('Oryx / face mask',(OX+.180,OY,OZ+.194),(.024,.021,.019),mark)
tube('Oryx / tail',[(OX-.072,OY,OZ+.112),(OX-.100,OY,OZ+.070)],[.008,.004],mark,sides=6,p=lid)
for s in (-1,1):
 tube('Oryx / horn',[(OX+.150,OY+s*.016,OZ+.216),(OX+.062,OY+s*.028,OZ+.362)],[.0115,.0042],horn,sides=7,p=lid)
 for t in (.28,.50,.72):
  p0=(OX+.150-.088*t,OY+s*(.016+.012*t),OZ+.216+.146*t)
  bpy.ops.mesh.primitive_torus_add(major_segments=10,minor_segments=5,location=p0,major_radius=.0115,minor_radius=.0034,rotation=(math.pi/2-.60,0,0))
  bpy.context.object.name='Oryx / horn ring';bpy.context.object.data.materials.append(horn);parent(bpy.context.object,lid)

# --- Skyline: seven recognisable towers --------------------------------------
# 1. Tornado tower: octagonal shaft whose corners spiral 90 degrees on the way up.
sect=[]
for i in range(15):
 t=i/14.;r=.150-.062*t;ph=t*1.55
 sect.append((Z0+.580*t,ring(8,-1.05,.62,r,r,ph)))
loft('Tower / tornado twist',sect,glass,smooth=False)
# 2. Torch tower: slender column, then six fins flaring out into an open crown.
sect=[(Z0+.560*t,ring(10,-.50,.80,.082,.082)) for t in (0,.3,.6,1.)]
loft('Tower / torch column',sect,glass,smooth=False)
for k in range(6):
 a=k*TAU/6;tube('Tower / torch fin',[(-.50+.030*math.cos(a),.80+.030*math.sin(a),Z0+.545),(-.50+.150*math.cos(a),.80+.150*math.sin(a),Z0+.660)],[.013,.007],steel,sides=5,p=lid)
# 3. Cantilever tower: glass shaft with a bold deck cantilevered out to the east.
cube('Tower / cantilever core',(.14,.72,Z0+.215),(.160,.160,.420),glass,lid,bevel=.006)
cube('Tower / cantilever deck',(.40,.72,Z0+.330),(.42,.200,.048),steel,lid,bevel=.008)
tube('Tower / cantilever strut',[(.14,.72,Z0+.400),(.56,.72,Z0+.345)],[.011,.008],steel,sides=6,p=lid)
# 4. Pointed-arch tower: ogive shaft narrowing to a dark finial.
sect=[]
for i in range(12):
 t=i/11.;r=.155*math.cos(t*math.pi/2)**.40+.010
 sect.append((Z0+.520*t,ring(6,.82,.55,r,r*.58)))
loft('Tower / pointed arch',sect,glass,smooth=False)
tube('Tower / arch finial',[(.82,.55,Z0+.520),(.82,.55,Z0+.595)],[.012,.004],steel,sides=6,p=lid)
# 5. Wide slab tower with vertical mullions.
cube('Tower / slab wide',(-.52,.10,Z0+.030+.170),(.460,.150,.340),glass,lid,bevel=.006)
for k in range(7):
 x=-.52-.195+k*.065
 cube('Tower / wide mullion',(x,-.028,Z0+.030+.170),(.013,.012,.336),steel,lid,bevel=.001)
# 6. Tall slender slab, mullioned, rising well above the wide one.
cube('Tower / slab tall',(.62,.14,Z0+.030+.300),(.210,.135,.600),glass,lid,bevel=.006)
for k in range(4):
 x=.62-.080+k*.053
 cube('Tower / tall mullion',(x,.066,Z0+.030+.300),(.011,.012,.596),steel,lid,bevel=.001)
# Low souq frontage along the quay, anchoring the scale of the skyline.
for k in range(5):
 x=-.68+k*.34
 cube('Souq / low block',(x,-.34,Z0+.036),(.150,.085,.072),sandstone,lid,bevel=.008)
 cube('Souq / shade awning',(x,-.378,Z0+.010),(.140,.020,.022),dark,lid,bevel=.002)
# 7. Heritage fanous: octagonal drum, pearl dome, brass finial.
sect=[(Z0+.030+.215*t,ring(8,-1.32,.34,.118,.118,math.pi/8)) for t in (0,1)]
loft('Tower / fanous drum',sect,sandstone,smooth=False)
cube('Tower / fanous doorway',(-1.32,.223,Z0+.108),(.058,.020,.130),dark,lid,bevel=.003)
egg('Tower / fanous dome',(-1.32,.34,Z0+.258),(.132,.132,.092),pearl)
tube('Tower / fanous finial',[(-1.32,.34,Z0+.330),(-1.32,.34,Z0+.372)],[.011,.004],gold,sides=6,p=lid)
