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
cloth=mat('Gilt arabesque',(.8,.6,.4),.35);maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5

stone=mat('Travertine',(.68,.52,.34));pale=mat('Limestone cornice',(.91,.78,.56));tile=mat('Florentine tile',(.51,.105,.04));green=mat('Cypress needles',(.045,.135,.048));sand=mat('Arena sand',(.52,.33,.15));bark=mat('Cypress bark',(.15,.075,.032));z0=1.976
cx,cy=-.69,-.17;rx,ry=.90,.59
ring('Colosseum / arena',cx,cy,rx,ry,[(1.04,z0-.003),(1.04,2.015)],sand,64,0)
# Wall sections have solid piers and open round-headed bays, not painted windows.
for i in range(18):
 a0=i*math.tau/18
 for k in range(1+(i<10)):
  z=2.015+.265*k;vs=[];fs=[]
  for j in range(13):
   t=j/12;ang=a0+t*math.tau/18;u=(t-.5)/.365;low=z+(.108+.104*math.sqrt(max(0,1-u*u)) if abs(u)<1 else 0)
   for sc,h in [(1,low),(1,z+.265),(.88,z+.265),(.88,low)]:vs.append((cx+rx*sc*math.cos(ang),cy+ry*sc*math.sin(ang),h))
  for j in range(12):
   for a in range(4):b=(a+1)%4;fs.append((4*j+a,4*j+4+a,4*j+4+b,4*j+b))
  fs.extend([(0,1,2,3),(51,50,49,48)]);mesh('Colosseum / arcade bay',vs,fs,stone)
  pts=[(cx+rx*math.cos(a0+j*math.tau/72),cy+ry*math.sin(a0+j*math.tau/72),z+.26) for j in range(5)];tube('Colosseum / cornice',pts,[.019]*5,pale,sides=6)
x,y=.70,.18
levels=[(1,2.32),(.98,2.41),(.88,2.52),(.66,2.66),(.39,2.78),(.16,2.87)]
ring('Duomo / octagonal drum',x,y,.43,.43,[(.99,z0),(1,2.32)],pale,8,0);ring('Duomo / tiled cupola',x,y,.44,.44,levels,tile,8,0)
for i in range(8):
 a=i*math.tau/8;tube('Duomo / marble rib',[(x+.441*s*math.cos(a),y+.441*s*math.sin(a),h) for s,h in levels],[.015]*len(levels),pale,sides=7)
ring('Duomo / lantern',x,y,.076,.076,[(1,2.86),(1,2.98),(.5,3.035)],pale,8,0);egg('Duomo / gilt finial',(x,y,3.05),(.032,.032,.038),gold)
for x,y,h in [(-1.48,.54,.49),(-1.24,.72,.64),(1.38,-.29,.56),(1.54,.03,.72),(1.31,.59,.60)]:
 ring('Cypress / trunk',x,y,.038,.038,[(1,z0),(1,2.13)],bark,8,0);ring('Cypress / crown',x,y,.105,.105,[(.30,2.06),(.89,2.14),(1,2.06+.47*h),(.68,2.06+.76*h),(.08,2.06+h)],green,11,.036)
for sy in (-1,1):
 for sign in (-1,1):
  pts=[(sign*(.25+i*.034),sy*1.251,.78+.094*math.sin(i*.31)) for i in range(42)];tube('Venetian / gold inlay',pts,[.011]*len(pts),gold,None,6)
