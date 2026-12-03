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

cloth=mat('Dyed lutindzi-inspired plait',(.5,.23,.12));maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long woven band',(0,sy*1.244,.78),(3.71,.012,1.10),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/1.10+.5
for sx in [-1,1]:
 o=cube('Sash / end woven band',(sx*1.863,0,.78),(.012,2.482,1.10),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/1.10+.5

# The entire miniature shares a tapered oval footprint. Both hills meet one watercourse.
loam=mat('Highveld / painted grass and exposed shale',(.24,.34,.09),.84)
attr=loam.node_tree.nodes.new('ShaderNodeVertexColor');attr.layer_name='Hillside';loam.node_tree.links.new(attr.outputs['Color'],loam.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
water=mat('Stream / green blue enamel',(.025,.30,.32),.20,.12)
def section(t):
 e=.035+.965*max(0,math.sin(math.pi*t))**.64
 return -1.61+3.22*t,e*(.31*math.sin(2*math.pi*t-.8)+.08),e,.155*e+.014
for side in (-1,1):
 vs=[];fs=[];colors=[];N=73;W=21
 for j in range(N):
  t=j/(N-1);x,mid,e,w=section(t)
  for k in range(W):
   u=k/(W-1);y=mid+side*(w+(e*(.96 if side>0 else .85)-side*mid-w)*u)
   crest=(.28+.22*math.exp(-((t-.33)/.20)**2)+.16*math.exp(-((t-.79)/.15)**2)) if side>0 else (.065+.076*math.exp(-((t-.59)/.23)**2))
   hump=max(0,math.sin(math.pi*u))**.86
   z=1.979+e*hump*crest*(1+.08*math.sin(12*t+4*u))-.015*u**8
   vs.append((x,y,z));s=.5+.5*math.sin(13*t+5*u+.7*math.sin(u*7));v=.8+.20*s+.13*hump
   stone=max(0,1-abs(u-.12)/.18)*math.exp(-((t-(.64 if side>0 else .29))/.105)**4);a=(.12+.11*s,.22+.084*s,.045+.031*s);b=(.32,.225,.145)
   colors.append(tuple(v*((1-stone)*i+stone*h) for i,h in zip(a,b))+(1,))
 for j in range(N-1):
  for k in range(W-1):
   a=j*W+k;q=(a,a+W,a+W+1,a+1);fs.append(q if side>0 else q[::-1])
 for j in (0,N-1):
  for k in range(W-1):
   a=j*W+k;i=len(vs);vs.extend([(xx,yy,1.960) for xx,yy,zz in vs[a:a+2]]);colors.extend(colors[a:a+2]);fs.append((a,a+1,i+1,i))
 o=mesh('Highveld / rolling bank',vs,fs,loam);c=o.data.color_attributes.new(name='Hillside',type='FLOAT_COLOR',domain='POINT')
 for el,col in zip(c.data,colors):el.color=col
 for f in o.data.polygons:f.use_smooth=True
vs=[]
for j in range(N):
 x,y,e,w=section(j/(N-1));vs.extend([(x,y+i*(w+.003),1.984) for i in (-1,1)])
# Split ledges rise out of the steeper bank, sharing its direction and color.
shale=mat('Gorge / weathered umber',(.265,.194,.125),.9)
for i,(t,l,h) in enumerate(((.58,.19,.094),(.65,.16,.083),(.715,.105,.060))):
 x,y,e,w=section(t);y+=w+.04
 profile=[(-l,-.013),(-.54*l,-.045),(.52*l,-.034),(l,.024),(.65*l,.104),(-.62*l,.114)]
 v=[(x+a,y+b,1.976) for a,b in profile]+[(x+a*.91,y+b+.015,1.99+h*(.72+.25*j/5)) for j,(a,b) in enumerate(profile)]
 mesh('Gorge / split ledge',v,[tuple(reversed(range(6))),tuple(range(6,12))]+[(j,(j+1)%6,(j+1)%6+6,j+6) for j in range(6)],shale)
mesh('River / valley stream',vs,[(i,i+2,i+3,i+1) for i in range(0,len(vs)-2,2)],water)

