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
cloth=mat('Tide-line glazed inlay',(.8,.8,.8),.29);maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.18),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.18+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.18),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.18+.5

sea=mat('Outer reef / deep teal',(.012,.24,.24),.21);aqua=mat('Shallow lagoon',(.044,.61,.51),.18);sand=mat('Ochre reef shelf',(.54,.33,.12),.68);chalk=mat('Sunlit coral limestone',(.91,.83,.66),.64);shadow=mat('Weathered limestone pockets',(.56,.41,.22),.74);froth=mat('Breaker foam',(.75,.90,.80),.32)
ring('Reef / deep platform',0,0,1.66,.96,[(.95,1.974),(1,2.014)],sea,85,.044)
ring('Reef / shallow flat',.04,.01,1.48,.81,[(1,2.01),(.99,2.031)],aqua,85,.055)
ring('Reef / ochre strand',.12,.13,1.16,.51,[(1,2.027),(.93,2.074)],sand,85,.09)
# Nonconcentric fluting, hoods, toe scree and recessed honeycomb faces.
for i,(x,y,r,h) in enumerate([(-.90,.16,.18,.34),(-.60,.20,.28,.76),(-.22,.29,.24,.55),(.11,.26,.25,.88),(.47,.29,.21,.64),(.82,.19,.26,.51),(1.05,.08,.14,.26),(-.21,-.15,.16,.29),(.35,-.18,.17,.34),(-.62,-.10,.13,.22)]):
 N=19;v=[];fs=[];noise=[random.uniform(.80,1.21) for _ in range(N)];tip=[random.uniform(-.075,.075) for _ in range(N)]
 for k,(z,scale) in enumerate([(0,1.12),(.16,.83),(.41,.65),(.62,.83),(.80,.75),(.96,.45),(1,.21)]):
  for j in range(N):
   t=math.tau*j/N+i*.7;rad=r*scale*noise[j]*(1+.15*math.sin(4*t+z));v.append((x+rad*math.cos(t)+.08*h*z,y+.78*rad*math.sin(t)+.05*z*h,2.063+h*(z+(tip[j] if k else 0))))
 for k in range(6):
  for j in range(N):a=k*N+j;b=k*N+(j+1)%N;fs.append((a,b,b+N,a+N))
 fs.extend([tuple(reversed(range(N))),tuple(range(6*N,7*N))]);o=mesh('Pinnacle / undercut limestone',v,fs,chalk);o.data.materials.append(shadow)
 for f in o.data.polygons:
  if f.index//N in (0,1,2) and (f.index//N==0 or random.random()<.18):f.material_index=1
for i in range(22):
 a=math.tau*i/22;pts=[]
 for j in range(8):
  t=a+.019*j;w=1+.044*(math.sin(3*t+.4)+.55*math.cos(7*t));pts.append((1.59*w*math.cos(t),.91*w*math.sin(t),2.018))
 tube('Reef / broken surf',pts,[.002,.006,.012,.014,.012,.009,.006,.002],froth,sides=6)
