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
cloth=mat('Cobalt zellige',(.8,.6,.4),.35);maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5

stone=mat('El Djem warm limestone',(.65,.45,.25));pale=mat('Sunlit cornice',(.81,.66,.43));sand=mat('Ochre arena',(.59,.42,.23));z0=1.976
cx,cy=0.57,.44;rx,ry=.86,.49
ring('Arena / arena',cx,cy,rx,ry,[(1.04,z0-.003),(1.04,2.015)],sand,64,0)
# Wall sections have solid piers and open round-headed bays, not painted windows.
for i in range(18):
 a0=i*math.tau/18
 for k in range(1+(i<12)+(1<i<8)):
  z=2.015+.221*k;vs=[];fs=[]
  for j in range(13):
   t=j/12;ang=a0+t*math.tau/18;u=(t-.5)/.365;low=z+(.084+.085*math.sqrt(max(0,1-u*u)) if abs(u)<1 else 0)
   for sc,h in [(1,low),(1,z+.221),(.88,z+.221),(.88,low)]:vs.append((cx+rx*sc*math.cos(ang),cy+ry*sc*math.sin(ang),h))
  for j in range(12):
   for a in range(4):b=(a+1)%4;fs.append((4*j+a,4*j+4+a,4*j+4+b,4*j+b))
  fs.extend([(0,1,2,3),(51,50,49,48)]);mesh('Arena / arcade bay',vs,fs,stone)
  pts=[(cx+rx*math.cos(a0+j*math.tau/72),cy+ry*math.sin(a0+j*math.tau/72),z+.215) for j in range(5)];tube('Arena / cornice',pts,[.019]*5,pale,sides=6)
plaster=mat('Chalk white plaster',(.93,.92,.87));blue=mat('Sidi cobalt',(.014,.083,.37),.33);edge=mat('Ultramarine jamb',(.014,.046,.19));leaf=mat('Olive leaf',(.23,.30,.085));twig=mat('Olive twig',(.24,.16,.054));fruit=mat('Black olives',(.045,.053,.026));x=-.65;y=-.27
cube('Gateway / white facade',(x,y,2.45),(1.16,.32,.948),plaster,lid,.024);cube('Gateway / crown',(x,y,2.925),(1.24,.37,.065),plaster,lid,.013)
for j in range(3):cube('Gateway / limestone step',(x,-.58+j*.07,1.998+j*.032),(.9-j*.025,.36-j*.035,.05+j*.022),pale,lid,.01)
# Extruded round-headed closed door and contrasting voussoirs.
def doorway(n,r,bottom,spring,Y,depth,m):
 pts=[(-r,bottom),(r,bottom)]+[(r*math.cos(j*math.pi/24),spring+r*math.sin(j*math.pi/24)) for j in range(25)];N=len(pts);v=[(x+a,Y+b,h) for b in [0,depth] for a,h in pts];return mesh(n,v,[tuple(range(N)),tuple(reversed(range(N,2*N)))]+[(j,j+N,(j+1)%N+N,(j+1)%N) for j in range(N)],m)
doorway('Gateway / arch surround',.39,2.06,2.45,-.448,.025,edge);doorway('Gateway / double door',.30,2.062,2.45,-.468,.021,blue)
for s in [-1,1]:cube('Gateway / pilaster',(x+s*.36,-.463,2.25),(.083,.048,.42),pale,lid,.008)
for i in range(13):
 a=(i+.04)*math.pi/13;b=(i+.96)*math.pi/13;v=[(x+r*math.cos(t),Y,2.45+r*math.sin(t)) for Y in [-.483,-.448] for r,t in [(.315,a),(.398,a),(.398,b),(.315,b)]];mesh('Gateway / arch stone',v,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],plaster if i%2 else pale)
cube('Gateway / door meeting stile',(x,-.472,2.40),(.012,.01,.67),edge,lid,.002)
for s in [-1,1]:
 for j in range(7):
  h=2.17+j*.061;u=.14+.07*math.sin(j*.93);egg('Gateway / brass stud',(x+s*u,-.48,h),(.014,.011,.014),gold)
 egg('Gateway / handle',(x+s*.044,-.48,2.37),(.022,.018,.022),gold)
# Low side wall and cobalt shutter, separate from main focal doorway.
cube('Gateway / garden wall',(-1.38,-.18,2.21),(.40,.26,.47),plaster,lid,.02);cube('Gateway / shutter',(-1.38,-.318,2.23),(.22,.025,.28),blue,lid,.009)
for j in range(5):cube('Gateway / shutter slat',(-1.38,-.338,2.13+j*.044),(.21,.021,.014),edge,lid,.004)
pts=[(.29+.19*j,-.74+.026*j+.008*j*j,2.015+.024*j) for j in range(7)];tube('Olive / branch',pts,[.031-.003*j for j in range(7)],twig)
for j in range(1,7):
 X,Y,Z=pts[j];
 for sign in [-1,1]:
  X1=X+(.095 if sign==1 else .046);Y1=Y+.12*sign;Z1=Z+.043;tube('Olive / petiole',[(X,Y,Z),(X1,Y1,Z1)],[.012,.008],twig);o=egg('Olive / lance leaf',(X1+.047,Y1+.055*sign,Z1+.023),(.116,.036,.021),leaf);o.rotation_euler.z=sign*.84
 if j%2:egg('Olive / fruit',(X,Y-.032,Z+.016),(.041,.034,.049),fruit)
