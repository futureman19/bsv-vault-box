def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o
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

rails(.3,gold);rails(1.49,gold);stone=mat('Carved ivory limestone',(.69,.59,.45),.65);ash=mat('Golden limestone',(.50,.41,.29),.68)
blue=mat('Midnight teal tile',(.011,.113,.14),.24,.35);gild=mat('Fluted gilding',(.92,.49,.069),.25,.75);leaves=[mat('Rainforest '+str(i),c,.76) for i,c in enumerate([(.016,.085,.043),(.047,.19,.071),(.13,.24,.065)])]
for j in range(33):
 t=j*math.tau/33;egg('Architecture / forest crown',(1.29*math.cos(t),.67*math.sin(t),2.06),(random.uniform(.24,.38),random.uniform(.17,.26),random.uniform(.14,.29)),leaves[(j//3+j%2)%3])
block('marble terrace',0,0,2.12,1.94,1.14,.29,stone);block('prayer hall',0,0,2.42,1.26,.83,.40,blue);block('marble eave',0,0,2.62,1.34,.94,.07,stone)
for j in range(7):
 x=(j-3)*.172;block('arcade pier',x-.079,-.446,2.435,.034,.081,.31,stone);tube('Architecture / arcade',[(x+.079*math.cos(t*math.pi/8),-.463,2.51+.083*math.sin(t*math.pi/8)) for t in range(9)],[.016]*9,stone)
loft('dome drum',0,0,[(2.64,.51,.46),(2.72,.51,.46),(2.75,.54,.49)],stone,40)
def dome(n,x,y,z,r,h):
 o=loft(n,x,y,[(z+h*k,r*v,r*v) for k,v in [(0,.8),(.1,.96),(.26,1),(.44,.91),(.64,.68),(.82,.34),(.98,.045)]],gild,48)
 for v in o.data.vertices:
  q=v.co;t=math.atan2(q.y-y,q.x-x);f=1+.022*math.cos(24*t);q.x=x+(q.x-x)*f;q.y=y+(q.y-y)*f
 for p in o.data.polygons:p.use_smooth=True
 loft(n+' finial',x,y,[(z+.96*h,.045*r,.045*r),(z+1.03*h,.065*r,.065*r),(z+1.21*h,.005,.005)],gild,10)
dome('Jame Asr golden dome',0,0,2.745,.55,.56)
for x in [-.85,.85]:
 for y in [-.44,.44]:
  loft('minaret shaft',x,y,[(2.25,.11,.11),(2.36,.11,.11),(2.38,.074,.074),(2.79,.064,.064),(2.83,.094,.094),(2.87,.094,.094),(2.89,.057,.057),(3.04,.057,.057)],stone,12);dome('minaret crown',x,y,3.04,.089,.132)
