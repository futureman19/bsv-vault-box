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
def roof(n,x,y,z,w,d,h,m):
 v=[(x+a*w,y+b*d,z+c*h) for b in [-.5,.5] for a,c in [(-.5,0),(.5,0),(0,1)]];return mesh(n,v,[(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],m)
stone=mat('Dalmatian limestone',(.72,.57,.36));roofmat=mat('Fired terracotta',(.51,.115,.042));jade=mat('Karst lake',(.024,.38,.33),.18);moss=mat('Mossy tufa',(.21,.29,.11));foam=mat('Travertine veil',(.62,.89,.84),.22);dark=mat('Arrow slit',(.06,.048,.032));cloth=mat('Checker enamel',(.9,.8,.7),.27);maptex(cloth,'weave.png','Base Color')
for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
# Fold the rampart around an angular old-town silhouette.
for i,(a,b) in enumerate(zip([(-1.56,.42),(-1.38,-.20),(-.53,-.31),(.03,.12)],[(-1.38,-.20),(-.53,-.31),(.03,.12),(-.11,.68)])):
 x,y=a;u,v=b;L=math.hypot(u-x,v-y);angle=math.atan2(v-y,u-x);o=cube('Rampart / curtain',((x+u)/2,(y+v)/2,2.18),(L,.12,.41),stone,lid,.012);o.rotation_euler.z=angle
 for j in range(1,6):
  t=j/6;o=cube('Rampart / merlon',(x+(u-x)*t,y+(v-y)*t,2.41),(.062,.13,.074),stone,lid,.005);o.rotation_euler.z=angle
for x,y in [(-1.56,.42),(-1.38,-.20),(-.53,-.31),(.03,.12),(-.11,.68)]:
 ring('Rampart / round bastion',x,y,.148,.148,[(1,1.973),(.87,2.40),(1.04,2.425),(1.04,2.49)],stone,16,0)
 cube('Rampart / embrasure',(x,y-.149,2.43),(.029,.012,.061),dark,lid,0)
for j,(x,y,h) in enumerate([(-1.24,.28,.44),(-.96,.36,.58),(-.68,.35,.48),(-.41,.48,.50),(-.97,.66,.48)]):
 cube('Rampart / town house',(x,y,1.972+h/2),(.22,.27,h),stone,lid,.005);roof('Rampart / tile roof',x,y,1.972+h,.25,.31,.12,roofmat)
for i,(x,y,rx,ry,z) in enumerate([(.54,-.64,.74,.31,2.05),(.78,-.23,.66,.38,2.22),(1.00,.30,.56,.37,2.42)]):
 ring('Terrace / tufa ledge',x,y,rx,ry,[(1,1.972),(.97,z)],moss,38,.035);ring('Terrace / jade basin',x,y,rx*.96,ry*.95,[(1,z-.008),(.98,z+.012)],jade,38,.035)
 if i:
  for k in range(7):
   a=-2.12+.12*k;dx=math.cos(a)*rx;dy=math.sin(a)*ry;pts=[(x+dx*t,y+dy*t,z+h) for t,h in [(.88,.015),(1.01,.019),(1.08,-.02),(1.17,-.14),(1.22,-.17)]];tube('Karst / falling thread',pts,[.027,.032,.030,.025,.031],foam,sides=8)
