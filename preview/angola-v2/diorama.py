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
rock=mat('Sun-warmed escarpment',(.34,.144,.052),.88); grass=mat('Olive bank',(.19,.21,.076));pool=mat('Lucala jade',(.039,.235,.22),.23);veil=mat('Falling water',(.50,.78,.72),.29);foam=mat('Whitewater',(.82,.91,.83));bark=mat('Baobab bark',(.263,.142,.076));cloth=mat('Semba rhythm weave',(.3,.02,.015));maptex(cloth,'weave.png','Base Color')
for sy in [-1,1]:
 o=cube('Sash / long woven band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end woven band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
ring('Kalandula / plunge pool',-.32,-.10,1.25,.69,[(1,1.974),(.98,2.035)],pool)
# Concave, horseshoe-shaped cliff with its inner lip facing the viewer.
vs=[];fs=[]
for j in range(41):
 a=.08+3.02*j/40;x=-.37+1.04*math.cos(a);y=-.34+.75*math.sin(a);z=2.52+.038*math.sin(5*a)+.015*math.sin(17*a);vs += [(x,y,2.008),(x,y,z),(x+.24*math.cos(a),y+.32*math.sin(a),z+.019),(x+.32*math.cos(a),y+.37*math.sin(a),1.975)]
 if j:
  k=j*4;fs.extend([(k-4+i,k+i,k+(i+1)%4,k-4+(i+1)%4) for i in range(4)])
fs.extend([(3,2,1,0),(160,161,162,163)]);o=mesh('Kalandula / curved rock escarpment',vs,fs,rock);o.data.materials.append(grass)
for f in o.data.polygons:
 if f.index<160 and f.index%4==1:f.material_index=1
for j in range(30):
 a=.12+j*.1;ca=math.cos(a);sa=math.sin(a);x=-.37+1.04*ca;y=-.34+.75*sa;z=2.52+.038*math.sin(5*a)+.015*math.sin(17*a);w=.034+.022*(.5+.5*math.sin(3*j));pts=[]
 for dx,dz in [( .062,.02),(-.005,.012),(-.041,-.05),(-.067,-.21),(-.095,2.033-z)]:
  pts.extend([(x+dx*ca+q*w*sa,y+dx*sa-q*w*ca,z+dz) for q in [-1,1]])
 mesh('Kalandula / cascade pleat',pts,[(i,i+1,i+3,i+2) for i in range(0,8,2)],foam if j%4==1 else veil);egg('Kalandula / churn',(x-.105*ca,y-.105*sa,2.041),(.078,.066,.026),foam)
ring('Baobab / earth knoll',1.12,.11,.50,.45,[(1,1.97),(.93,2.08),(.55,2.17)],rock,irreg=.065)
tube('Baobab / bottle trunk',[(1.13,.09,2.12),(1.12,.1,2.24),(1.10,.1,2.47),(1.13,.11,2.70),(1.11,.11,2.8)],[.24,.185,.181,.145,.102],bark,sides=14)
for k in range(9):
 a=k*math.tau/9;u=math.cos(a);v=math.sin(a);z=2.70+.055*(k%3);L=.33+.056*(k%2);ex=1.11+L*u;ey=.11+L*v;ez=z+.24+.075*math.sin(k*2);tube('Baobab / bent bough',[(1.11,.11,z),(1.11+.14*u,.11+.14*v,z+.15),(ex,ey,ez),(ex+.05*u,ey+.05*v,ez+.13)],[.073,.054,.033,.013],bark)
 for q in [-1,1]:tube('Baobab / fork',[(ex,ey,ez),(ex+.11*u+.09*q*v,ey+.11*v-.09*q*u,ez+.08),(ex+.13*u+.12*q*v,ey+.13*v-.12*q*u,ez+.17)],[.029,.018,.005],bark,sides=7)
