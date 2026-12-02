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


glass=mat('Caspian blue glazing',(.039,.23,.39),.18,.61); rim=mat('Reflective sill ribbons',(.37,.62,.73),.25,.68);clay=mat('Folded ash clay',(.26,.19,.145),.73);wet=mat('Wet grey mud',(.115,.122,.113),.17)
cube('Flame / shared terrace',(-.36,.37,2.006),(2.35,.90,.075),rim,lid,.03)
for k,(x,y,h,bend) in enumerate([(-1.07,.29,1.03,-.17),(-.37,.57,1.34,.28),(.42,.22,1.16,.31)]):
 vs=[];fs=[];N=24;levels=[]
 for j in range(19):
  t=j/18;w=.22*(.84+.24*math.sin(t*math.pi))*(1-.975*t**2.6);dx=bend*t**2-.07*math.sin(2*math.pi*t);cy=y+.07*t;levels.append((x+dx,cy,2.041+h*t,w))
  for a in range(N):
   ang=a*math.tau/N;vs.append((x+dx+w*math.cos(ang),cy+w*.69*math.sin(ang),2.041+h*t))
 for j in range(18):
  for a in range(N):i=j*N+a;b=j*N+(a+1)%N;fs.append((i,b,b+N,i+N))
 fs.extend([tuple(reversed(range(N))),tuple(range(18*N,19*N))]);o=mesh('Flame / curved tower '+str(k+1),vs,fs,glass)
 for f in o.data.polygons[:-2]:f.use_smooth=True
 for j,(cx,cy,cz,w) in enumerate(levels[1:-2]):
  pts=[(cx+w*math.cos(a*math.tau/N),cy+.69*w*math.sin(a*math.tau/N),cz) for a in range(N+1)];tube('Flame / glazing sill',pts,[.007]*len(pts),rim,sides=5)
X=.78;Y=-.40;N=52;vs=[];fs=[]
for k,(r,z) in enumerate([(.72,1.976),(.62,2.004),(.43,2.085),(.30,2.20),(.215,2.30),(.155,2.305),(.115,2.211)]):
 for j in range(N):
  a=j*math.tau/N;w=1+.08*math.sin(5*a)+.043*math.cos(9*a+k*.31)+.05*math.sin(13*a);vs.append((X+r*w*math.cos(a),Y+r*.76*w*math.sin(a),z+(0 if k in [0,6] else .014*math.sin(7*a+k*.1))))
for k in range(6):
 for j in range(N):a=k*N+j;b=k*N+(j+1)%N;fs.append((a,b,b+N,a+N))
mesh('Crater / folded cone and vent',vs,fs,clay);egg('Crater / mud pool',(X,Y,2.208),(.135,.102,.014),wet)
