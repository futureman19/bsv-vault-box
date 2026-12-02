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
def lathe(n,x,y,z,profile,m,N=24,flutes=False,jag=None):
 vs=[];fs=[]
 for k,(h,r) in enumerate(profile):
  for j in range(N):
   t=j*math.tau/N;rr=r*(.91 if flutes and j%2 else 1);vs.append((x+rr*math.cos(t),y+rr*math.sin(t),z+h+(jag[j] if jag and k==len(profile)-1 else 0)))
 for i in range(len(profile)-1):
  for j in range(N):a=i*N+j;b=i*N+(j+1)%N;fs.append((a,b,b+N,a+N))
 k=len(vs)-N;fs.extend([tuple(reversed(range(N))),tuple(range(k,k+N))]);o=mesh(n,vs,fs,m)
 for f in o.data.polygons[:-2]:f.use_smooth=not flutes
 return o

ivory=mat('Nacre ivory',(.92,.82,.67),.22,.21); dark=mat('Obsidian',(.028,.021,.023),.34); maroon=mat('Garnet enamel',(.24,.016,.044),.25,.36);sand=mat('Sandstone',(.69,.46,.23),.63);glass=mat('Sea glass',(.085,.31,.34),.24,.5); silver=mat('Brushed platinum',(.53,.61,.62),.32,.55)

# Three radial buttresses retreat in sequence around the spire.
x=.55;y=.33;z=1.976
for i in range(9):
 for j in range(3):
  t=math.tau*j/3+.32;length=.44*(1-(i+j*.20)/10);w=.112*(1-i/12);h=.145
  a=cube('Burj / setback wing',(x+length*.43*math.cos(t),y+length*.43*math.sin(t),z+h*(i+.5)),(length,w*2,h+.002),silver if j!=1 else glass,lid,.015);a.rotation_euler.z=t
lathe('Burj / tapering spire',x,y,z,[(0,.12),(1.24,.076),(1.39,.056),(1.44,.043),(1.57,.035),(1.75,.007)],silver)
# Low lacquer lagoon; sculpted fronds, not a printed palm.
X=-.68;Y=-.19
egg('Palm / lagoon',(X,Y,1.99),(.81,.77,.073),glass);tube('Palm / trunk',[(X,Y-.64,2.036),(X,Y-.25,2.060),(X,Y+.45,2.054)],[.066,.062,.032],sand)
for j in range(8):
 yy=Y-.37+j*.102;L=.20+.40*math.sin((j+1)*math.pi/10)
 for sg in [-1,1]:tube('Palm / frond',[(X,yy,2.061),(X+sg*L*.50,yy+.13,2.052),(X+sg*L,yy+.18-.015*j,2.045)],[.041,.038,.012],ivory)
pts=[(X+.73*math.cos(t),Y+.68*math.sin(t),2.029) for t in [math.radians(-46+i*272/42) for i in range(43)]];tube('Palm / crescent',pts,[.045]*len(pts),sand)
# Golden mashrabiya gallery panels at each lid end. Diamonds remain open over teal enamel.
for sg in [-1,1]:
 X=sg*1.59;cube('Screen / enamel backing',(X,0,1.985),(.29,1.63,.031),glass,lid,.015)
 for j in range(7):
  Y=-.68+j*.22;pts=[(X,Y-.11,2.004),(X+.112,Y,2.004),(X,Y+.11,2.004),(X-.112,Y,2.004),(X,Y-.11,2.004)];tube('Screen / interlaced diamond',pts,[.017]*5,gold,sides=6)
# Perched falcon faces left, wing coverts taper into dark flight feathers.
X=1.14;Y=-.56;brown=mat('Falcon / umber',(.19,.091,.043),.60); buff=mat('Falcon / buff',(.59,.40,.22),.58)
lathe('Falcon / perch',X,Y,z,[(0,.15),(.05,.14),(.08,.066),(.15,.07),(.18,.144)],sand)
for a in [-1,1]:tube('Falcon / talon',[(X-.065,Y+a*.05,2.16),(X,Y+a*.05,2.17),(X+.016,Y+a*.05,2.27)],[.019,.023,.023],gold)
egg('Falcon / breast',(X,Y,2.39),(.134,.13,.225),buff,rot=-.24);egg('Falcon / hood',(X-.073,Y,2.58),(.121,.107,.119),brown)
for a in [-1,1]:
 egg('Falcon / eye',(X-.119,Y+a*.088,2.609),(.025,.02,.026),dark);egg('Falcon / folded wing',(X+.045,Y+a*.084,2.38),(.103,.055,.208),brown,rot=-.40)
 for j in range(3):tube('Falcon / primary',[(X-.002+j*.026,Y+a*.129,2.41),(X+.083+j*.021,Y+a*.126,2.26),(X+.14+j*.016,Y+a*.104,2.19)],[.015,.018,.005],buff)
for j in range(3):tube('Falcon / tail feather',[(X+.055,Y+(j-1)*.024,2.28),(X+.23,Y+(j-1)*.049,2.13)],[.046,.02],brown)
tube('Falcon / hooked bill',[(X-.15,Y,2.58),(X-.213,Y,2.561),(X-.209,Y,2.519)],[.044,.028,.004],gold)
