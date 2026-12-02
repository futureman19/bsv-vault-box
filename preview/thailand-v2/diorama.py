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

jade=mat('Emerald glazed roof',(.009,.16,.10),.25);red=mat('Vermilion gable',(.44,.056,.027),.41);por=mat('Glazed porcelain',(.83,.76,.62),.30);green=mat('Orchid leaves',(.031,.20,.078),.52);purple=mat('Orchid magenta',(.52,.045,.29),.47);lilac=mat('Orchid pink',(.88,.27,.55),.47);hide=mat('Pale elephant',(.80,.73,.64),.6);ear=mat('Rose ivory',(.69,.48,.38),.63)
cube('Temple / court',(0,.03,1.999),(3.38,1.88,.079),jade,lid,.036)
# Bellied, fluted, diminishing terraces, porcelain ribs and gilded crown pins.
for a,b,s in [(0,0,1),(-1,-1,.52),(1,-1,.52),(-1,1,.52),(1,1,.52)]:
 x=.66+.50*a;y=.36+.32*b;z=2.034
 profile=[(0,.31),(.067,.31),(.078,.282),(.13,.277),(.15,.245),(.20,.242),(.22,.209),(.32,.201),(.34,.183),(.41,.18),(.43,.165),(.51,.155),(.55,.144),(.61,.14),(.67,.126),(.76,.11),(.82,.093),(.89,.07),(.965,.041),(1.0,.023)]
 lathe('Prang / tiered porcelain tower',x,y,z,[(a*s,b*s) for a,b in profile],por,32,True)
 for h,r in [(.071,.308),(.149,.249),(.326,.206),(.421,.18),(.542,.15),(.682,.13),(.827,.094)]:lathe('Prang / gilt belt',x,y,z+h*s,[(0,r*s),(.017*s,r*s),(.025*s,(r-.009)*s)],gold,16)
 lathe('Prang / crown finial',x,y,z+.989*s,[(0,.027*s),(.046*s,.041*s),(.065*s,.020*s),(.14*s,.012*s),(.182*s,.003*s)],gold,12)
# Three stepped gabled roof tiers, upturned finials and separate open column bay.
x=-.79;y=.24;z=2.034
cube('Temple / pavilion dais',(x,y,z+.035),(1.12,.85,.074),por,lid,.016)
for u in [-.38,.38]:
 for v in [-.29,.29]:lathe('Temple / gilt column',x+u,y+v,z+.07,[(0,.051),(.038,.055),(.067,.039),(.31,.034),(.36,.057)],gold,12)
for tier,(l,w,h) in enumerate([(.59,.433,.267),(.51,.34,.247),(.425,.235,.201)]):
 zz=z+.411+tier*.118
 vs=[(x+u*l,y+v*w,zz+(h if v==0 else 0)) for u in [-1,1] for v in [-1,0,1]];mesh('Temple / pitched roof',vs,[(0,3,4,1),(1,4,5,2),(0,1,2),(5,4,3),(0,2,5,3)],jade)
 for u in [-1,1]:
  xx=x+u*l;tube('Temple / gilt bargeboard',[(xx,y-w,zz+.004),(xx,y,zz+h+.008),(xx,y+w,zz+.004)],[.016,.021,.016],gold)
  tube('Temple / chofa',[(xx,y,zz+h),(xx+u*.045,y,zz+h+.044),(xx+u*.060,y,zz+h+.113)],[.025,.018,.003],gold)
 for v in [-1,1]:tube('Temple / red eave',[(x-l,y+v*w,zz),(x+l,y+v*w,zz)],[.022,.022],red)
elephant(-.42,-.61,2.036,.68,hide,ear,False)
for idx,(x,y) in enumerate([( .45,-.60),(.85,-.64),(1.20,-.58),(-1.31,-.33)]):
 h=.205+.04*(idx%2);tube('Orchid / stem',[(x,y,2.033),(x+.022,y,2.135),(x+.062,y,2.034+h)],[.015,.012,.008],green)
 for j in range(5):
  t=math.tau*j/5+.25;pet=egg('Orchid / petal',(x+.062+.068*math.cos(t),y-.01,2.034+h+.064*math.sin(t)),(.060,.023,.041),purple if j%2 else lilac,rot=-t)
 egg('Orchid / lip',(x+.062,y-.036,2.034+h),(.028,.023,.027),gold)
 for u in [-1,1]:egg('Orchid / lance leaf',(x+u*.044,y,2.095),(.033,.025,.087),green,rot=u*.63)
