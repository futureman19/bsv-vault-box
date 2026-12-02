def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=14,ring_count=8,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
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

black=mat('Obsidian eyes',(.009,.006,.004),.22);ivory=mat('Tusk ivory',(.81,.68,.47),.4)
def elephant(x,y,z,s,skin,ear,african):
 def pos(a):return tuple(q*s+c for q,c in zip(a,(x,y,z)))
 def ball(n,c,r,m,rot=0):return egg('Elephant / '+n,pos(c),tuple(v*s for v in r),m,rot=rot)
 def limb(n,pts,rs,m):return tube('Elephant / '+n,[pos(c) for c in pts],[r*s for r in rs],m)
 ball('arched body',(0,0,.54),(.54,.27,.35),skin);ball('forehead',(-.47,0,.66),(.245,.237,.27),skin)
 for side in [-1,1]:
  for a in [-.3,.31]:
   delta=side*.053;limb('weight bearing leg',[(a,side*.154,.52),(a+delta,side*.169,.28),(a+delta*1.4,side*.173,.044),(a+delta*1.4-.015,side*.173,-.007)],[.139,.10,.094,.101],skin)
  ball('fan ear',(-.365,side*.214,.65),(.209 if african else .12,.065,.232 if african else .141),ear,-.22)
  ball('eye',(-.598,side*.197,.728),(.029,.016,.026),black)
  limb('curved tusk',[(-.605,side*.125,.56),(-.723,side*.151,.463),(-.838,side*.173,.468),(-.889,side*.179,.511)],[.039,.03,.018,.004],ivory)
 limb('curled trunk',[(-.612,0,.67),(-.687,-.008,.49),(-.708,-.026,.28),(-.803,-.052,.17),(-.90,-.065,.19),(-.94,-.063,.265)],[.107,.088,.062,.046,.037,.029],skin)
 limb('tail',[(.441,.009,.65),(.531,.014,.53),(.563,.015,.32),(.591,.017,.24)],[.03,.025,.016,.016],skin);ball('tail brush',(.59,.016,.22),(.032,.026,.063),ear)

soil=mat('Ochre earth',(.49,.215,.065),.85);bark=mat('Copper baobab bark',(.275,.115,.052),.9);leaf=mat('Olive canopy',(.12,.22,.048),.9);leaf2=mat('Sunlit canopy',(.30,.34,.07),.9);grass=mat('Dry savanna grass',(.64,.37,.084),.88);sun=mat('Tangerine enamel',(.99,.205,.018),.33);hide=mat('Dust blue hide',(.245,.244,.211),.85);ear=mat('Warm grey ear',(.31,.235,.177),.86)
# Low, flat-topped oval clearing. Flaring bark roots meet the terrace.
land=lathe('Savanna / clearing',0,0,1.963,[(0,1),(.041,1.02),(.082,.97)],soil,60);land.scale=(1.62,.93,1)
elephant(-.30,-.28,2.040,1.23,hide,ear,True)
x=.73;y=.30;z=2.04
lathe('Baobab / water storing bole',x,y,z,[(0,.30),(.09,.27),(.34,.202),(.58,.174),(.69,.148),(.78,.102)],bark,16,True)
for j in range(9):
 t=j*math.tau/9;dx=math.cos(t);dy=math.sin(t);h=.98+.09*math.sin(3*t+.4)
 tube('Baobab / buttress',[(x+dx*.35,y+dy*.28,z+.005),(x+dx*.205,y+dy*.17,z+.12),(x+dx*.135,y+dy*.13,z+.41)],[.048,.077,.041],bark)
 fork=(x+.29*dx,y+.22*dy,z+h);tube('Baobab / rising bough',[(x+.06*dx,y+.05*dy,z+.62),(x+.13*dx,y+.10*dy,z+.79),fork],[.092,.063,.034],bark)
 for k in [-1,1]:
  tip=(x+.42*dx+k*.088*dy,y+.29*dy-k*.08*dx,z+h+.09+.045*k);tube('Baobab / fine fork',[fork,(tip[0],tip[1],tip[2]-.048),tip],[.031,.017,.01],bark);egg('Baobab / leaf crown',tip,(.12,.099,.055),leaf if (j+k)%3 else leaf2)
# Enamel sun on a rising horizon ridge (sun base embedded deliberately).
egg('Savanna / horizon ridge',(-1.03,.52,2.11),(.43,.15,.20),soil);egg('Sunset / enamel disc',(-1.19,.52,2.49),(.247,.048,.259),sun)
for j in range(13):
 t=j*math.tau/13;x=1.30*math.cos(t);y=.64*math.sin(t)
 for k in range(3):
  f=(k-1)*.044;tube('Savanna / grass blade',[(x+f*.25,y,2.04),(x+f,y+.009,2.096),(x+f*1.8+.014,y+.022,2.15+.032*math.sin(j+k))],[.013,.010,.002],grass,sides=5)
# Faceted inlaid carving with V-cut central valley on the front bands.
for b in [.41,1.22]:
 vs=[];fs=[]
 for j in range(20):
  for k in range(3):
   xx=-1.75+(j+k/2)*.175;zz=b+(.065 if k==1 else 0);a=len(vs);vs.extend([(xx,-1.241,zz-.021),(xx,-1.253,zz),(xx,-1.241,zz+.021)])
   if k:fs.extend([(a-3,a,a+1,a-2),(a-2,a+1,a+2,a-1)])
 mesh('Case / faceted chevron fillet',vs,fs,bark,None)
