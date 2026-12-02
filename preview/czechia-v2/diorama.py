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
rails(.30,gold);rails(.36,navy);rails(.395,red)
block('gold field rim',0,0,1.982,3.41,2.14,.025,gold,.01);block('enamel field',0,0,1.998,3.36,2.09,.022,navy,.009)
# Steeply cut octagonal bezels and garnet step cuts.
for x in [-1.48,-1.08,-.66,-.25,.25,.66,1.08,1.48]:
 for y in [-.895,.895]:
  loft('crystal bezel',x,y,[(2.006,.149,.086),(2.028,.142,.08)],gold);loft('crystal step cut',x,y,[(2.026,.131,.070),(2.052,.117,.067),(2.087,.07,.029)],red)
# Pale bevelled Old Town paving: a raised stone plinth between the garnet rows so the skyline is not on a flat board.
stone=mat('Old Town limestone',(.58,.54,.47),.62);water=mat('Vltava night water',(.02,.12,.16),.10)
block('Old Town paving',0,0,2.039,3.28,1.59,.06,stone,.012)
# Glossy Vltava inlay runs along y beneath the bridge tower and through its arch, flush with the paving.
block('Vltava inlay',.93,0,2.0705,.30,1.55,.009,water,0)
# Cathedral with west towers and a great south tower; dark lancet-shaped etched marks.
block('nave',-.43,.31,2.22,1.38,.47,.44,pale);loft('steep nave roof',-.43,.31,[(2.435,1.02,.377),(2.699,.82,.018)],gold,4,math.pi/4)
def lancet(x,y,z,w,h):face('engraved lancet',x,y,[(-w/2,z),(w/2,z),(w/2,z+h*.7),(0,z+h),(-w/2,z+h*.7)],.007,black)
for x in [-1.01,-.75,-.49,-.23,.03,.20]:
 lancet(x,.071,2.10,.085,.26);block('nave buttress',x-.068,.048,2.18,.035,.08,.35,gold,.003)
for x,y,h in [(-1.082,.068,.91),(-1.082,.555,.91),(.14,.19,1.04)]:
 block('square belfry',x,y,2.008+h*.36,.245,.236,h*.72,pale);block('belfry cornice',x,y,2.008+h*.72,.287,.272,.053);lancet(x,y-.121,2.008+h*.42,.08,.20)
 loft('spire',x,y,[(2.03+h*.72,.175,.175),(2.13+h*.72,.115,.115),(2.09+h,.012,.012),(2.14+h,.006,.006)],gold,8)
 for a in [-1,1]:
  for b in [-1,1]:loft('corner pinnacle',x+a*.108,y+b*.105,[(2.03+h*.72,.028,.028),(2.17+h*.72,.004,.004)],gold,5)
# Bridge tower passage: separate spandrels leave an actual pointed arch clear.
x=.93;y=-.26
for s in [-1,1]:
 pts=[(.32,2.007),(.32,2.69),(0,2.69),(0,2.477),(.105,2.399),(.157,2.308),(.167,2.007)];face('bridge tower arch pier',x,y,[(s*q,z) for q,z in pts][::s],.40,pale)
block('bridge tower gallery',x,y,2.708,.702,.46,.093);block('bridge tower upper floor',x,y,2.834,.616,.385,.178,pale)
loft('bridge tower hipped roof',x,y,[(2.919,.515,.342),(3.214,.34,.01)],gold,4,math.pi/4)
for q in [-.20,0,.20]:lancet(x+q,y-.195,2.772,.08,.13)
for q in [-.29,.29]:loft('bridge roof turret',x+q,y,[(2.908,.054,.054),(3.205,.048,.048),(3.30,.005,.005)],gold,6)
# Approach paving is a deck: each plank spans the Vltava bank to bank above the water; open water stays in front.
for k in range(3):block('bridge approach paving',x,y-.25-k*.06,2.091,.42,.056,.04,pale,.002)
# Body: Bohemian crystal. Five brass bezel panels per long wall, each holding a 3x2 grid of steeply cut pale stones.
crystal=mat('Bohemian crystal',(.82,.88,.95),.06,.10)
def wloft(n,x,z,sy,levels,m):
 vs=[(x-sy*rx*math.cos(a*math.tau/8),sy*(1.24+out),z+rz*math.sin(a*math.tau/8)) for out,rx,rz in levels for a in range(8)];K=len(levels)
 fs=[tuple(reversed(range(8))),tuple(range((K-1)*8,K*8))]+[(k*8+i,k*8+(i+1)%8,(k+1)*8+(i+1)%8,(k+1)*8+i) for k in range(K-1) for i in range(8)]
 return mesh(n,vs,fs,m,None)
def panel(cx,cz,h,sy):
 cube('Case / Bohemian bezel',(cx,sy*1.242,cz),(.56,.024,h),gold,None,bevel=.006)
 dx,dz,rx,rz=(.18,.092,.072,.068) if h>.3 else(.165,.060,.060,.050)
 for a in [-1,0,1]:
  for b in [-1,1]:wloft('Case / Bohemian facet',cx+a*dx,cz+b*dz,sy,[(.004,rx,rz),(.024,rx*.9,rz*.9),(.048,rx*.52,rz*.5)],crystal)
for sy in [-1,1]:
 for cx in [-1.30,-.66,.66,1.30]:panel(cx,.93,.38,sy)
panel(0,.567,.24,-1);panel(0,.93,.38,1)
