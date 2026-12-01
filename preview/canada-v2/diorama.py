# Executed after mechanism setup in author.py. All miniature geometry belongs to the lid.
red=mat('Vermilion / serge',(.62,.022,.013),.72); dark=mat('Smoked walnut / bent ribs',(.075,.041,.021),.43);brown=mat('Umber / winter coat',(.17,.071,.03),.77);muzzle=mat('Umber / lighter muzzle',(.29,.15,.072));hoof=mat('Obsidian / eye and boot',(.019,.015,.012),.36);trousers=mat('Navy wool',(.026,.04,.054));skin=mat('Warm clay',(.56,.31,.17));felt=mat('Tawny hat felt',(.43,.28,.13));horn=mat('Honey / antler',(.56,.34,.14));ground=mat('Heather and lichen',(.17,.25,.09),.89);water=mat('Mineral blue / lake',(.013,.25,.39),.24,.28);snow=mat('Alpine snow',(.76,.83,.81),.85)
def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o
for sy in [-1,1]:
 o=cube('Birch / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),wood,bevel=.018)
 cube('Stripe / long red inlay',(0,sy*1.242,.41),(3.71,.016,.042),red,bevel=.003)
 for x in [-1.43,-.94,.94,1.43]:cube('Bent canoe rib / long face',(x,sy*1.25,.82),(.069,.036,1.42),dark,bevel=.008)
for sx in [-1,1]:
 cube('Birch / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),wood,bevel=.012,axis='Y');cube('Stripe / red end return',(sx*1.865,0,.41),(.014,2.48,.042),red,bevel=.003)
 for y in [-.79,.79]:cube('Canoe rib / end',(sx*1.872,y,.82),(.032,.069,1.42),dark,bevel=.006)
 for sy in [-1,1]:
  egg('Foot / brass button',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)
  cx,cy=sx*1.63,sy*.965;outline=[(-.08,-1),(.08,-1),(.08,-.62),(.73,-.55),(.61,-.34),(1,.12),(.72,.10),(.75,.49),(.34,.30),(.41,.71),(.18,.60),(0,1),(-.18,.60),(-.41,.71),(-.34,.30),(-.75,.49),(-.72,.1),(-1,.12),(-.61,-.34),(-.73,-.55),(-.08,-.62)];N=len(outline);vs=[(cx+x*.165,cy+y*.177*sy,z) for z in (1.974,2.008) for x,y in outline];fs=[tuple(reversed(range(N))),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)];mesh('Maple leaf / brass corner',vs,[tuple(reversed(f)) if sy<0 else f for f in fs],gold)
# Uneven low oval base; wide lake behind the foreground animal.
egg('Glade / mossy clearing',(0,0,1.976),(1.63,.94,.078),ground);egg('Water / blue lake',(.05,.29,2.025),(1.05,.42,.049),water)
# Folded five-summit mountain relief. Sculpted front and rear facets.
xs=[-1.40,-1.27,-1.09,-.87,-.64,-.46,-.23,.01,.23,.44,.67,.91,1.10,1.32,1.42];hs=[.05,.22,.39,.21,.48,.64,.34,.47,.76,.38,.53,.28,.46,.21,.06];vs=[];fs=[]
for i,(x,h) in enumerate(zip(xs,hs)):
 for y,z in [(0.58,1.986),(.73+.05*math.sin(i*2),2.0+h*.48),(.87+.04*math.cos(i),2.0+h),(1.02,1.986)]:vs.append((x,y,z))
for i in range(len(xs)-1):
 for j in range(3):
  a=i*4+j;fs.extend([(a,a+4,a+5),(a,a+5,a+1)])
r=mesh('Ridge / folded alpine skyline',vs,fs,granite);r.data.materials.append(snow)
for f in r.data.polygons:
 if f.center.z>2.40:f.material_index=1
# Each crown: five staggered tapered whorls, irregular drooping branch tips.
spots=[(-1.49,-.34),(-1.26,-.08),(-1.53,.10),(-1.35,.42),(-1.09,.56),(-1.50,.70),(-.86,.75),(-.63,.74),(.95,.56),(1.22,.71),(1.49,.62),(1.37,.30),(1.57,.14),(1.19,.07),(1.51,-.22),(1.26,-.43),(.99,-.60)]
for i,(x,y) in enumerate(spots):
 h=random.uniform(.48,.98);z=1.977;tr=tube('Fir trunk %02d'%i,[(x,y,z),(x+.012,y,z+h*.85)],[.027,.014],bark,sides=7);V=[];F=[]
 for k in range(5):
  rad=h*(.265-.036*k);zz=z+h*(.18+.146*k);phase=random.uniform(0,1);n=14;b=len(V)
  for j in range(n):
   a=j*math.tau/n+phase;rr=rad*(1 if j%2==0 else .53)*random.uniform(.84,1.15);V.append((x+rr*math.cos(a),y+rr*math.sin(a),zz+h*(.055 if j%2 else -.041)*random.uniform(.6,1.1)))
  V.extend([(x,y,zz-.024),(x+.016,y,zz+h*(.31 if k<4 else .26))]);F.extend([(b+j,b+(j+1)%n,b+n+1) for j in range(n)]+[(b+(j+1)%n,b+j,b+n) for j in range(n)])
 tree=mesh('Fir crown %02d'%i,V,F,leafm[i%3]);tree.data.materials.append(leafm[(i+1)%3]);
 for f in tree.data.polygons:f.material_index=int(f.index//28%3==1)
# Moose moving left, its high withers, bell, drooping nose and wide palmate rack in profile.
y=-.47
def E(n,x,dy,z,d,m,rot=0):return egg(n,(x,y+dy,z),d,m,rot=rot)
def T(n,pts,rs,m):return tube(n,[(x,y+dy,z) for x,dy,z in pts],rs,m)
E('Moose barrel',.13,0,2.61,(.52,.192,.24),brown,-.07);E('Moose shoulder hump',-.18,0,2.70,(.25,.195,.25),brown,-.23);E('Moose neck',-.37,0,2.75,(.33,.147,.166),brown,.32);E('Moose long head',-.625,0,2.81,(.232,.133,.157),brown,-.20);E('Moose pendulous muzzle',-.795,0,2.75,(.155,.139,.127),muzzle,-.23);E('Moose dewlap',-.54,0,2.60,(.063,.059,.13),dark,-.22)
for a in [-1,1]:
 E('Moose ear',-.51,a*.12,2.94,(.105,.055,.058),brown,-.54);E('Moose eye',-.698,a*.119,2.856,(.028,.017,.024),hoof);E('Moose nostril',-.897,a*.085,2.778,(.025,.012,.015),hoof)
 T('Moose antler beam',[(-.62,a*.075,2.936),(-.59,a*.22,3.018),(-.49,a*.31,3.072)],[.035,.032,.021],horn);E('Moose antler palm',-.48,a*.30,3.074,(.15,.046,.074),horn,-.17)
 for j in range(4):
  xx=-.61+j*.069;T('Moose antler tine',[(xx,a*.30,3.080),(xx+.013,a*.33,3.125),(xx+.03,a*(.347+j*.004),3.175+.032*math.sin(j))],[.027,.017,.006],horn)
 for rear in [0,1]:
  x=.43 if rear else -.20;d=a*(.125 if rear else -.135);T('Moose walking leg',[(x,a*.11,2.62),(x+.06*rear,a*.135,2.41),(x+d*.35+.07*rear,a*.135,2.25),(x+d,a*.14,2.09)],[.083,.066,.039,.027],brown);E('Moose hoof',x+d-.02,a*.14,2.052,(.067,.044,.049),hoof)
E('Moose tail',.612,.005,2.62,(.052,.044,.088),dark,-.45)
E('Rider saddle',.07,0,2.80,(.21,.18,.09),dark);E('Rider red jacket',.065,0,3.015,(.138,.149,.233),red,.065);E('Rider belt',.071,0,2.93,(.14,.149,.039),dark);E('Rider face',.049,0,3.291,(.098,.091,.111),skin);E('Rider nose',-.039,-.005,3.293,(.033,.031,.031),skin);E('Rider broad hat brim',.052,0,3.374,(.184,.16,.026),felt);E('Rider hat crown',.06,0,3.418,(.107,.095,.071),felt)
for a in [-1,1]:
 T('Rider trouser leg',[(.07,a*.07,2.851),(-.087,a*.192,2.74),(-.01,a*.199,2.57)],[.08,.065,.046],trousers);E('Rider riding boot',-.03,a*.198,2.554,(.085,.053,.074),hoof);T('Rider red sleeve',[(.048,a*.105,3.134),(-.029,a*.165,3.014),(-.17,a*.124,3.018)],[.063,.054,.042],red);E('Rider hand',-.186,a*.124,3.016,(.045,.044,.041),skin);T('Rider leather rein',[(-.20,a*.126,3.013),(-.37,a*.14,2.938),(-.71,a*.137,2.79)],[.009,.008,.009],dark)
