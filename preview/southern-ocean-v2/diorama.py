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

snow=mat('Wind crust',(.82,.92,.94),.43);ice=mat('Compressed turquoise ice',(.18,.58,.65),.33);blue=mat('Blue shadow ice',(.075,.34,.42),.36);chalk=mat('Porcelain plumage',(.95,.91,.78),.38);dark=mat('Soot wing tips',(.022,.024,.032));pink=mat('Blush bill',(.83,.37,.28));pales=[mat('Sea ice / '+str(i),c,.4) for i,c in enumerate([(.68,.85,.87),(.52,.76,.80),(.78,.89,.91),(.59,.81,.84)])]
# Voronoi partitions clipped against the actual panel: shrink independently for visible leads.
def cells(w,h,n,m):
 pts=[((i+random.uniform(.17,.83))*w/n-w/2,(j+random.uniform(.13,.87))*h/m-h/2) for j in range(m) for i in range(n)]
 for x,y in pts:
  poly=[(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
  for xx,yy in pts:
   if (xx,yy)==(x,y):continue
   dx,dy=xx-x,yy-y;c=(xx*xx+yy*yy-x*x-y*y)/2;new=[]
   for a,b in zip(poly,poly[1:]+poly[:1]):
    da=a[0]*dx+a[1]*dy-c;db=b[0]*dx+b[1]*dy-c
    if da<=0:new.append(a)
    if (da<0)!=(db<0):
     t=da/(da-db);new.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
   poly=new
  yield x,y,poly

def plate(n,x,y,poly,fn,depth,shrink,top,p):
 vs=[];N=len(poly);fs=[]
 for mul,h in [(shrink,-.002),(shrink,depth*.72),(shrink-.032,depth)]:
  vs.extend(fn(x+(a-x)*mul,y+(b-y)*mul,h) for a,b in poly)
 for i in range(2):
  for j in range(N):a=N*i+j;b=N*i+(j+1)%N;fs.append((a,b,b+N,a+N))
 fs.extend([tuple(reversed(range(N))),tuple(range(2*N,3*N))]);o=mesh(n,vs,fs,ice,p);o.data.materials.append(top);o.data.polygons[-1].material_index=1
for end in (False,True):
 for sign in (-1,1):
  def fn(u,v,d):return (sign*(1.86+d),sign*u,v+.83) if end else (-sign*u,sign*(1.24+d),v+.83)
  for x,y,poly in cells(2.06 if end else 3.67,1.41,5 if end else 8,3):plate('Case / pack-ice plate',x,y,poly,fn,random.uniform(.018,.04),.945,random.choice(pales),None)
for x,y,poly in cells(3.54,2.19,8,4):plate('Floe / drifting plate',x,y,poly,lambda a,b,c:(a,b,1.978+c),random.uniform(.028,.083),random.uniform(.66,.92),random.choice(pales),lid)
# Offset ledges and asymmetric cliff facets on the tabular berg.
x,y=.76,.30
for n,rx,ry,levels,m in [('submerged toe',.78,.57,[(1,1.973),(.98,2.075),(.80,2.175)],blue),('fractured ledge',.68,.48,[(1,2.087),(.91,2.255),(.80,2.32)],ice)]:ring('Berg / '+n,x,y,rx,ry,levels,m,15,.081)
vs=[];fs=[];N=16
for i,(sc,z) in enumerate([(1,2.19),(.94,2.39),(.91,2.60),(.85,2.67)]):
 for j in range(N):
  t=math.tau*j/N;w=1+.105*math.sin(3*t)+.06*math.cos(5*t+i*.4);vs.append((x+.62*sc*w*math.cos(t)+i*.018,y+.40*sc*w*math.sin(t),z+.043*math.sin(3*t)+.04*math.cos(t)))
for i in range(3):
 for j in range(N):a=i*N+j;b=i*N+(j+1)%N;fs.extend([(a,b,b+N),(a,b+N,a+N)])
vs.append((x+.05,y,2.69));fs.extend((3*N+j,3*N+(j+1)%N,4*N) for j in range(N));o=mesh('Berg / tabular crown',vs,fs,ice);o.data.materials.append(snow);o.data.materials.append(blue)
for f in o.data.polygons:f.material_index=1 if f.index>=64 else (2 if f.index%13<3 else 0)
# Banked bird on fine curved brass display pin; tapered aerofoil sections with handed feathers.
x,y,z=-.63,-.29,2.74
tube('Albatross / display pin',[(x+.10,y+.1,1.977),(x+.10,y+.1,2.25),(x+.08,y+.08,2.51),(x,y,2.71)],[.019,.015,.012,.011],gold)
egg('Albatross / breast',(x,y,z),(.087,.232,.084),chalk);egg('Albatross / head',(x,y-.20,z+.035),(.067,.09,.064),chalk);tube('Albatross / hooked bill',[(x,y-.259,z+.038),(x,y-.344,z+.035),(x,y-.37,z+.006)],[.030,.021,.006],pink)
for sign in [-1,1]:
 egg('Albatross / eye',(x+sign*.057,y-.239,z+.056),(.012,.012,.011),dark)
 vs=[];fs=[]
 for span,sweep,chord,dh in [(0,.02,.21,0),(.23,-.018,.205,.047),(.47,-.055,.17,.092),(.68,-.016,.102,.11),(.86,.07,.010,.095)]:
  zz=z+dh+sign*span*.16
  for oy,oh in [(-.53,.0),(-.08,.023),(.47,0),(-.08,-.018)]:vs.append((x+sign*span,y+sweep+chord*oy,zz+oh))
 for j in range(4):
  for a in range(4):b=(a+1)%4;fs.append((j*4+a,j*4+b,j*4+b+4,j*4+a+4))
 fs.extend([(0,3,2,1),(16,17,18,19)]);o=mesh('Albatross / banked wing',vs,fs,chalk);o.data.materials.append(dark)
 for f in o.data.polygons:f.material_index=int(8<=f.index<16 or f.index==17)
 for j in range(3):egg('Albatross / tail feather',(x+sign*(.011+.016*j),y+.20,z-.011),(.023,.105,.015),dark)
