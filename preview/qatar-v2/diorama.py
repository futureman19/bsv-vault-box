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

ivory=mat('Nacre ivory',(.92,.82,.67),.22,.21); dark=mat('Obsidian',(.028,.021,.023),.34); maroon=mat('Garnet enamel',(.24,.016,.044),.25,.36);sand=mat('Sandstone',(.69,.46,.23),.63);glass=mat('Sea glass',(.085,.31,.34),.24,.5); silver=mat('Brushed platinum',(.53,.61,.62),.32,.55)

# Skyline on a low projecting corniche.
cube('Skyline / corniche',(0,.39,2.01),(3.12,.58,.09),maroon,lid,.04); z=2.05
lathe('Doha / domed envelope',-.52,.4,z,[(0,.235),(.71,.235),(.84,.217),(.96,.14),(1.015,.032),(1.10,.009)],maroon)
for j in range(8):
 for sign in [-1,1]:
  pts=[]
  for k in range(13):
   h=.73*k/12;t=j*math.tau/8+sign*1.6*k/12;pts.append((-.52+.235*math.cos(t),.4+.235*math.sin(t),z+h))
  tube('Doha / diagonal veil',pts,[.009]*13,gold,sides=5)
lathe('Torch / flared crown',.20,.46,z,[(0,.16),(.1,.155),(.45,.085),(.73,.12),(.87,.20),(.94,.185),(.97,.12),(1.17,.08),(1.27,.014)],silver)
for h,r in [(.20,.141),(.32,.118),(.50,.10),(.65,.118),(.81,.174),(.89,.199),(.98,.125),(1.05,.11)]:lathe('Torch / gallery',.2,.46,z+h,[(0,r),(.022,r)],maroon)
for x,h,sg in [(-1.12,.61,-1),(.8,.77,1),(1.24,.48,-1)]:
 vs=[(x+dx+(.065*sg if top else 0),.4+dy,z+(h+.38*dx*sg if top else 0)) for top in [0,1] for dx,dy in [(-.16,-.16),(.16,-.16),(.16,.16),(-.16,.16)]];mesh('Skyline / asymmetric sail',vs,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],glass)
 for i in range(1,5):cube('Skyline / facade rail',(x+.065*sg*i/5,.236,z+h*i/6),(.30,.016,.013),silver,lid,.003)
# Heraldic animal, individual limbs, mask, ears and horns.
x=-.65;y=-.48
for a in [-1,1]:
 for b in [-1,1]:
  X=x+.21*a;Y=y+.085*b;tube('Oryx / leg',[(X,Y,2.35),(X+.038*a,Y,2.17),(X+.055*a,Y,1.978)],[.05,.030,.024],ivory);egg('Oryx / hoof',(X+.055*a-.012,Y,2.003),(.041,.034,.029),dark)
egg('Oryx / torso',(x,y,2.38),(.355,.145,.177),ivory);egg('Oryx / neck',(x-.27,y,2.50),(.111,.105,.176),ivory,rot=-.52);egg('Oryx / head',(x-.39,y,2.60),(.135,.092,.105),ivory);egg('Oryx / muzzle',(x-.49,y,2.56),(.08,.067,.052),dark)
for a in [-1,1]:
 egg('Oryx / eye',(x-.424,y+a*.084,2.625),(.024,.017,.019),dark);tube('Oryx / ear',[(x-.33,y+a*.057,2.63),(x-.26,y+a*.13,2.70)],[.038,.009],ivory);tube('Oryx / horn',[(x-.37,y+a*.041,2.66),(x-.31,y+a*.055,2.80),(x-.18,y+a*.092,3.01),(x-.09,y+a*.105,3.13)],[.026,.021,.014,.0025],dark)
tube('Oryx / tail',[(x+.30,y,2.43),(x+.40,y,2.33),(x+.43,y,2.21)],[.023,.016,.028],dark)
# Rippling double-sided nacre shell with radial ribs and a pearl.
X=.75;Y=-.43; rings=[(.13,1.979),(.58,2.018),(1,2.15)];vs=[];fs=[];N=64
for r,h in rings:
 for j in range(N):
  t=math.tau*j/N;w=1+.045*math.cos(12*t);vs.append((X+.53*r*w*math.cos(t),Y+.36*r*w*math.sin(t),h+.035*r*r*math.cos(12*t)))
for a in range(2):
 for j in range(N):i=a*N+j;b=a*N+(j+1)%N;fs.append((i,b,b+N,i+N))
fs.append(tuple(range(N)));mesh('Pearl / scalloped oyster',vs,fs,ivory);egg('Pearl / solitaire',(X,Y,2.215),(.183,.183,.183),ivory)
