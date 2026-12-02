# Palestine scene: one clean flag stack, woven keffiyeh hem, tatreez band,
# a curved terraced limestone hill built as one stepped heightfield (nothing
# floats or overhangs the lid), gnarled olive trees and a domed stone house.
Z0=1.978            # top of the limestone lid slab
ZB=Z0+0.014         # lowest soil apron
rng=random.Random(1907)
# --- body: four clean flag bands, top to bottom black / white / green / red ----
for sy in (-1,1):
 cube('Body / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),white,None,.018)
for sx in (-1,1):
 cube('Body / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),white,None,.018)
BANDS=[('black',1.25,1.556,black),('white',.85,1.25,white),('green',.55,.85,green),('red',.25,.55,red)]
for name,z0,z1,m in BANDS:
 for sy in (-1,1):
  cube('Flag band / '+name,(0,sy*1.251,(z0+z1)/2),(3.714,.022,z1-z0),m,None,.0035)
 for sx in (-1,1):
  cube('Flag band / '+name,(sx*1.869,0,(z0+z1)/2),(.022,2.442,z1-z0),m,None,.0035)
# --- woven keffiyeh hem: two staggered rows of raised checks, kept in phase
# around the four faces so the weave lines up across the corners.
KZ0,KZ1=.100,.250;KP=.10;KSQ=.049
def weave_face(axis,s,u0):
 mb=MB()
 if axis=='y':
  mb.box((0,s*1.251,(KZ0+KZ1)/2),(3.714,.022,KZ1-KZ0),0);lo,hi=-1.846,1.846;out=s*1.262
 else:
  mb.box((s*1.869,0,(KZ0+KZ1)/2),(.022,2.442,KZ1-KZ0),0);lo,hi=-1.214,1.214;out=s*1.880
 ph=(KP-(u0%KP))%KP
 for row,zc in enumerate((KZ0+.044,KZ0+.106)):
  off=0 if row==0 else KP/2
  for k in range(int((hi-lo)/KP)+2):
   u=lo+ph+off+k*KP
   if u<lo+KSQ/2 or u>hi-KSQ/2:continue
   d=.0055+rng.uniform(0,.0012)
   if axis=='y':mb.box((u,out+s*d/2,zc),(KSQ,d,KSQ),1)
   else:mb.box((out+s*d/2,u,zc),(d,KSQ,KSQ),1)
 for zc in (KZ0+.006,KZ1-.006):
  if axis=='y':mb.box((0,out+s*.002,zc),(3.70,.005,.009),1)
  else:mb.box((out+s*.002,0,zc),(.005,2.43,.009),1)
 o=mb.obj('Keffiyeh / woven band',[weave,black]);boxuv(o,.24);return o
weave_face('y',-1,0);weave_face('x',1,3.714);weave_face('y',1,6.156);weave_face('x',-1,9.870)
# --- tatreez: raised red/green cross-stitch row on the white band --------------
TZ0,TZ1=.980,1.074;TP=.105
def tatreez(axis,s,u0):
 mb=MB();ph=(TP-(u0%TP))%TP
 if axis=='y':yy=s*1.2635;lo,hi=-1.84,1.84
 else:yy=s*1.8825;lo,hi=-1.205,1.205
 n=0
 for i in range(int((hi-lo)/TP)+2):
  u=lo+ph+i*TP
  if u<lo+.02 or u>hi-.02 or abs(u)<.17:continue
  mi=n%2;n+=1
  for ang in (-math.pi/4,math.pi/4):
   if axis=='y':mb.box((u,yy,(TZ0+TZ1)/2),(.058,.007,.012),mi,(0,ang,0))
   else:mb.box((yy,u,(TZ0+TZ1)/2),(.007,.058,.012),mi,(ang,0,0))
 if axis=='y':
  mb.box((0,yy,TZ0+.004),(3.70,.005,.006),1);mb.box((0,yy,TZ1-.004),(3.70,.005,.006),1)
 else:
  mb.box((yy,0,TZ0+.004),(.005,2.41,.006),1);mb.box((yy,0,TZ1-.004),(.005,2.41,.006),1)
 o=mb.obj('Tatreez / stitch band',[red,green]);boxuv(o,.3);return o
tatreez('y',-1,0);tatreez('x',1,3.714);tatreez('y',1,6.156);tatreez('x',-1,9.870)
# --- terraced hill: one stepped heightfield, cut clean at the lid margin ------
XH,YH=1.66,1.08
NX,NY=85,65
XG=[-XH+2*XH*i/(NX-1) for i in range(NX)]
YG=[-YH+2*YH*j/(NY-1) for j in range(NY)]
def sstep(u):
 u=max(0.,min(1.,u));return u*u*(3-2*u)
def raw(x,y):
 r=math.hypot((x-.02)/1.44,(y-.10)/1.02)
 r+=.108*math.sin(3.35*x+1.1)+.086*math.sin(2.55*y+2.0)+.048*math.sin(5.2*(x-.62*y)+2.0)+.030*math.sin(7.1*(x+.55*y))
 h=.530*max(0.,1.-r)**1.16
 return h*min(sstep((XH-abs(x))/.22),sstep((YH-abs(y))/.20))
STEP=.092
def lvl(x,y):return int(raw(x,y)/STEP+1e-6)
def tz(x,y):return ZB+STEP*lvl(x,y)
def site(x0,y0,lo,hi,r,want=None):
 # nearest point whose terrace level is lo..hi (optionally preferring `want`)
 best=None
 for i in range(61):
  for j in range(61):
   x=x0+r*(i/60.*2-1);y=y0+r*(j/60.*2-1);L=lvl(x,y)
   if L<lo or L>hi:continue
   s=(x-x0)**2+(y-y0)**2+(0 if (want is None or L==want) else .06)
   if best is None or s<best[0]:best=(s,x,y,L)
 return best
# levelled pads: the house yard and the olive planting pockets
pads=[]
hs_=site(-.92,-.18,1,3,.95,2) or site(-.92,-.18,1,3,1.5,2) or site(-.92,-.18,1,4,1.9)
_,hx,hy,hLv=hs_;hz=ZB+STEP*hLv
pads.append((hx,hy,.350,.320,hz))
trees=[]
for spec in (('A',-1.28,-.50,1,1.2),('B',.98,-.60,1,.9),('C',-.26,-.02,2,.8),('D',.66,.34,2,.8),('E',1.10,.66,1,.9)):
 nm,tx0,ty0,lo,rr=spec
 c=site(tx0,ty0,lo,4,rr,lo+1) or site(tx0,ty0,1,4,1.7,lo+1) or site(tx0,ty0,1,4,2.2)
 _,tx,ty,tl=c
 if abs(tx-hx)<.30 and abs(ty-hy)<.25:
  c=site(tx0,ty0,1,4,2.4,lo+1);_,tx,ty,tl=c
 trees.append((nm,tx,ty,tl));pads.append((tx,ty,.105,.095,ZB+STEP*tl))
def pz(x,y,z0):
 for (px,py,rx,ry,pp) in pads:
  if abs(x-px)<=rx and abs(y-py)<=ry:return pp
 return z0
TZ=[[0.]*NX for _ in range(NY)]
tm=MB()
for j in range(NY):
 for i in range(NX):
  x,y=XG[i],YG[j];z=pz(x,y,tz(x,y))
  if 0<i<NX-1 and 0<j<NY-1:
   z+=rng.uniform(-.0045,.0035);x+=rng.uniform(-.0035,.0035);y+=rng.uniform(-.0035,.0035)
  else:z=ZB
  tm.v.append((x,y,z));TZ[j][i]=z
for j in range(NY-1):
 for i in range(NX-1):
  a=j*NX+i;zs=(TZ[j][i],TZ[j][i+1],TZ[j+1][i+1],TZ[j+1][i])
  tm.f.append((a,a+1,a+NX+1,a+NX));tm.m.append(1 if max(zs)-min(zs)>.042 else 0)
for j in range(NY-1):
 for i in (0,NX-1):
  a=j*NX+i;b=a+NX
  tm.poly([tm.v[a],tm.v[b],(tm.v[b][0],tm.v[b][1],Z0-.002),(tm.v[a][0],tm.v[a][1],Z0-.002)],1,want=((-1,0,0) if i==0 else (1,0,0)))
for i in range(NX-1):
 for j in (0,NY-1):
  a=j*NX+i;b=a+1
  tm.poly([tm.v[a],tm.v[b],(tm.v[b][0],tm.v[b][1],Z0-.002),(tm.v[a][0],tm.v[a][1],Z0-.002)],1,want=((0,-1,0) if j==0 else (0,1,0)))
terrain=tm.obj('Hill / terraced heightfield',[soil,stone]);boxuv(terrain,.45)
# a scatter of stones proud of the retaining walls
st=MB();done=0;tries=0
while done<72 and tries<8000:
 tries+=1;i=rng.randrange(2,NX-3);j=rng.randrange(2,NY-3)
 zs=(TZ[j][i],TZ[j][i+1],TZ[j+1][i+1],TZ[j+1][i])
 if max(zs)-min(zs)<=.045:continue
 x=XG[i]+.5*(XG[1]-XG[0]);y=YG[j]+.5*(YG[1]-YG[0])
 zl_,zh_=min(zs),max(zs)
 dx=raw(x+.01,y)-raw(x-.01,y);dy=raw(x,y+.01)-raw(x,y-.01)
 ln=math.hypot(dx,dy) or 1.
 st.box((x-dx/ln*rng.uniform(.008,.016),y-dy/ln*rng.uniform(.008,.016),rng.uniform(zl_+.010,zh_-.016)),(rng.uniform(.030,.088),rng.uniform(.016,.024),rng.uniform(.012,.030)),0,(rng.uniform(-.13,.13),0,rng.uniform(-.18,.18)))
 done+=1
o=st.obj('Hill / dry-stone facing',[stone2]);boxuv(o,.5)
# --- olive trees: short gnarled forks under dense, slightly flattened canopies --
ICO1=ico(2)         # 42-vertex icosphere: rounded at poster scale
def flobe(mb,c,rad,mi,rot=(0,0,0)):
 e=Euler(rot).to_matrix();mb.add([tuple(e@Vector((p[0]*rad[0],p[1]*rad[1],p[2]*rad[2])))+(c[0],c[1],c[2]) for p in ICO1[0]],ICO1[1],mi)
def olive(name,x,y,lv,h,spread,lean,seed):
 zb=ZB+STEP*lv
 r=random.Random(seed);br=.066*(h/.60)**.5
 pts=[(x,y,zb-.030),(x+lean*.022,y+.016,zb+h*.13),(x+lean*.052,y-.016,zb+h*.25),(x+lean*.034,y+.010,zb+h*.36)]
 lines=[(pts,[br*1.75,br*1.20,br*.90,br*.66])]
 for sx,sy in ((-1,-.5),(1,.2),(.3,1)):
  lines.append(([(x,y,zb-.026),(x+sx*.095,y+sy*.065,zb+.008),(x+sx*.135,y+sy*.100,zb-.012)],[br*.62,br*.38,.008]))
 cx=x+lean*.040;cy=y;cz=zb+h*.58
 gc=[0,1,2,1,0,2,1,0,1,2]
 clumps=[(0.,0.,.10,1.05),(-.60,.08,-.08,.70),(.62,-.14,.0,.66),(-.05,-.55,-.12,.58),(.34,.50,.02,.60)]
 lob=[]
 for ci,(ox,oy,oz,cs) in enumerate(clumps):
  cxx=cx+ox*spread;cyy=cy+oy*spread;czz=cz+oz*spread*1.6
  for k in range(5):
   a=r.uniform(0,6.283);rr=spread*cs*.34*r.random()**.5
   rad=spread*cs*r.uniform(.30,.44)
   bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1.,location=(cxx+rr*math.cos(a),cyy+rr*math.sin(a)*.9,czz+r.uniform(-.34,.34)*spread*cs))
   q=bpy.context.object;q.scale=(rad*r.uniform(.86,1.46),rad*r.uniform(.80,1.18),rad*.60);q.rotation_euler=(r.uniform(-.26,.26),r.uniform(-.26,.26),r.uniform(0,3.1))
   select(q);bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
   for f in q.data.polygons:f.use_smooth=True
   q.data.materials.append(leafm[gc[(ci*5+k)%3]]);lob.append(q)
  if ci<5:lines.append(([(x+lean*.03,y+.004,zb+h*.30),(cxx,cyy,czz-.03)],[br*.52,.012]))
 tr=tubes('Olive / trunk '+name,lines,bark)
 bpy.ops.object.select_all(action='DESELECT')
 for q in lob:q.select_set(True)
 bpy.context.view_layer.objects.active=lob[0];bpy.ops.object.join()
 co=bpy.context.object;co.name='Olive / canopy '+name;bpy.ops.object.shade_smooth();parent(co,lid)
 return tr,co
olive('A',trees[0][1],trees[0][2],trees[0][3],.70,.250,-1,11)
olive('B',trees[1][1],trees[1][2],trees[1][3],.60,.215,1,23)
olive('C',trees[2][1],trees[2][2],trees[2][3],.64,.210,1,37)
olive('D',trees[3][1],trees[3][2],trees[3][3],.52,.180,-1,41)
olive('E',trees[4][1],trees[4][2],trees[4][3],.48,.166,1,53)
# --- stone house: ashlar courses, parapet, dome, arched timber door, window ----
timber=mat('House / oak door',(.30,.175,.072),.54)
hw=.52;hd=.330;roof=hz+.375;y0=hy-hd/2
cube('House / foundation',(hx,hy,hz-.010),(hw+.045,hd+.045,.075),stone2,lid,.008)
w_=cube('House / walls',(hx,hy,hz+.185),(hw,hd,.370),house_stone,lid,.012);boxuv(w_,.52)
courses=MB()
for zc in (hz+.085,hz+.175,hz+.265):
 courses.box((hx,y0-.005,zc),(hw,.012,.019),0)
 courses.box((hx-hw/2-.005,hy,zc),(.012,hd,.019),0)
 courses.box((hx+hw/2+.005,hy,zc),(.012,hd,.019),0)
 for j in range(6):
  jx=hx-hw/2+.046+j*.098+(0 if zc<hz+.1 else .049)
  if jx<hx+hw/2-.025:
   courses.box((jx,y0-.006,zc+.024),(.009,.009,.034),1)
   courses.box((hx-hw/2-.006,jx,zc+.024),(.009,.009,.034),1)
o=courses.obj('House / ashlar courses',[stone2,stone]);boxuv(o,.5)
cube('House / roof slab',(hx,hy,hz+.393),(hw+.055,hd+.055,.036),stone,lid,.006)
par=MB()
for sx in (-1,1):par.box((hx+sx*(hw/2+.027),hy,hz+.432),(.018,hd+.055,.044),0)
for sy in (-1,1):par.box((hx,hy+sy*(hd/2+.027),hz+.432),(hw+.055,.018,.044),0)
o=par.obj('House / roof parapet',[stone]);boxuv(o,.5)
bpy.ops.mesh.primitive_uv_sphere_add(segments=28,ring_count=14,radius=.100,location=(hx+hw*.19,hy+hd*.14,roof+.036));d=bpy.context.object;d.name='House / dome';d.data.materials.append(limestone);d.scale=(1,1,1.05);select(d);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);parent(d,lid)
bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=.082,depth=.026,location=(hx+hw*.19,hy+hd*.14,roof+.012));dr=bpy.context.object;dr.name='House / dome drum';dr.data.materials.append(stone);parent(dr,lid)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=.016,location=(hx+hw*.19,hy+hd*.14,roof+.140));f=bpy.context.object;f.name='House / dome finial';f.data.materials.append(gold);parent(f,lid)
cube('House / door reveal',(hx-.055,y0-.003,hz+.120),(.196,.014,.248),dark,lid,.002)
planks=MB()
for k in range(4):
 planks.box((hx-.055-.057+k*.038,y0-.014,hz+.114),(.038,.014,.222),0)
planks.box((hx-.055,y0-.021,hz+.160),(.013,.007,.034),1)
o=planks.obj('House / door planks',[timber,stone2]);boxuv(o,.3)
bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=.086,depth=.016,location=(hx-.055,y0-.008,hz+.240),rotation=(math.pi/2,0,0));a=bpy.context.object;a.name='House / door arch head';a.data.materials.append(timber);parent(a,lid)
vous=MB()
for k in range(9):
 ang=-math.pi/2+math.pi*(k+.5)/9;rr=.096
 vous.box((hx-.055+rr*math.cos(ang),y0-.014,hz+.240+rr*math.sin(ang)),(.048,.030,.034),0,(0,ang+math.pi/2,0))
vous.box((hx-.055-.116,y0-.012,hz+.140),(.034,.034,.196),1);vous.box((hx-.055+.116,y0-.012,hz+.140),(.034,.034,.196),1)
o=vous.obj('House / door surround',[limestone,stone]);boxuv(o,.4)
cube('House / threshold',(hx-.055,y0-.050,hz+.010),(.216,.084,.046),stone2,lid,.004)
cube('House / step',(hx-.055,y0-.084,hz+.0),(.246,.110,.020),stone,lid,.004)
cube('House / window reveal',(hx+.125,y0-.004,hz+.245),(.100,.012,.094),dark,lid,.002)
wb=MB()
for k in range(4):wb.box((hx+.125-.029+k*.019,y0-.013,hz+.245),(.017,.011,.084),0)
wb.box((hx+.125,y0-.015,hz+.208),(.104,.026,.014),1);wb.box((hx+.125,y0-.015,hz+.284),(.112,.028,.016),1)
o=wb.obj('House / window shutter',[timber,stone]);boxuv(o,.3)
bpy.ops.mesh.primitive_uv_sphere_add(segments=18,ring_count=10,radius=.045,location=(hx+.148,y0-.068,hz+.052));j=bpy.context.object;j.name='House / water jar';jm=mat('House / fired clay',(.26,.070,.026),.72);j.data.materials.append(jm);j.scale=(1,1,1.18);select(j);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);parent(j,lid)
bpy.ops.mesh.primitive_cylinder_add(vertices=14,radius=.017,depth=.045,location=(hx+.148,y0-.068,hz+.106));jn=bpy.context.object;jn.name='House / jar neck';jn.data.materials.append(jm);parent(jn,lid)
# --- boulders and rubble on the terraces ---------------------------------------
bl=[]
for _ in range(7):
 x=rng.uniform(-1.35,1.35);y=rng.uniform(-.95,.95)
 s=rng.uniform(.050,.085);sy_=rng.uniform(.8,1.1);rx=rng.uniform(-.3,.3);ry=rng.uniform(-.3,.3);rz=rng.uniform(0,3)
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=1.,location=(x,y,pz(x,y,tz(x,y))+s*.22))
 q=bpy.context.object;q.scale=(s,s*sy_,s*.55);q.rotation_euler=(rx,ry,rz)
 select(q);bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
 q.data.materials.append(stone2);bl.append(q)
bpy.ops.object.select_all(action='DESELECT')
for q in bl:q.select_set(True)
bpy.context.view_layer.objects.active=bl[0];bpy.ops.object.join()
o=bpy.context.object;o.name='Hill / boulders';bpy.ops.object.shade_smooth();boxuv(o,.6);parent(o,lid)
# --- brass ball feet under the body, and body ornaments kept static ------------
for fx in (-1,1):
 for fy in (-1,1):
  bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=.086,location=(fx*1.60,fy*.96,.070))
  f=bpy.context.object;f.name='Foot / brass';f.scale=(1,1,.88);f.data.materials.append(gold)
  select(f);bpy.ops.object.transform_apply(location=False,rotation=True,scale=True);bpy.ops.object.shade_smooth()
for ob in bpy.data.objects:
 if ob.name.startswith(('Keffiyeh','Tatreez')) and ob.parent is not None:
  mw=ob.matrix_world.copy();ob.parent=None;ob.matrix_world=mw
ru=MB()
for _ in range(14):
 x=rng.uniform(-1.45,1.45);y=rng.uniform(-1.0,1.0)
 s=rng.uniform(.018,.034);ru.box((x,y,pz(x,y,tz(x,y))+s*.35),(s,s*rng.uniform(.7,1.2),s*.7),0,(0,rng.uniform(0,1.5),rng.uniform(0,6.28)))
o=ru.obj('Hill / rubble',[stone]);boxuv(o,.6)
# every lid scene part must travel with the lid
for o in bpy.data.objects:
 if o.name.startswith(('Hill /','Olive /','House /')) and o.parent!=lid:parent(o,lid)
