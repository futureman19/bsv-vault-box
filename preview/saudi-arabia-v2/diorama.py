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

def rod(n,a,b,r,m): return tube(n,[a,b],[r,r],m,sides=8)
def smooth(o):
 for f in o.data.polygons:f.use_smooth=True
 return o
def grid(n,nx,ny,fn,m):
 vs=[fn(i/nx,j/ny) for i in range(nx+1) for j in range(ny+1)];faces=[]
 for i in range(nx):
  for j in range(ny):
   a=i*(ny+1)+j;faces.append((a,a+ny+1,a+ny+2,a+1))
 return smooth(mesh(n,vs,faces,m))

sand=mat('Dunes / amber sand',(.77,.414,.102),.78);oil=mat('Obsidian oil',(.006,.007,.005),.105,.36);brass=mat('Pump / burnished brass',(.53,.312,.073),.26,.78);iron=mat('Pump / patinated bronze',(.082,.091,.054),.38,.68)
cube('Dune / beveled desert tablet',(0,0,1.989),(3.50,2.12,.05),sand,lid,.019)
def center(x):return -.20+.27*math.sin(2.7*x+.55)+.07*math.sin(5*x)
def width(x):return .145+.03*math.cos(3*x)
for sign in [-1,1]:
 def bank(u,v):
  x=-1.72+3.44*u; c=center(x);edge=c+sign*width(x);outer=sign*1.024;v=v if sign==1 else 1-v;y=edge+(outer-edge)*v
  crest=.48+.14*math.sin(3*x+sign);d=v/crest if v<crest else (1-v)/(1-crest);h=(.16+.10*math.sin(2.4*x+sign)+(.11 if sign==1 else 0))*max(0,d)**1.5*max(0,math.sin(math.pi*u))**.45
  return (x,y,2.014+h+.003*math.sin(25*x+19*y)*max(0,d))
 grid('Dune / windward ridge',64,18,bank,sand)
grid('Oil / winding channel',72,4,lambda u,v:(x:=-1.72+3.44*u,center(x)+(2*v-1)*width(x),2.016+.009*math.sin(math.pi*v)),oil)
# Central machinery on a sandstone footing set into the north bank.
x=.42;y=.49;z=2.29
cube('Pump / stone footing',(x,y,2.145),(1.29,.49,.29),sand,lid,.035)
for yy in [y-.16,y+.16]:
 cube('Pump / skid',(x,yy,z+.021),(1.18,.064,.065),iron,lid,.008)
 for xx in [x-.25,x+.16]:rod('Pump / Samson post',(xx,yy,z+.035),(x-.04,y+(yy-y)*.55,z+.57),.034,brass)
 rod('Pump / crossbrace',(x-.18,yy,z+.17),(x+.07,yy,z+.32),.018,iron)
rod('Pump / fulcrum',(x-.04,y-.14,z+.56),(x-.04,y+.14,z+.56),.061,iron)
rod('Pump / walking beam',(x-.48,y,z+.69),(x+.51,y,z+.45),.051,brass)
# Curved asymmetric cast horsehead, not a sphere.
profile=[(-.48,.74),(-.59,.70),(-.64,.58),(-.64,.46),(-.59,.36),(-.51,.37),(-.47,.52),(-.43,.69)]
vs=[(x+a,y+b,z+c) for b in [-.056,.056] for a,c in profile];N=len(profile);mesh('Pump / crescent horsehead',vs,[tuple(range(N)),tuple(reversed(range(N,2*N)))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)],brass)
rod('Pump / polished sucker rod',(x-.60,y,z+.42),(x-.60,y,z+.015),.013,brass)
cube('Pump / gear case',(x+.34,y,z+.13),(.26,.21,.23),iron,lid,.035)
for ss in [-1,1]:
 yy=y+ss*.13;egg('Pump / crank counterweight',(x+.38,yy,z+.18),(.14,.035,.097),brass);rod('Pump / pitman',(x+.44,yy,z+.23),(x+.49,y+ss*.046,z+.45),.021,brass)
for k in range(6):cube('Pump / cooling fin',(x+.28+k*.025,y,z+.25),(.012,.17,.03),brass,lid,.002)
