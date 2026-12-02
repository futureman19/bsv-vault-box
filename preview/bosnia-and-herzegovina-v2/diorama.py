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
water=mat('Neretva green',(.014,.35,.18),.2,.2);bank=mat('Olive bank',(.09,.16,.06),.77);copper=mat('Embossed copper',(.64,.26,.11),.32,.67);vs=[];fs=[]
for j in range(21):
 y=-1.08+j*.108;s=.15*math.sin(2.6*y);w=.51+.1*math.cos(4*y);vs.extend([(s-w,y,1.99),(s+w,y,1.99)])
 if j:k=2*j;fs.append((k-2,k-1,k+1,k))
mesh('Inlay / Neretva channel',vs,fs,water)
for sg in [-1,1]:
 egg('Architecture / riverbank',(sg*1.06,0,1.98),(.62,.9,.25),bank)
 for j in range(5):egg('Architecture / limestone outcrop',(sg*(.7+.14*j),.41*math.sin(3*j),2.025),(.20,.2,.15),ash)
for j in range(29):
 a=math.pi*j/29;b=math.pi*(j+1)/29;face('Stari Most voussoir',0,0,[(r*math.cos(t),2.09+h*math.sin(t)) for t,r,h in [(a,.99,.69),(b,.99,.69),(b,1.15,.83),(a,1.15,.83)]],.31,stone if j%4 else ash)
for sy in [-1,1]:tube('Architecture / parapet',[(1.14*math.cos(j*math.pi/34),sy*.16,2.11+.83*math.sin(j*math.pi/34)) for j in range(35)],[.036]*35,stone)
for x in [-1.1,1.1]:block('abutment',x,0,2.17,.3,.45,.34,ash)
loft('minaret shaft',1.13,.42,[(2.05,.14,.14),(2.28,.13,.13),(2.32,.092,.092),(2.87,.065,.065),(2.90,.115,.115),(2.96,.115,.115),(2.98,.061,.061),(3.13,.061,.061)],stone,16);loft('minaret spire',1.13,.42,[(3.13,.082,.082),(3.4,.008,.008)],mat('Patinated metal',(.038,.11,.105),.42,.55),16)
for sg in [-1,1]:
 cube('Panel / copper repousse',(sg*.99,-1.248,.91),(1.13,.032,.74),wood,bevel=.01)
 for j in range(3):
  pts=[]
  for k in range(65):
   t=k*math.tau/64;r=.13+.042*math.cos(8*t);pts.append((sg*(.63+j*.36)+r*math.cos(t),-1.269,.91+r*math.sin(t)))
  tube('Panel / embossed rosette',pts,[.013]*65,copper,None,sides=6)
