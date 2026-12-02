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
cloth=mat('Tulip lustre porcelain',(.31,.19,.06),.23,.58);maptex(cloth,'band.png','Base Color')
for sy in [-1,1]:
 o=cube('Sash / long decorative band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end decorative band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5

istone=mat('Warm limestone',(.75,.61,.43),.59);red=mat('Oxblood copper roof',(.39,.067,.042),.37,.19);iron=mat('Patinated suspension iron',(.044,.109,.088),.30,.48);water=mat('Glazed Danube',(.026,.225,.35),.19,.36);glass=mat('Lancet shadows',(.042,.092,.101));rib=mat('Gilt roof ribs',(.69,.37,.092),.30,.61)
ring('Danube / river enamel',0,-.38,1.58,.64,[(1,1.971),(.985,2.019)],water,N=64,irreg=.025)
cube('Parliament / quay',(0,.43,2.024),(2.89,.61,.109),istone,lid,.043)
cube('Parliament / long river facade',(0,.46,2.227),(2.63,.43,.31),istone,lid,.017)
for s in [-1,1]:
 x=s*.83;vs=[(x+a,.46+b,z) for a in [-.49,.49] for b,z in [(-.25,2.37),(0,2.55),(.25,2.37)]];mesh('Parliament / pitched wing',vs,[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],red)
 for j in range(7):
  xx=s*(.40+.137*j);cube('Parliament / pointed window',(xx,.237,2.24),(.068,.015,.14),glass,lid,.008);tube('Parliament / lancet',[(xx-.04,.224,2.28),(xx,.224,2.337),(xx+.04,.224,2.28)],[.008]*3,rib,sides=6)
 for xx in [s*.34,s*1.23]:
  for yy in [.25,.64]:ring('Parliament / pinnacle',xx,yy,.07,.07,[(1,2.32),(1,2.49),(.75,2.52),(.10,2.71)],istone,N=8,irreg=0)
ring('Parliament / drum',0,.46,.34,.32,[(1,2.31),(1,2.53),(.93,2.61)],istone,N=16,irreg=0)
levels=[(1,2.57),(.98,2.67),(.86,2.80),(.65,2.93),(.37,3.028),(.14,3.073)]
ring('Parliament / copper dome',0,.46,.345,.325,levels,red,N=32,irreg=0)
for j in range(12):
 a=j*math.tau/12;tube('Parliament / dome rib',[(s*.347*math.cos(a),.46+s*.329*math.sin(a),z) for s,z in levels],[.009]*len(levels),rib,sides=6)
ring('Parliament / lantern',0,.46,.055,.055,[(1,3.057),(1,3.115),(.56,3.142),(.085,3.21)],rib,N=10,irreg=0)
cube('Chain / road deck',(0,-.45,2.185),(2.74,.22,.064),iron,lid,.012)
for x in [-1.35,1.35]:cube('Chain / abutment',(x,-.45,2.090),(.20,.38,.219),istone,lid,.019)
for x in [-.77,.77]:
 cube('Chain / river pier',(x,-.45,2.081),(.21,.48,.209),istone,lid,.024)
 for y in [-.63,-.27]:cube('Chain / gate pier',(x,y,2.339),(.16,.091,.37),istone,lid,.012)
 cube('Chain / portal lintel',(x,-.45,2.548),(.19,.48,.09),istone,lid,.013);cube('Chain / tower cap',(x,-.45,2.61),(.21,.49,.043),rib,lid,.009)
for y in [-.581,-.319]:
 for a,b in [(-1.37,-.77),(-.77,.77),(.77,1.37)]:
  pts=[]
  for j in range(13):
   t=j/12;x=a+(b-a)*t;z=(2.232 if a< -1 else 2.576)*(1-t)+(2.232 if b>1 else 2.576)*t-(.21 if a==-.77 else .06)*4*t*(1-t);pts.append((x,y,z))
   if j in [2,4,6,8,10]:tube('Chain / suspended rod',[(x,y,2.202),(x,y,z)],[.0075,.0075],iron,sides=6)
  tube('Chain / suspension chain',pts,[.015]*13,iron,sides=7)
