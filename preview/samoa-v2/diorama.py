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
sand=mat('Warm coral sand',(.72,.51,.28));water=mat('Shallow aqua',(.035,.43,.45),.25);surf=mat('Sea foam',(.73,.87,.74));timber=mat('Oiled posts',(.235,.102,.039));thatch=mat('Bundled pandanus ochre',(.47,.258,.092));light=mat('Sunlit thatch tips',(.61,.37,.15));white=mat('Frangipani ivory',(.99,.92,.7));heart=mat('Frangipani heart',(.98,.50,.034));leaf=mat('Glossy leaves',(.075,.235,.08));cloth=mat('Suspended printed siapo',(.7,.45,.22));maptex(cloth,'shell.png','Base Color')
ring('Beach / tidal shelf',0,0,1.67,.96,[(1,1.969),(1,2.018)],water);ring('Beach / dune',.06,.12,1.52,.79,[(1,2.010),(.96,2.079)],sand)
for i in range(3):
 pts=[]
 for j in range(19):
  t=3.71+i*.49+j*.023;w=1+.03*(math.sin(3*t+.4)+.55*math.cos(7*t));pts.append((1.62*w*math.cos(t),.92*w*math.sin(t),2.018))
 tube('Beach / foam lace',pts,[.009]*19,surf,sides=5)
cx=.13;cy=.14;ring('Fale / raised floor',cx,cy,1.02,.56,[(1,2.068),(1,2.155)],timber,irreg=0);posts=[]
for i in range(10):
 t=math.tau*i/10;x=cx+.91*math.cos(t);y=cy+.46*math.sin(t);posts.append((x,y));tube('Fale / upright',[(x,y,2.15),(x,y,2.614)],[.041,.036],timber)
 for z in [2.205,2.53]:tube('Fale / cord lashing',[(x,y,z),(x,y,z+.019)],[.043,.043],thatch)
# Overlapping oval courses taper into a rounded crown.
for k in range(7):
 a=k/7*1.48;b=(k+1)/7*1.48;ring('Fale / thatch course',cx,cy,1.09,.67,[(math.cos(a),2.586+.42*math.sin(a)),(math.cos(a)*1.012,2.603+.42*math.sin(a)),(math.cos(b),2.605+.42*math.sin(b))],light if k%3==1 else thatch,irreg=.008)
for j in range(55):
 t=j*math.tau/55;x=cx+1.09*math.cos(t);y=cy+.67*math.sin(t);tube('Fale / eave straw',[(x,y,2.58+.013*math.sin(5*t)),(cx+1.025*math.cos(t),cy+.637*math.sin(t),2.715)],[.009,.006],light,sides=5)
# Rear-left bay: curved, UV-mapped fabric, leaving the central front bays clear.
A=posts[4];B=posts[5];vs=[];fs=[]
for j in range(13):
 u=j/12;x=A[0]*(1-u)+B[0]*u-.015*math.sin(u*math.tau*2);y=A[1]*(1-u)+B[1]*u;drop=.045*math.sin(math.pi*u);vs.extend([(x,y,2.54-drop),(x,y,2.25-drop)])
 if j:fs.append((2*j-2,2*j-1,2*j+1,2*j))
o=mesh('Siapo / hanging cloth',vs,fs,cloth);uvl=o.data.uv_layers.new();
for poly in o.data.polygons:
 for li in poly.loop_indices:
  v=o.data.loops[li].vertex_index;uvl.data[li].uv=((v//2)/24,.80 if v%2==0 else .18)
for j,(x,y,r) in enumerate([(-1.15,-.19,.115),(-.94,-.39,.11),(-1.23,.06,.093),(1.14,-.29,.09),(1.27,-.12,.097)]):
 for k in range(5):
  t=math.tau*k/5+j;dx=r*.64*math.cos(t);dy=r*.64*math.sin(t);o=egg('Frangipani / petal',(x+dx,y+dy,2.132),(r*.77,r*.41,.027),white);o.rotation_euler.z=t+.31
 egg('Frangipani / heart',(x,y,2.15),(.036,.036,.024),heart);o=egg('Frangipani / leaf',(x+.077,y+.052,2.088),(.17,.062,.027),leaf);o.rotation_euler.z=j*.71
