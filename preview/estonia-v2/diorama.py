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
stone=mat('Limestone plaster',(.74,.62,.42));copper=mat('Verdigris copper',(.047,.24,.18),.37,.43);tile=mat('Burnt clay tiles',(.46,.10,.047));dark=mat('Deep belfry shadow',(.019,.039,.041));water=mat('Peat pool enamel',(.012,.095,.124),.13,.31);moss=mat('Sphagnum hummocks',(.17,.245,.074));amber=mat('Polished honey amber',(.72,.245,.021),.18,.23);cloth=mat('Kihnu inspired striped knit',(.4,.038,.03));maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long woven band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end woven band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5

ring('Bog / hummock shore',0,0,1.51,.88,[(1,1.97),(.95,2.043),(.89,2.071)],moss,irreg=.075)
ring('Bog / open peat lake',-.26,-.30,.96,.37,[(1,2.067),(.994,2.08)],water,irreg=.14)
for j in range(13):
 a=j*.39+.4;x=1.14*math.cos(a);y=.61*math.sin(a);egg('Bog / sphagnum hummock',(x,y,2.068),(.112+.025*(j%3),.073,.043),moss)
for x,y,h,r in [(-.82,.17,.44,.16),(0,.44,.66,.19),(.94,.13,.50,.145)]:
 cube('Tallinn / limestone tower',(x,y,2.063+h/2),(2*r,2*r,h),stone,lid,.012);cube('Tallinn / cornice',(x,y,2.04+h),(2.18*r,2.18*r,.06),stone,lid,.008)
 for dx in [-.055,.055]:cube('Tallinn / lancet',(x+dx,y-r-.003,2.06+h-.13),(.036,.009,.123),dark,lid,.01)
 z=2.066+h;ring('Tallinn / spire',x,y,r*1.55,r*1.55,[(1,z),(.65,z+.102),(.37,z+.21),(.3,z+.255),(.032,z+.39+h*.22)],copper,N=8,irreg=0)
for j,(x,y) in enumerate([(-1.05,.02),(-.56,.02),(-.29,.17),(.31,.16),(.57,.13),(1.1,-.05)]):
 w=.24;h=.16+.05*(j%2);cube('Tallinn / merchant house',(x,y,2.062+h/2),(w,.23,h),stone,lid,.008);z=2.062+h;v=[(x+dx,y+dy,z+dz) for dy in [-.126,.126] for dx,dz in [(-.14,0),(.14,0),(0,.144)]];mesh('Tallinn / gabled roof',v,[(0,1,2),(5,4,3),(3,4,1,0),(4,5,2,1),(5,3,0,2)],tile)
for sign in [-1,1]:
 for j in range(5):egg('Inlay / honey amber cabochon',(sign*(.49+.273*j),-1.247,1.185),(.102,.022,.044),amber,None)
