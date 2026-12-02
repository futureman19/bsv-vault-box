def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=14,ring_count=8,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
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

from math import sin,cos,pi
forest=mat('Rainforest / deep emerald',(.027,.126,.07),.86);leaf=mat('Rainforest / sunlit jade',(.066,.239,.106),.75);fern=mat('Rainforest / olive crown',(.123,.242,.075),.82);rock=mat('Volcanic basalt',(.121,.117,.116),.87);scree=mat('Oxidized lava',(.235,.145,.094),.86);grass=mat('Upper grassland',(.209,.242,.099),.84)
# Irregular elongated volcanic ridge with a summit cleft, not a regular cone.
vs=[(.16,.20,2.929)];fs=[];zones=[];N=72;K=18
def surf(r,t):
 w=1+.052*sin(3*t+.6)+.039*cos(7*t-.6);x=.16*(1-r)+r*1.59*w*cos(t);y=.20*(1-r)+r*.88*w*sin(t);v=(1-r)**1.20*(1.05-.10*cos(2*t)*min(r*5,1)/2)+.08*sin(pi*r)*(cos(7*t+.9*r)+.45*sin(11*t-2*r));v-=.098*max(0,1-r/.10);return x,y,1.977+v
for k in range(1,K+2):
 r=min(k/K,1)
 for j in range(N):
  t=j*2*pi/N;x,y,z=surf(r,t);vs.append((x,y,z if k<=K else 1.95));a=1+(k-1)*N+j;b=1+(k-1)*N+(j+1)%N;fs.append((0,a,b) if k==1 else (a-N,a,b,b-N));zones.append(3 if r<.31+.035*sin(3*t) else 4 if r<.41+.03*sin(2*t+.3) else 2 if r<.53+.07*cos(5*t) else 0)
fs.append(tuple(reversed(range(1+K*N,1+(K+1)*N))));o=mesh('Volcano / Mount Cameroon massif',vs,fs,forest)
for m in [leaf,grass,rock,scree]:o.data.materials.append(m)
for f,i in zip(o.data.polygons,zones):f.material_index=i;f.use_smooth=True
for j in range(110):
 t=j*2.39996;r=.53+.427*random.random();x,y,z=surf(r,t);sz=random.uniform(.074,.135);egg('Canopy / forest crown',(x,y,z-.007),(sz*1.14,sz*.85,sz*.76),random.choice([forest,leaf,fern]))
# Raised long-snouted masks; facets, ear discs and rows of round glass beads.
red=mat('Mask / cinnabar',(.51,.051,.029),.52);dark=mat('Mask / dark carved base',(.11,.032,.023),.58);bead=mat('Bead / warm chalk',(.82,.70,.46),.33); jade=mat('Bead / green glass',(.078,.292,.156),.29)
for face in ['front','rear','left','right']:
 def pos(x,d,z):return (x,-1.24-d,z) if face=='front' else (-x,1.24+d,z) if face=='rear' else (-1.86-d,-x,z) if face=='left' else (1.86+d,x,z)
 def plaque(n,poly,m):
  vs=[pos(x,.002,z) for x,z in poly]+[pos(x,.025,z) for x,z in poly]+[pos(sum(x for x,z in poly)/len(poly),.048,sum(z for x,z in poly)/len(poly))];N=len(poly);fs=[tuple(reversed(range(N)))]+[(j,(j+1)%N,N+(j+1)%N,N+j) for j in range(N)]+[(N+j,N+(j+1)%N,2*N) for j in range(N)];return mesh(n,vs,fs,m,None)
 def dot(n,x,d,z,rx,rz,m):egg(n,pos(x,d,z),(rx,.025,rz) if face in ['front','rear'] else (.025,rx,rz),m,None)
 for x in ([-1.34,-.78,.78,1.34] if face in ['front','rear'] else [-.64,.64]):
  for sign in [-1,1]:
   dot('Band / round carved ear',x+sign*.132,.017,.865,.094,.092,dark);dot('Band / red ear inset',x+sign*.132,.04,.865,.059,.058,red)
  plaque('Band / tapered carved face',[(x-.105,.893),(x-.062,.97),(x+.062,.97),(x+.105,.893),(x+.062,.802),(x+.034,.62),(x,.553),(x-.034,.62),(x-.062,.802)],red)
  for sign in [-1,1]:dot('Band / eye bead',x+sign*.052,.046,.874,.021,.016,bead)
  for j in range(3):dot('Band / bead row',x,.042,.79-j*.055,.014,.014,bead if j%2==0 else jade)
