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

for sx in [-1,1]:
 for sy in [-1,1]:
  cube('Gold / cap',(sx*1.72,sy*1.04,1.983),(.23,.23,.034),gold,lid,.012)
  egg('Gold / stud',(sx*1.72,sy*1.04,2.002),(.033,.033,.017),gold)
from math import sin,cos,pi
sea=mat('Water / Caribbean turquoise',(.009,.42,.44),.19,.17);foam=mat('Water / milky spray',(.62,.91,.83),.25);shoal=mat('Coral sand',(.78,.61,.38));steel=mat('Fish / silver scales',(.30,.53,.60),.24,.55);wing=mat('Fish / deep indigo wings',(.033,.17,.28),.28,.38);ray=mat('Fish / azure fin rays',(.22,.61,.72),.25,.38);black=mat('Eye / obsidian',(.004,.013,.022),.18);ivory=mat('House / ivory joinery',(.95,.85,.65));paint=mat('House / butter yellow boards',(.95,.63,.24));red=mat('House / vermilion tin',(.58,.044,.021),.35,.18);amber=mat('Rum gold / amber girdle',(.56,.24,.045),.31,.56)
for sy in [-1,1]:cube('Rum band / long',(0,sy*1.244,.50),(3.72,.015,.16),amber,bevel=.004)
for sx in [-1,1]:cube('Rum band / end',(sx*1.864,0,.50),(.015,2.48,.16),amber,bevel=.004)
cube('Surf / water',(0,0,1.991),(3.30,1.92,.029),sea,lid,.012)
ring('House / limestone strand',.72,.34,.81,.47,[(1,2.001),(.83,2.106)],shoal)
x=.68;y=.31;z=2.132
for sx in [-1,1]:
 for sy in [-1,1]:cube('House / foundation block',(x+.36*sx,y+.20*sy,2.11),(.11,.11,.10),wood,lid)
cube('House / clapboard walls',(x,y,z+.229),(.87,.53,.46),paint,lid)
for i in range(6):cube('House / board lip',(x,y-.265,z+.039+i*.068),(.865,.012,.016),ivory,lid,.002)
for xx in [-.28,.28]:
 cube('House / sash',(x+xx,y-.281,z+.263),(.18,.027,.22),ivory,lid);cube('House / window',(x+xx,y-.3,z+.263),(.135,.013,.17),wing,lid,.003)
 for k in [-1,1]:cube('House / shutter',(x+xx+k*.099,y-.296,z+.263),(.048,.022,.20),red,lid,.002)
cube('House / doorway',(x,y-.287,z+.17),(.143,.035,.32),wing,lid,.005)
for sx in [-1,1]:
 a=x+sx*.433;mesh('House / gable',[(a,y-.265,z+.452),(a,y+.265,z+.452),(a,y,z+.718)],[(0,1,2)],ivory)
for sy in [-1,1]:
 o=cube('House / red pitched roof',(x,y+sy*.147,z+.576),(.99,.437,.036),red,None,.005);o.rotation_euler.x=-sy*.785;parent(o)
 for j in range(10):tube('House / raised tin seam',[(x-.44+j*.098,y,z+.747),(x-.44+j*.098,y+sy*.294,z+.453)],[.007,.007],red,sides=5)
for i in range(9):
 x=-1.37+.31*i;y=-.58+.21*sin(i*2.5);q=[(x+j*.022,y+.06*sin(pi*j/14),2.008+.012*sin(pi*j/14)) for j in range(15)];tube('Surf / foam curl',q,[.003+.013*sin(pi*j/14) for j in range(15)],foam,sides=6)
# One cast fish; the curved spray stem meets the lower caudal fork.
tube('Surf / leaping spray',[(-.27,-.25,2.005),(-.10,-.25,2.095),(.016,-.25,2.22),(-.04,-.25,2.32)],[.12,.08,.041,.023],foam)
cx=-.64;cy=-.25;cz=2.59
egg('Fish / sleek body',(cx,cy,cz),(.50,.115,.13),steel,rot=.18)
for side in [-1,1]:
 egg('Fish / eye',(cx-.38,cy+side*.063,cz+.091),(.033,.017,.031),black)
 root=(cx-.15,cy+side*.061,cz+.02);verts=[root,(cx+.20,cy+side*.59,cz+.23),(cx+.43,cy+side*.70,cz+.25),(cx+.36,cy+side*.31,cz+.084),(cx+.22,cy+side*.09,cz+.04)];mesh('Fish / swept pectoral',verts,[(0,1,2),(0,2,3),(0,3,4)],wing)
 for j in [1,2,3]:tube('Fish / fin ray',[root,verts[j]],[.012,.005],ray,sides=5)
mesh('Fish / forked tail',[(-.24,cy,2.54),(.031,cy,2.64),(-.026,cy,2.48),(.076,cy,2.29),(-.08,cy,2.35)],[(0,1,2),(0,2,4),(2,3,4)],wing)
