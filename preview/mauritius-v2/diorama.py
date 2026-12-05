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

cloth=mat('Decorative band',(.24,.27,.33),.42);maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
sea=mat('Turquoise lagoon',(.021,.46,.42),.24,.12);shore=mat('Pale sand lip',(.77,.61,.35));green=mat('Summit forest',(.099,.27,.092));cliff=mat('Basalt olive',(.135,.17,.106));light=mat('Cliff facets',(.244,.255,.146));pink=mat('Coral hibiscus',(.92,.165,.09));ivory=mat('Dodo breast',(.59,.55,.43));feather=mat('Dodo slate',(.225,.247,.27));bill=mat('Ochre hooked bill',(.79,.46,.14));eye=mat('Obsidian eye',(.012,.012,.012));leaf=mat('Cane blade',(.112,.37,.122));stem=mat('Cane joints',(.43,.51,.132))
ring('Morne / lagoon',0,0,1.63,.88,[(1,1.974),(1,2.006)],sea,62,.025);ring('Morne / sandy strand',-.02,.03,1.40,.74,[(1,2.004),(.97,2.047)],shore,58,.043)
# Asymmetric bluff: broad apron, steep rock step, elongated uneven summit.
N=52;vs=[];fs=[]
for k,(r,z) in enumerate([(1,2.025),(.86,2.17),(.67,2.30),(.56,2.63),(.48,2.72),(.24,2.75)]):
 for j in range(N):
  t=math.tau*j/N;w=1+.085*math.sin(3*t+.2)+.065*math.sin(7*t)+.038*math.cos(11*t);vs.append((-.18+.98*r*w*math.cos(t)+.035*k,.22+.51*r*w*math.sin(t),z+(.014+.011*k)*math.sin(2*t+.6)+.021*math.cos(5*t)))
for k in range(5):
 for j in range(N):a=k*N+j;b=k*N+(j+1)%N;fs.append((a,b,b+N,a+N))
vs.append((.0,.22,2.80));vtop=len(vs)-1
for j in range(N):fs.append((5*N+j,5*N+(j+1)%N,vtop))
o=mesh('Morne / basalt escarpment',vs,fs,green);o.data.materials.append(cliff);o.data.materials.append(light)
for f in o.data.polygons:
 k,j=divmod(f.index,N);f.material_index=(2 if math.sin(.49*j)+.52*math.cos(j*1.8)>.78 else 1) if k in [2,3] else 0
# Dodo, left front. Beak curves outward and down, in profile against lagoon.
x,y=-.89,-.30;z=2.231
egg('Dodo / belly',(x,y,z+.04),(.169,.108,.179),ivory,rot=-.31);egg('Dodo / mantle',(x+.031,y,z+.077),(.14,.11,.146),feather,rot=-.34);egg('Dodo / head',(x-.118,y,z+.225),(.098,.081,.093),feather)
for b in [-1,1]:
 egg('Dodo / folded wing',(x+.046,y+b*.092,z+.065),(.088,.024,.062),feather,rot=-.32);egg('Dodo / eye',(x-.153,y+b*.073,z+.25),(.013,.010,.013),eye);dx=x+b*.044;dy=y+b*.042;tube('Dodo / leg',[(dx,dy,z-.04),(dx,dy,2.059)],[.023,.018],bill);tube('Dodo / foot',[(dx+.019,dy,2.052),(dx-.065,dy,2.043)],[.026,.013],bill)
for j in range(3):egg('Dodo / tail plume',(x+.145,y+(j-1)*.038,z+.13),(.042,.027,.065),ivory,rot=.6)
tube('Dodo / hooked bill',[(x-.16,y,z+.218),(x-.236,y,z+.228),(x-.30,y,z+.207),(x-.312,y,z+.166)],[.046,.043,.035,.011],bill)
# Jointed stalks, folded lanceolate leaves with arched terminal blades.
for j,(x,y,h) in enumerate([(.71,-.38,.34),(.91,-.24,.49),(1.10,-.10,.43),(1.18,.12,.53),(.93,.19,.58)]):
 z=2.044;dx=.055*(j%3-1);tube('Cane / culm',[(x,y,z),(x+dx,y,z+h)],[.022,.016],stem)
 for k in [1,2,3]:
  t=k*.22;bx=x+dx*t;bz=z+h*t;tube('Cane / node',[(bx,y,bz),(bx,y,bz+.019)],[.025,.025],leaf)
 for k in range(5):
  a=1.9*j+k*math.tau/5;vx,vy=math.cos(a),math.sin(a);bx=x+dx;by=y;bz=z+h;L=.17+.045*(k%3);vs=[(bx,by,bz-.032),(bx+L*.46*vx-.028*vy,by+L*.46*vy+.028*vx,bz+.095),(bx+L*.51*vx,by+L*.51*vy,bz+.116),(bx+L*.46*vx+.028*vy,by+L*.46*vy-.028*vx,bz+.095),(bx+L*vx,by+L*vy,bz+.060-.035*(k%3))];mesh('Cane / blade',vs,[(0,2,1),(0,3,2),(1,2,4),(2,3,4)],leaf)
# Carved floral rosettes on the fixed front frieze.
for x in [-1.24,1.24]:
 for k in range(6):
  t=math.tau*k/6;egg('Rosette / carved petal',(x+.074*math.cos(t),-1.255,.78+.074*math.sin(t)),(.075,.015,.032),pink,None,-t-.24)
 egg('Rosette / seed',(x,-1.268,.78),(.036,.018,.035),bill,None)
