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

accent=mat('Lid field',(.3,.3,.2));maptex(accent,'weave.png','Base Color');slab.data.materials[0]=accent
stone=mat('Vianden buff schist masonry',(.48,.36,.23));rmat=mat('Graphite slate roofs',(.075,.099,.12));rock=mat('Fissured slate',(.115,.14,.145));green=mat('Moss on terraces',(.12,.205,.065));night=mat('Recess shadows',(.026,.025,.021));lim=mat('Bridge sandstone',(.56,.46,.31));
for k,(scale,z,top) in enumerate([(1,1.972,2.11),(.88,2.10,2.24),(.78,2.23,2.34)]):
 ring('Vianden / crag ledge',-.80,.21,.90*scale,.64*scale,[(1,z),(.98,top-.035),(.93,top)],rock,19,.11);ring('Vianden / moss shelf',-.8,.21,.90*scale,.64*scale,[(.94,top-.009),(.92,top+.008)],green,19,.11)
for x,y,w,d,h in [(-1.15,.17,.34,.52,.29),(-.80,.25,.40,.58,.43),(-.43,.25,.28,.47,.33)]:
 cube('Vianden / palace wing',(x,y,2.34+h/2),(w,d,h),stone,lid,.009);roof('Vianden / steep gable',x,y,2.34+h,w+.046,d+.04,.24,rmat)
 for dx in [-.085,.085]:cube('Vianden / gallery light',(x+dx,y-d/2,2.34+h-.09),(.038,.012,.101),night,lid,.005)
ring('Vianden / chapel drum',-.52,-.11,.155,.155,[(1,2.32),(1,2.77)],stone,8,0);ring('Vianden / chapel helm',-.52,-.11,.18,.18,[(1,2.766),(.09,3.055)],rmat,8,0)
for cy in [-.58,-.31]:
 vs=[];fs=[]
 for j in range(25):
  a=math.pi*j/24
  for y,r,h in [(cy-.045,.73,.46),(cy+.045,.73,.46),(cy+.045,.83,.55),(cy-.045,.83,.55)]:vs.append((.80+r*math.cos(a),y,1.972+h*math.sin(a)))
 for j in range(24):
  for i in range(4):v=j*4+i;w=j*4+(i+1)%4;fs.append((v,w,w+4,v+4))
 fs.extend([(3,2,1,0),(96,97,98,99)]);mesh('Adolphe / curved rib',vs,fs,lim)
 for dx in [-.75,-.56,.56,.75]:
  z=1.972+.55*math.sqrt(1-(dx/.83)**2);cube('Adolphe / spandrel pier',(.80+dx,cy,(z+2.53)/2),(.05,.092,2.53-z+.008),lim,lid,.004)
 cube('Adolphe / parapet',(.8,cy,2.60),(1.75,.038,.081),lim,lid,.005)
cube('Adolphe / roadway',(.80,-.445,2.539),(1.76,.38,.051),lim,lid,.008)
for sy in [-1,1]:cube('Brass / long piping',(0,sy*1.242,.40),(3.68,.016,.022),gold,bevel=.003)
