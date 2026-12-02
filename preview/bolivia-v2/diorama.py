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

for sx in [-1,1]:
 for sy in [-1,1]:
  cube('Gold / cap',(sx*1.72,sy*1.04,1.983),(.23,.23,.034),gold,lid,.012)
  egg('Gold / stud',(sx*1.72,sy*1.04,2.002),(.033,.033,.017),gold)
from math import sin,cos,tau,exp
sky=mat('Salt mirror / sky enamel',(.27,.65,.85),.095,.42);reflect=mat('Salt mirror / reflected silhouettes',(.13,.36,.45),.14,.37);salt=mat('Salt / crystalline edge',(.9,.93,.92),.63);basalt=mat('Island / russet rock',(.31,.16,.078),.86);lichen=mat('Island / ochre strata',(.52,.32,.13),.74);green=mat('Cactus / bottle green',(.07,.24,.118),.55);sage=mat('Cactus / golden ribs',(.44,.50,.20),.61)
cube('Mirror / salt pan',(0,0,1.988),(3.37,1.96,.035),salt,lid,.013);cube('Mirror / flooded sky',(0,0,2.007),(3.32,1.91,.019),sky,lid,.006)
cx=.10;cy=.25;rx=1.10;ry=.46
N=54;vs=[(cx,cy,2.347)];fs=[]
for k in range(1,10):
 u=k/9
 for i in range(N):
  a=i*tau/N;r=u*(1+.075*cos(3*a)+.035*sin(7*a));x=cx+rx*r*cos(a);y=cy+ry*r*sin(a);z=2.015+.33*(1-u*u)+.045*sin(5*a+u*2)*sin(math.pi*u)+.016*sin(13*a+u*4)*sin(math.pi*u);vs.append((x,y,z))
for i in range(N):fs.append((0,1+i,1+(i+1)%N))
for j in range(8):
 for i in range(N):a=1+j*N+i;b=1+j*N+(i+1)%N;fs.append((a,a+N,b+N,b))
o=mesh('Island / stratified outcrop',vs,fs,basalt);o.data.materials.append(lichen)
for face in o.data.polygons:face.material_index=int(sum(vs[i][2] for i in face.vertices)/len(face.vertices)<2.14+.03*sin(vs[face.vertices[0]][0]*8))
# Seat ribbed cardon columns directly into evaluated island surface.
for i,(x,y,h,r) in enumerate([(-.67,.23,.56,.069),(-.40,.39,.79,.073),(-.15,.18,.46,.058),(.14,.37,.88,.085),(.41,.18,.50,.062),(.68,.33,.64,.065),(.86,.24,.32,.043)]):
 bpy.context.view_layer.update();inv=o.matrix_world.inverted();ok,p,*_=o.ray_cast(inv@Vector((x,y,4)),inv.to_3x3()@Vector((0,0,-1)));assert ok;z=(o.matrix_world@p).z-.012
 vs2=[];fs2=[];spokes=20
 for t,s in [(0,.80),(.10,1),(.81,.95),(.94,.84),(.99,.42),(1,.11)]:
  for k in range(spokes):a=k*tau/spokes;rr=r*s*(1 if k%2 else .84);vs2.append((x+rr*cos(a),y+rr*sin(a),z+t*h))
 for j in range(5):
  for k in range(spokes):a=j*spokes+k;b=j*spokes+(k+1)%spokes;fs2.append((a,b,b+spokes,a+spokes))
 fs2.append(tuple(range(5*spokes,6*spokes)));c=mesh('Cactus / ribbed column',vs2,fs2,green);c.data.materials.append(sage)
 for face in c.data.polygons:face.material_index=int(face.index%4==0)
 if i in [0,1,3,5]:
  s=-1 if i%2 else 1;tube('Cactus / upturned arm',[(x,y,z+h*.43),(x+s*r*1.45,y,z+h*.45),(x+s*r*1.96,y,z+h*.56),(x+s*r*1.99,y,z+h*.76)],[r*.43,r*.46,r*.46,r*.37],green);egg('Cactus / arm cap',(x+s*r*1.99,y,z+h*.76),(r*.38,r*.38,r*.39),green)
 yy=cy-ry*.9;end=yy-h*.72;mesh('Mirror / column reflection',[(x-r*.6,yy,2.018),(x+r*.65,yy,2.018),(x+r*.30,end,2.018),(x,end-.023,2.018),(x-r*.30,end,2.018)],[(0,1,2,3,4)],reflect)
for i in range(12):
 x=-1.33+i*.22;y=-.66+.14*sin(i*1.07);tube('Mirror / salt glint',[(x,y,2.018),(x+.11,y+.003,2.019),(x+.19,y,2.018)],[.0015,.004,.0015],salt,sides=5)
