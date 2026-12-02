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
water=mat('Tanganyika blue lacquer',(.016,.24,.34),.19,.17);wave=mat('Lake blue glints',(.09,.46,.52),.24);land=mat('Hill / tea leaf',(.083,.225,.074),.82);land2=mat('Hill / sunlit grass',(.236,.355,.104),.8);land3=mat('Hill / deep folds',(.041,.159,.072),.87)
def isle(n,x,y,rx,ry,h,m,phase):
 vs=[(x,y,1.977+h)];fs=[];N=52
 for k in range(1,12):
  r=k/10
  for j in range(N):
   t=j*2*pi/N;rr=min(r,1)*(1+.055*sin(3*t+phase)+.045*cos(5*t-phase));z=1.977+h*(max(0,1-r*r)**.8)*(.98+.20*r*sin(3*t+phase)+.11*r*cos(5*t)) if k<=10 else 1.958
   vs.append((x+rx*rr*cos(t),y+ry*rr*sin(t),z))
   a=1+(k-1)*N+j;b=1+(k-1)*N+(j+1)%N;fs.append((0,a,b) if k==1 else (a-N,a,b,b-N))
 fs.append(tuple(reversed(range(1+10*N,1+11*N))));o=mesh(n,vs,fs,m)
 for f in o.data.polygons:f.use_smooth=True
 return o
isle('Lake / Tanganyika',-.08,-.32,1.48,.57,.035,water,1.6)
isle('Hills / distant ridge',.23,.45,1.38,.49,.52,land2,1.4);isle('Hills / middle fold',.69,.08,.94,.42,.39,land,.2);isle('Hills / drum promontory',-.63,.12,.70,.54,.29,land3,-.4)
for j in range(7):
 x=-.9+j*.24;y=-.63+.075*sin(j*2);tube('Lake / rippled glint',[(x,y,2.008),(x+.066,y+.014,2.012),(x+.15,y+.013,2.005)],[.003,.009,.002],wave,sides=6)
m=mat('Drum / carved umber',(.30,.087,.033),.48);skin=mat('Drum / tawny hide',(.72,.48,.235),.68);rim=mat('Drum / dark binding',(.115,.048,.018),.52);x=-.64;y=.13;z=2.215
lathe('Drum / carved karyenda body',x,y,z,[(0,.19),(.09,.22),(.48,.327),(.72,.37),(.82,.357)],m,48,True)
lathe('Drum / fitted hide head',x,y,z,[(.763,.37),(.828,.384),(.853,.364)],skin,64)
for h,r in [(.08,.216),(.23,.258),(.70,.369)]:lathe('Drum / carved collar',x,y,z,[(h,r),(h+.014,r+.008),(h+.031,r+.001)],rim,48)
for j in range(16):
 t=j*pi/8;a=cos(t);b=sin(t);tube('Drum / hide tension peg',[(x+a*.343,y+b*.343,z+.686),(x+a*.39,y+b*.39,z+.698)],[.014,.023],rim,sides=8);tube('Drum / short hide tab',[(x+a*.373,y+b*.373,z+.797),(x+a*.367,y+b*.367,z+.694)],[.018,.012],skin,sides=7)
