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
cloth=mat('Woven fibre',(.46,.29,.11));maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long woven band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end woven band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5

rock=mat('Weathered sandstone',(.39,.174,.087),.85);strata=mat('Pale sandstone bed',(.56,.30,.151));iron=mat('Ferruginous layer',(.22,.088,.048));forest=mat('Canopy / evergreen',(.046,.196,.084));sprig=mat('Canopy / fern',(.103,.277,.102));water=mat('Potaro / dark running water',(.027,.195,.177),.19);white=mat('Cascade / ivory',(.88,.92,.83),.23);blue=mat('Cascade / silver teal',(.49,.72,.69),.23);fur=mat('Jaguar / tawny coat',(.72,.365,.074));spots=mat('Jaguar / dark rosettes',(.038,.024,.014));cream=mat('Jaguar / muzzle',(.79,.62,.37));
ring('Kaieteur / lower pool',-.42,-.33,1.04,.64,[(1,1.966),(.96,2.045)],water)
# Common outline, stratified irregular vertical face; upper watercourse continues over its lip.
outline=[(-1.52,-.08),(-1.32,-.25),(-.95,-.29),(-.70,-.18),(-.25,-.18),(.04,-.26),(.35,-.14),(.49,.11),(.38,.60),(.17,.79),(-.31,.84),(-.89,.78),(-1.30,.59),(-1.55,.32)]
vs=[];fs=[];N=len(outline);levels=[(1,1.97),(.95,2.14),(.98,2.27),(.96,2.30),(.95,2.43),(.98,2.47),(1,2.64),(1,2.68)]
for k,(scale,z) in enumerate(levels):
 for j,(x,y) in enumerate(outline):
  vs.append((-.5+(x+.5)*scale,y*scale,z+(.013*math.sin(2.2*j+k*.29) if 0<k<6 else 0)))
  if k:a=(k-1)*N+j;b=(k-1)*N+(j+1)%N;fs.append((a,b,b+N,a+N))
fs+=[tuple(range(len(vs)-N,len(vs))),tuple(reversed(range(N)))];o=mesh('Kaieteur / tabletop escarpment',vs,fs,rock);[o.data.materials.append(m) for m in [strata,iron,forest]]
for f in o.data.polygons:f.material_index=3 if f.index==len(fs)-2 else (1 if f.index//N in [2,4] else 2 if f.index//N==0 else 0)
for i in range(31):
 x=random.uniform(-1.25,.20);y=random.uniform(.03,.59)
 if abs(x+.48)<.24:continue
 rad=random.uniform(.08,.145);egg('Kaieteur / rainforest crown',(x,y,2.675),(rad,rad*.83,.094),sprig if i%3==0 else forest)
path=[(-.66,.70,2.685,.16),(-.56,.50,2.689,.14),(-.48,.25,2.69,.17),(-.49,-.05,2.69,.17),(-.49,-.182,2.69,.17),(-.49,-.227,2.65,.17),(-.49,-.28,2.44,.15),(-.48,-.32,2.22,.14),(-.48,-.38,2.049,.19)]
vs=[];fs=[];N=13
for i,(x,y,z,w) in enumerate(path):
 for j in range(N):
  u=2*j/(N-1)-1;vs.append((x+u*w,y+(.009*math.sin(j*2.2) if i>4 else 0),z+.0025*math.cos(j*2)))
  if i and j:a=(i-1)*N+j-1;fs.append((a,a+N,a+N+1,a+1))
o=mesh('Kaieteur / continuous river and drop',vs,fs,water);[o.data.materials.append(m) for m in [white,blue]]
for f in o.data.polygons:f.material_index=(1+(f.index%12 in [1,4,8,11])) if f.index//12>=4 else 0
for i in range(14):egg('Kaieteur / plunge foam',(-.72+i*.037,-.37-.061*math.sin(i*.7),2.05),(.065,.057,.035),white if i%3 else blue)
ring('Kaieteur / jaguar ledge',.93,-.03,.65,.48,[(1,1.97),(.91,2.10),(.81,2.17)],forest,irreg=.054)
def J(n,x,y,z,d,m,rot=0):return egg('Jaguar / '+n,(x,y,z),d,m,rot=rot)
J('barrel',.92,-.13,2.459,(.337,.129,.157),fur);J('shoulder',.721,-.13,2.473,(.157,.139,.185),fur);J('haunch',1.126,-.13,2.447,(.146,.141,.171),fur);J('neck',.663,-.13,2.545,(.14,.118,.13),fur);J('head',.545,-.147,2.589,(.147,.143,.13),fur)
for q in [-1,1]:
 J('ear',.579,-.147+q*.094,2.684,(.053,.043,.061),spots);J('whisker pad',.427,-.147+q*.046,2.556,(.067,.059,.054),cream);J('eye',.465,-.147+q*.099,2.625,(.024,.022,.022),spots)
 for x in [.72,1.13]:
  foot=x+q*(.056 if x<1 else -.064);y=-.13+q*.087;tube('Jaguar / tapered leg',[(x,y,2.45),(x+(.04 if x>1 else -.012),y,2.34),(foot,y,2.27),(foot-.014,y,2.195)],[.069,.067,.043,.036],fur);J('paw',foot-.034,y,2.196,(.068,.047,.034),fur)
J('nose',.383,-.147,2.582,(.033,.044,.026),spots)
tube('Jaguar / curling tail',[(1.18,-.13,2.47),(1.30,-.13,2.46),(1.42,-.11,2.37),(1.52,-.08,2.32),(1.60,-.04,2.35),(1.64,-.035,2.42)],[.056,.052,.044,.036,.026,.019],fur);J('tail tip',1.636,-.035,2.416,(.025,.023,.035),spots)
for j in range(29):
 x=.92+random.uniform(-.25,.24);a=random.uniform(.23,math.pi*1.76);b=math.sqrt(1-((x-.92)/.337)**2);y=-.13+.13*b*math.cos(a);z=2.459+.16*b*math.sin(a)
 for ox,oa in [(-.019,-.065),(.018,-.06),(0,.095)]:J('broken rosette',x+ox,y+.13*b*(math.cos(a+oa)-math.cos(a)),z+.16*b*(math.sin(a+oa)-math.sin(a)),(.016,.014,.016),spots)
