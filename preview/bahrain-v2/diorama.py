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
def lathe(n,x,y,z,profile,m,N=24,flutes=False,jag=None):
 vs=[];fs=[]
 for k,(h,r) in enumerate(profile):
  for j in range(N):
   t=j*math.tau/N;rr=r*(.91 if flutes and j%2 else 1);vs.append((x+rr*math.cos(t),y+rr*math.sin(t),z+h+(jag[j] if jag and k==len(profile)-1 else 0)))
 for i in range(len(profile)-1):
  for j in range(N):a=i*N+j;b=i*N+(j+1)%N;fs.append((a,b,b+N,a+N))
 k=len(vs)-N;fs.extend([tuple(reversed(range(N))),tuple(range(k,k+N))]);o=mesh(n,vs,fs,m)
 for f in o.data.polygons[:-2]:f.use_smooth=not flutes
 return o


stone=mat('Fort / warm cut limestone',(.60,.416,.251),.76);coping=mat('Fort / capstone',(.81,.634,.421),.64);teal=mat('Enamel / tidal teal',(.018,.28,.31),.21,.35);timber=mat('Dhow / oiled teak',(.195,.067,.026),.38);cloth=mat('Dhow / woven sail',(.91,.77,.53),.63);pearl=mat('Nacre / pearl lustre',(.82,.89,.84),.17,.34)
# Raised enclosure with a genuine entrance between the front curtain walls.
z=2.044;cube('Fort / terraced foundation',(.27,.39,2.011),(2.40,1.03,.074),stone,lid,.03)
for x in [-.81,1.35]:cube('Fort / side rampart',(x,.39,z+.183),(.14,.82,.366),stone,lid,.017)
cube('Fort / rear curtain',(.27,.78,z+.18),(2.18,.13,.36),stone,lid,.012)
for x,w in [(-.41,.8),(.91,.88)]:cube('Fort / gate curtain',(x,-.01,z+.17),(w,.17,.34),stone,lid,.012)
for x in [-.81,1.35]:
 for y in [-.012,.79]:
  lathe('Fort / battered bastion',x,y,z,[(0,.208),(.28,.171),(.395,.17),(.412,.19),(.449,.19)],stone,24);lathe('Fort / parapet crown',x,y,z+.448,[(0,.187),(.057,.187),(.057,.139),(.012,.139)],coping,24)
# True stone arch of nine voussoirs.
for j in range(9):
 a=j*math.pi/9;b=(j+1)*math.pi/9;vs=[(.238+r*math.cos(t),y,z+.153+r*math.sin(t)) for y in [-.099,.081] for r,t in [(.16,a),(.251,a),(.251,b),(.16,b)]];mesh('Fort / gate voussoir',vs,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],coping)
for x in [.034,.442]:cube('Fort / gate pier',(x,-.01,z+.077),(.094,.18,.154),coping,lid,.004)
for j in range(17):cube('Fort / rear merlon',(-.68+j*.117,.78,z+.391),(.069,.126,.077),coping,lid,.005)
# Curved double-ended hull and cambered lateen canvas, foreground.
X=-.17;Y=-.58;egg('Harbour / tidal pool',(X,Y,1.981),(1.43,.44,.065),teal);vs=[];fs=[];N=17
for i in range(N):
 t=i/(N-1);u=2*t-1;w=.025+.205*math.sin(t*math.pi)**.74;rise=.15*abs(u)**2.7
 for yy,zz in [(-w,2.26),(-.72*w,2.18),(-.09*w,2.069),(.09*w,2.069),(.72*w,2.18),(w,2.26)]:vs.append((X+.99*u,Y+yy,zz+rise))
for i in range(N-1):
 for j in range(5):a=i*6+j;fs.append((a,a+6,a+7,a+1))
fs.extend([tuple(range(6)),tuple(reversed(range(6*(N-1),6*N)))]);mesh('Dhow / sheer hull',vs,fs,timber)
for j in [0,5]:tube('Dhow / gold gunwale',[vs[6*i+j] for i in range(N)],[.012]*N,gold,sides=6)
for i in [4,7,10,12]:cube('Dhow / thwart',(vs[6*i][0],Y,2.235),(.06,1.7*abs(vs[6*i][1]-Y),.035),timber,lid,.005)
tube('Dhow / mast',[(X-.12,Y,2.09),(X-.16,Y,3.00)],[.025,.014],timber);A=(X-.84,Y,2.39);B=(X+.43,Y,3.14);C=(X+.58,Y,2.36);tube('Dhow / lateen yard',[A,B],[.019,.013],timber);P=(X+.09,Y-.12,2.55);mesh('Dhow / drawing lateen',[A,B,C,P],[(0,3,1),(1,3,2),(2,3,0)],cloth);tube('Dhow / stay',[(X-.16,Y,3),(X-.9,Y,2.37)],[.006,.006],timber,sides=5)
egg('Nacre / pearl on shore',(1.29,-.50,2.12),(.149,.149,.149),pearl)
for j in range(13):
 x=-1.55+j*.25
 for sx in [-1,1]:egg('Nacre inlay / tessera',(x,-1.242,.56+sx*.035*math.sin(j*.8)),(.066,.009,.024),pearl,None,rot=sx*.43)
