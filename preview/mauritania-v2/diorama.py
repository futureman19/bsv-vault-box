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
sand=mat('Dune sandstone',(.77,.48,.205),.78);stone=mat('Ochre rubble',(.42,.224,.106),.76);cap=mat('Sunlit masonry',(.66,.41,.22));shade=mat('Deep recess',(.045,.028,.018));camel=mat('Dromedary bronze',(.29,.116,.041),.39,.24);saddle=mat('Indigo saddlecloth',(.036,.048,.135),.68)
# Continuous low sand field with two sweeping slip faces.
NX,NY=41,25;vs=[];fs=[]
def elev(x,y):
 env=max(0,1-(x/1.62)**6)*max(0,1-(y/.88)**6);return 2.004+env*(.074+.18*math.exp(-((y-.39-.13*math.sin(2.6*x))/.21)**2)+.087*math.exp(-((y+.31+.14*x)/.20)**2))
for j in range(NY):
 y=(2*j/(NY-1)-1)*.88
 for i in range(NX):
  x=(2*i/(NX-1)-1)*1.62;vs.append((x,y,elev(x,y)))
  if i and j:a=j*NX+i;fs.append((a-NX-1,a-NX,a,a-1))
edge=list(range(NX))+[j*NX+NX-1 for j in range(1,NY)]+list(range(NX*NY-2,NX*(NY-1)-1,-1))+[j*NX for j in range(NY-2,0,-1)];bot=len(vs)
for i in edge:vs.append((*vs[i][:2],1.973))
for j,i in enumerate(edge):k=(j+1)%len(edge);fs.append((edge[k],i,bot+j,bot+k))
terrain=mesh('Dune / wind field',vs,fs,sand)
for f in terrain.data.polygons[:(NX-1)*(NY-1)]:f.use_smooth=True
x,y=-.79,.32
cube('Chinguetti / prayer hall',(x+.24,y,2.31),(.9,.48,.40),stone,lid,.018);cube('Chinguetti / parapet',(x+.24,y,2.505),(.93,.50,.061),cap,lid,.01)
cube('Chinguetti / square minaret',(x-.21,y-.08,2.55),(.37,.38,.89),stone,lid,.014);cube('Chinguetti / crown',(x-.21,y-.08,2.979),(.39,.40,.068),cap,lid,.007)
for a in [-1,1]:
 for b in [-1,1]:tube('Chinguetti / finial',[(x-.21+a*.15,y-.08+b*.15,3.005),(x-.21+a*.15,y-.08+b*.15,3.101)],[.032,.015],cap)
for h in [2.59,2.78]:cube('Chinguetti / narrow opening',(x-.21,y-.274,h),(.044,.01,.09),shade,lid,.002)
for j in range(3):cube('Chinguetti / shaded entrance',(x+.06+.22*j,y-.244,2.324),(.069,.012,.16),shade,lid,.003)
# Single-hump silhouettes, individually splayed limbs, upturned neck and saddle.
for j,(x,y) in enumerate([(-.64,-.49),(.13,-.44),(.94,-.36)]):
 z=elev(x,y)+.24;egg('Caravan / torso',(x,y,z),(.17,.077,.10),camel);egg('Caravan / hump',(x-.022,y,z+.079),(.089,.063,.082),camel)
 for a in [-1,1]:
  for b in [-1,1]:
   dx=x+a*.096;dy=y+b*.044;fx=dx+.027*a+.035*b;fy=dy+b*.018;tube('Caravan / leg',[(dx,dy,z-.02),(dx-.014*b,dy,z-.11),(fx,fy,elev(fx,fy)-.006)],[.026,.017,.017],camel)
 tube('Caravan / neck',[(x+.105,y,z),(x+.17,y,z+.031),(x+.205,y,z+.164),(x+.24,y,z+.207)],[.066,.048,.033,.035],camel);egg('Caravan / muzzle',(x+.255,y,z+.20),(.066,.038,.037),camel);egg('Caravan / ear',(x+.221,y,z+.244),(.016,.015,.032),camel);egg('Caravan / blanket',(x-.095,y,z+.052),(.054,.079,.043),saddle);tube('Caravan / tail',[(x-.143,y,z+.023),(x-.18,y,z-.022),(x-.181,y,z-.096)],[.016,.012,.017],camel)
# Riveted silver diamonds in shallow relief outside the clasp sweep.
for side in [-1,1]:
 for x in [-1.35,-.80,.80,1.35]:
  pts=[(x+dx,side*1.254,.78+dz) for dx,dz in [(-.17,0),(0,.14),(.17,0),(0,-.14),(-.17,0)]]
  for a,b in zip(pts,pts[1:]):tube('Inlay / silver lozenge',[a,b],[.009,.009],gold,None,6)
