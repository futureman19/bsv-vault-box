def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o
red=mat('Ox-blood garnet',(.36,.009,.025),.17,.23); navy=mat('Midnight vitreous blue',(.009,.036,.11),.23,.27);pale=mat('Champagne brass',(.63,.46,.23),.37,.58);black=mat('Burnished recess',(.039,.022,.014),.46,.32)
for sy in (-1,1):cube('Case / long wall',(0,sy*1.145,.83),(3.72,.19,1.46),wood,bevel=.018)
for sx in (-1,1):
 cube('Case / end wall',(sx*1.745,0,.83),(.23,2.10,1.46),wood,bevel=.012,axis='Y')
 for sy in (-1,1):egg('Foot / brass button',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)
def block(n,x,y,z,w,d,h,m=gold,b=.006):return cube('Architecture / '+n,(x,y,z),(w,d,h),m,lid,b)
def loft(n,x,y,levels,m,N=8,ang=0):
 vs=[(x+rx*math.cos(ang+a*math.tau/N),y+ry*math.sin(ang+a*math.tau/N),z) for z,rx,ry in levels for a in range(N)];K=len(levels);fs=[tuple(reversed(range(N))),tuple(range((K-1)*N,K*N))]+[(k*N+i,k*N+(i+1)%N,(k+1)*N+(i+1)%N,(k+1)*N+i) for k in range(K-1) for i in range(N)];return mesh('Architecture / '+n,vs,fs,m)
def face(n,x,y,outline,d,m):
 N=len(outline);vs=[(x+a,y+b,z) for b in [-d/2,d/2] for a,z in outline];fs=[tuple(range(N)),tuple(reversed(range(N,2*N)))]+[(i,i+N,(i+1)%N+N,(i+1)%N) for i in range(N)];return mesh('Architecture / '+n,vs,fs,m)
def rails(z,m):
 for sign in [-1,1]:cube('Case / stringing long',(0,sign*1.244,z),(3.70,.012,.027),m,bevel=.002);cube('Case / stringing return',(sign*1.863,0,z),(.012,2.46,.027),m,bevel=.002)
rails(.32,gold);rails(.366,red);rails(.412,seam)
# Mirror-carved front-facing oak sprays; each leaf has scalloped lobes and a midrib.
carving=mat('Honey oak / carved facets',(.285,.126,.044),.48)
for sg in (-1,1):
 tube('Carving / curving branch',[(sg*x,-1.249,z) for x,z in [(.37,.64),(.68,.70),(1.01,.81),(1.30,.96),(1.55,1.12)]],[.015,.024,.022,.017,.007],carving,None)
 for j in range(8):
  x=sg*(.58+.126*j);z=.69+.044*j;v=(-1)**j;dx=sg*.17;dz=v*.23;outline=[(0,0),(.21,.22),(.35,.54),(.43,.37),(.59,.91),(.67,.63),(.82,.76),(1,.15),(1.05,0),(.93,-.49),(.80,-.65),(.7,-.4),(.56,-.82),(.45,-.48),(.34,-.55),(.24,-.24)];vs=[(x+t*dx-w*dz*.41,-1.242,z+t*dz+w*dx*.41) for t,w in outline]+[(x+.51*dx,-1.301,z+.51*dz)];mesh('Carving / lobed oak leaf',vs,[(k,(k+1)%len(outline),len(outline)) for k in range(len(outline))],carving,None)
block('gate foundation',0,0,2.006,2.89,.93,.064,black);block('gate upper step',0,0,2.055,2.75,.84,.05,pale)
for x in [-1.20,-.75,-.30,.30,.75,1.20]:
 for y in [-.287,.287]:
  # A slightly tapering shaft, flared echinus and square abacus.
  loft('Doric shaft',x,y,[(2.079,.123,.123),(2.11,.117,.117),(2.198,.107,.107),(2.73,.086,.086),(2.748,.106,.106),(2.798,.124,.124)],pale,16);block('abacus',x,y,2.809,.263,.253,.039)
block('architrave',0,0,2.873,2.78,.86,.096,pale);block('triglyph frieze',0,0,2.958,2.76,.844,.089,black);block('projecting cornice',0,0,3.025,2.91,.934,.054,pale);block('attic',0,0,3.079,2.66,.76,.074,gold);block('chariot pedestal',0,0,3.148,1.25,.63,.084,black)
for i in range(19):block('frieze tablet',-1.294+i*.144,-.426,2.961,.06,.014,.080,pale,.001)
for j,x in enumerate([-.434,-.149,.149,.434]):
 y=-.052+(j%2)*.035
 def E(n,dy,z,d):return egg('Architecture / horse '+n,(x,y+dy,z),d,gold)
 E('barrel',0,3.393,(.093,.172,.102));tube('Architecture / horse arched neck',[(x,y-.10,3.39),(x,y-.145,3.497),(x,y-.152,3.555)],[.079,.060,.047],gold);E('muzzle',-.202,3.545,(.05,.092,.047));E('ear',-.149,3.60,(.021,.026,.043))
 for sx in [-1,1]:
  for sy in [-1,1]:
   ox=x+sx*.048;oy=y+sy*.09;tube('Architecture / horse leg',[(ox,oy,3.355),(ox,oy+sx*.035,3.273),(ox,oy+sx*.042,3.187)],[.031,.022,.017],gold,sides=6)
 tube('Architecture / horse tail',[(x,y+.135,3.42),(x,y+.205,3.373),(x,y+.211,3.273)],[.031,.035,.013],gold,sides=7)
block('chariot box',0,.185,3.292,.31,.198,.12,gold)
for x in [-.176,.176]:
 bpy.ops.mesh.primitive_torus_add(major_segments=20,minor_segments=6,major_radius=.077,minor_radius=.013,location=(x,.178,3.269),rotation=(0,math.pi/2,0));o=bpy.context.object;o.name='Architecture / chariot wheel';o.data.materials.append(pale);parent(o)
loft('driver robe',0,.181,[(3.342,.060,.05),(3.433,.04,.035),(3.495,.052,.038)],pale);egg('Architecture / driver head',(0,.181,3.526),(.034,.031,.044),pale)
tube('Architecture / bird perch',[(.07,.19,3.32),(.07,.19,3.62)],[.014,.012],gold);egg('Architecture / eagle body',(.07,.19,3.65),(.033,.055,.052),gold);egg('Architecture / eagle head',(.07,.147,3.694),(.022,.03,.023),pale)
for sg in [-1,1]:
 pts=[(0,3.655),(.068,3.703),(.153,3.743),(.203,3.752),(.157,3.711),(.174,3.711),(.103,3.662),(.106,3.649),(.036,3.642)];face('eagle wing',.07,.192,[(sg*x,z) for x,z in pts],.021,gold)
