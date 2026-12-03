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

sin,cos,pi=math.sin,math.cos,math.pi
foam=mat('Spindrift porcelain',(.80,.90,.90),.35);surf=mat('Storm cobalt enamel',(.018,.075,.146),.29);swell=mat('Ocean glint',(.042,.18,.255),.28);stone=mat('Wet basalt',(.045,.066,.082),.55);ridge=mat('Raised bathymetry',(.082,.21,.235),.52);lamp=mat('Amber Fresnel lens',(.98,.55,.10),.18,.2);ink=mat('Midnight band',(.017,.03,.046),.25)
# Continuous wave fields, not decal strips: asymmetrically curled crests and changing depth.
for end in (False,True):
 for sign in (-1,1):
  length=2.04 if end else 3.67
  def pt(u,z,d):return (sign*(1.86+d),u,z) if end else (u,sign*(1.24+d),z)
  vs=[];fs=[];N=75;M=29
  for j in range(M):
   z=.12+1.41*j/(M-1)
   for i in range(N):
    u=length*(i/(N-1)-.5);phase=14*z+2.5*sin(u*3-z*2)+u*3+.7*sin(6*u+2*z);h=(.5+.5*cos(phase))**3;vs.append(pt(u,z,.006+.045*h))
    if j and i:
     a=j*N+i;f=(a-N-1,a-N,a,a-1);fs.append(f if (end and sign>0) or (not end and sign<0) else f[::-1])
  o=mesh('Case / carved wave field',vs,fs,surf,None)
  for f in o.data.polygons:f.use_smooth=True
  for j in range(3):
   for i in range(4 if not end else 2):
    u=-length/2+.07+(i+.12*(j%2))*length/(4 if not end else 2);pts=[pt(u+.49*t/16,.34+j*.39+.10*sin(u*3+t*.17+j),.043+.009*sin(t*pi/16)) for t in range(17)];tube('Case / broken foam lip',pts,[.002+.011*sin(t*pi/16) for t in range(17)],foam,None,5)
# Split central ridge, lifted like a relief chart: asymmetric ridgeline and lateral spurs.
for side in (-1,1):
 vs=[];fs=[]
 for i in range(49):
  t=i/48;x=-1.61+3.20*t;y=-.62+.90*t+.14*sin(9*t)+.075*sin(22*t);env=.2+.8*sin(pi*t)**.62
  for j,(w,h) in enumerate([(.038,-.005),(.085,.22),(.145,.31),(.24,.15),(.40,.055),(.48,-.005)]):
   vs.append((x,y+side*(w*(.69+.31*env)+.018*sin(35*t+j)),1.977+env*h*(.7+.3*sin(52*t+side*.9))));
   if i and j:
    a=i*6+j;f=(a-7,a-1,a,a-6);fs.append(f if side>0 else f[::-1])
 o=mesh('Rift / serrated basalt flank',vs,fs,ridge);o.data.materials.append(stone)
 for f in o.data.polygons:f.material_index=int(f.index%5==0)
x,y=-.83,.57
ring('Beacon / skerry',x,y,.50,.35,[(1,1.972),(.93,2.045),(.68,2.17),(.39,2.25)],stone,13,.13)
for i in range(3):
 z=2.245+.177*i;ring('Beacon / tower course',x,y,.167,.167,[(1-i*.105,z),(.895-i*.105,z+.177)],foam if i!=1 else ink,22,0)
ring('Beacon / gallery deck',x,y,.177,.177,[(.77,2.766),(1,2.79),(1,2.81)],gold,24,0)
for i in range(12):
 a=i*math.tau/12;dx=.16*cos(a);dy=.16*sin(a);tube('Beacon / rail stanchion',[(x+dx,y+dy,2.808),(x+dx,y+dy,2.89)],[.006]*2,gold,sides=6)
pts=[(x+.16*cos(i*math.tau/36),y+.16*sin(i*math.tau/36),2.885) for i in range(37)];tube('Beacon / gallery rail',pts,[.008]*37,gold,sides=7)
ring('Beacon / lens',x,y,.104,.104,[(1,2.808),(.94,2.976)],lamp,12,0)
for i in range(6):
 a=i*math.tau/6;tube('Beacon / lantern mullion',[(x+.104*cos(a),y+.104*sin(a),2.808),(x+.1*cos(a),y+.1*sin(a),2.977)],[.009]*2,ink,sides=6)
ring('Beacon / copper roof',x,y,.15,.15,[(1,2.974),(.97,2.992),(.07,3.085)],gold,18,0)
for i in range(16):
 xx=-1.55+(i%8)*.425;yy=-.83 if i<8 else .83;yy+=.071*sin(i*4);pts=[(xx+t*.024,yy+.055*sin(t*.29+i),1.982+.026*sin(pi*t/12)) for t in range(13)];tube('Surf / breaking swell',pts,[.003+.014*sin(pi*t/12) for t in range(13)],swell if i%3 else foam,sides=6)
