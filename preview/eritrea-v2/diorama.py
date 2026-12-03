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
ivory=mat('Warm white concrete',(.85,.80,.65));glass=mat('Petrol blue glazing',(.012,.09,.14),.16,.32);blue=mat('Red Sea enamel',(.018,.22,.34),.22,.25);rose=mat('Vermilion pump',(.55,.083,.032));cloth=mat('Massawa coral block marquetry',(.7,.24,.15));maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long woven band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end woven band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5

ring('Coast / elliptical sea blue apron',0,0,1.63,.91,[(1,1.972),(.992,2.013)],blue,irreg=0)
ring('Station / pale traffic island',0,.03,1.39,.61,[(1,2.012),(.97,2.042)],ivory,irreg=0)
for name,rx,ry,z,h,m in [('rotunda',.38,.37,2.04,.32,ivory),('wrap glazing',.36,.35,2.36,.21,glass),('projecting brow',.405,.38,2.57,.052,ivory),('lantern',.247,.23,2.62,.22,glass),('lantern cap',.26,.25,2.84,.048,ivory)]:ring('Station / '+name,0,.10,rx,ry,[(1,z),(1,z+h)],m,N=40,irreg=0)
for j in range(14):
 a=j*math.tau/14;cube('Station / glazing mullion',(.357*math.cos(a),.1+.345*math.sin(a),2.466),(.022,.023,.21),ivory,lid,.002)
cube('Station / blank central fin',(0,.15,2.821),(.11,.27,.43),ivory,lid,.012)
for sign in (-1,1):
 xs=[.20,1.53,1.53,.2];ys=[-.22,-.018,.205,.48];zs=[2.42,2.51,2.51,2.42];v=[(sign*x,y,z+off*(.065 if x<1 else .032)) for off in (0,1) for x,y,z in zip(xs,ys,zs)];f=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)];mesh('Station / unsupported tapered wing',v,[face if sign==1 else face[::-1] for face in f],ivory)
 for y in [-.13,.18]:
  x=sign*.91;cube('Station / pump pedestal',(x,y,2.12),(.102,.084,.163),rose,lid,.012);cube('Station / pump head',(x,y,2.235),(.123,.10,.08),ivory,lid,.014);cube('Station / meter',(x,y-.051,2.239),(.078,.005,.039),glass,lid,.003)
