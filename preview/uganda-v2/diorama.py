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
cloth=mat('Painted barkcloth',(.8,.6,.4),.35);maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5


z0=1.976
def land(n,x,y,a,b,z,h,m):return ring(n,x,y,a,b,[(.96,z),(1,z+.012),(.94,z+h)],m,48,.05)
leaf=[mat('Canopy / '+str(i),c,.81) for i,c in enumerate([(.045,.18,.071),(.09,.28,.095),(.17,.34,.09),(.028,.12,.06)])];bark=mat('Trunk',(.14,.066,.023),.8)
def tree(x,y,z,h,r,i):
 tube('Forest / branching trunk',[(x+.022,y,z),(x,y,z+h*.65),(x+.04,y,z+h*.9)],[r*.25,r*.14,r*.08],bark,sides=7)
 for j in range(3):
  a=j*2.17+i;dx=r*.45*math.cos(a);dy=r*.47*math.sin(a);egg('Forest / crown',(x+dx,y+dy,z+h*(.86+.07*j)),(r*(.72+.07*j),r*.78,r*(.52+.06*j)),leaf[(i+j//2)%4])

blue=mat('Lake blue',(.021,.22,.39),.18);shallow=mat('Lake shoal',(.085,.40,.49),.24);moss=mat('Forest floor',(.12,.22,.066));stone=mat('Trail stone',(.22,.20,.142));fur=mat('Gorilla / umber black fur',(.046,.042,.04),.76);silver=mat('Gorilla / silver saddle',(.20,.209,.192),.78);face=mat('Gorilla / facial skin',(.075,.072,.066),.69);black=mat('Gorilla / eye and nostril',(.009,.008,.006),.32);amber=mat('Gorilla / amber iris',(.33,.19,.066),.33)
land('Lake / shallow margin',.12,.035,1.58,.94,z0,.034,shallow);land('Lake / deep inlet',.15,.035,1.48,.83,2.009,.015,blue)
land('Forest / peninsula',-.45,.08,1.13,.68,2.015,.105,moss);land('Forest / canopy island',.98,.48,.55,.38,2.014,.07,moss)
for i,(x,y,h,r) in enumerate([(-1.22,.28,.44,.20),(-.94,.48,.63,.24),(-.58,.60,.72,.22),(-.11,.52,.66,.24),(.28,.34,.56,.21),(.82,.52,.49,.22),(1.10,.61,.67,.21),(1.32,.42,.52,.20)]):tree(x,y,2.08 if i>=5 else 2.11,h,r,i)
# Adult knuckle-walking pose, mass carried forward through long arms.
x,y=-.51,-.24
def g(n,dx,dy,zz,dim,m=fur,rot=0):return egg('Gorilla / '+n,(x+dx,y+dy,zz),dim,m,rot=rot)
g('barrel torso',.02,.05,2.49,(.35,.285,.314));g('silver saddle',.075,.16,2.55,(.325,.202,.235),silver);g('shoulder mantle',0,-.06,2.64,(.405,.243,.226));g('sagittal crown',-.036,-.24,2.79,(.219,.199,.234));g('face plane',-.036,-.378,2.741,(.177,.099,.164),face);g('muzzle',-.033,-.439,2.685,(.141,.074,.087),face);g('wide nose',-.035,-.491,2.73,(.089,.037,.051),fur)
for sign in [-1,1]:
 g('nostril',-.033+.046*sign,-.522,2.732,(.022,.009,.012),black);g('iris',-.036+sign*.082,-.462,2.789,(.031,.014,.025),amber);g('pupil',-.036+sign*.082,-.472,2.789,(.016,.009,.018),black);g('brow',-.036+sign*.079,-.433,2.823,(.105,.047,.046),fur,-sign*.13);g('ear',-.036+sign*.192,-.254,2.75,(.042,.049,.064),face)
 g('deltoid',sign*.292,-.078,2.57,(.172,.168,.195));g('upper arm',sign*.36,-.113,2.44,(.136,.141,.206),fur,sign*.28);g('forearm',sign*.426,-.192,2.296,(.109,.133,.161),fur,sign*.20);g('knuckles',sign*.452,-.232,2.163,(.109,.125,.065),face)
 g('haunch',sign*.205,.207,2.35,(.152,.184,.209));g('hind foot',sign*.216,.213,2.173,(.128,.178,.071),face)
for i in range(8):
 a=i*.58+.6;egg('Forest / shoreline stone',(.98+.51*math.cos(a),.48+.33*math.sin(a),2.075),(.088,.056,.05),stone)
