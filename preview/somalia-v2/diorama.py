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

def rod(n,a,b,r,m): return tube(n,[a,b],[r,r],m,sides=8)
def smooth(o):
 for f in o.data.polygons:f.use_smooth=True
 return o
def grid(n,nx,ny,fn,m):
 vs=[fn(i/nx,j/ny) for i in range(nx+1) for j in range(ny+1)];faces=[]
 for i in range(nx):
  for j in range(ny):
   a=i*(ny+1)+j;faces.append((a,a+ny+1,a+ny+2,a+1))
 return smooth(mesh(n,vs,faces,m))

sea=mat('Indian Ocean / indigo enamel',(.012,.080,.19),.23,.32);foam=mat('Seafoam / pearl teal',(.18,.61,.57),.31,.17);hull=mat('Dhow / oiled teak',(.245,.098,.038),.43);dark=mat('Dhow / dark wale',(.080,.030,.014),.42);canvas=mat('Dhow / ivory canvas',(.94,.90,.76),.82);rope=mat('Dhow / cordage',(.45,.31,.15),.74)
cube('Sea / indigo bed',(0,0,1.984),(3.5,2.10,.043),sea,lid,.014)
def swell(x,y):return 2.037+.024*math.sin(9*y+2*x+1.2*math.sin(x*2.8))+.009*math.cos(14*y-3*x)
grid('Sea / ocean swells',52,38,lambda u,v:(x:=-1.73+3.46*u,y:=-1.025+2.05*v,swell(x,y)),sea)
# Close the wave edges down into their support; the high crests never float.
for a,b,n in [((-1.73,-1.025),(1.73,-1.025),52),((1.73,-1.025),(1.73,1.025),38),((1.73,1.025),(-1.73,1.025),52),((-1.73,1.025),(-1.73,-1.025),38)]:
 vs=[];fs=[]
 for k in range(n+1):
  u=k/n;x=a[0]+(b[0]-a[0])*u;y=a[1]+(b[1]-a[1])*u;vs.extend([(x,y,1.998),(x,y,swell(x,y))]);
  if k:fs.append((2*k-2,2*k,2*k+1,2*k-1))
 mesh('Sea / enamel perimeter',vs,fs,sea)
for i in range(19):
 x0=-1.54+(i%5)*.62+random.uniform(-.07,.07);y0=(-.88+(i//5)*.15) if i<10 else .52+(i//5-2)*.22
 pts=[(x:=x0+j*.05,y:=y0+.027*math.sin(3*x+j*.3),swell(x,y)+.007) for j in range(7)];tube('Wake / wind streak',pts,[.002,.005,.009,.010,.008,.005,.002],foam,sides=6)
# Swept hull with fine but nonzero end sections; open deck bounded by two sheer rails.
N=26;vs=[];fs=[];rails=[[],[]];strakes=[[],[]]
for i in range(N+1):
 t=i/N;x=-1.13+2.30*t;w=.020+.33*math.sin(math.pi*t)**.79;sheer=2.34+.13*(abs(2*t-1)**2.2)+.045*(1-t)**4
 section=[(-w,sheer),(-.84*w,sheer-.091),(-.40*w,2.012),(.40*w,2.012),(.84*w,sheer-.091),(w,sheer)]
 for yy,zz in section:vs.append((x,yy,zz))
 for j,ss in enumerate([-1,1]):rails[j].append((x,ss*w,sheer+.003));strakes[j].append((x,ss*w*.91,sheer-.052))
for i in range(N):
 for j in range(6):
  a=i*6+j;b=i*6+(j+1)%6;fs.append((a,a+6,b+6,b))
fs.extend([tuple(range(6)),tuple(reversed(range(N*6,(N+1)*6)))]);mesh('Dhow / pointed hull and deck',vs,fs,hull)
for j in range(2):tube('Dhow / sheer rail',rails[j],[.021]*(N+1),dark);tube('Dhow / brass strake',strakes[j],[.008]*(N+1),gold)
for k in range(5):cube('Dhow / deck hatch batten',(.48+k*.075,0,2.345+.13*abs(2*((.48+k*.075+1.13)/2.30)-1)**2.2),(.052,.30,.023),dark,lid,.004)
rod('Dhow / mast',(-.12,0,2.336),(-.04,0,3.14),.032,hull)
A=Vector((-.99,-.062,2.54));B=Vector((.63,-.062,3.39));C=Vector((.47,-.064,2.50));rod('Dhow / raked lateen yard',A-Vector((.08,0,.038)),B+Vector((.075,0,.04)),.022,hull)
def cloth(i,j):
 u=i/10;v=j/10;w=1-u-v;co=w*A+u*B+v*C;co.y-=.19*(27*u*v*w)**.86 if u*v*w>0 else 0;return co
vs=[];fs=[];ids={}
for i in range(11):
 for j in range(11-i):ids[i,j]=len(vs);vs.append(cloth(i,j))
for i in range(10):
 for j in range(10-i):
  fs.append((ids[i,j],ids[i+1,j],ids[i,j+1]));
  if i+j<9:fs.append((ids[i+1,j],ids[i+1,j+1],ids[i,j+1]))
smooth(mesh('Dhow / bellied lateen sail',vs,fs,canvas));
for j in range(2,10,2):
 pts=[cloth(i,j) for i in range(11-j)];pts=[(v.x,v.y-.004,v.z) for v in pts];tube('Dhow / sailcloth seam',pts,[.003]*len(pts),rope,sides=5)
for xx,yy in [(-1.02,.04),(.88,.16),(.88,-.16)]:rod('Dhow / stay',(-.04,0,3.13),(xx,yy,2.437),.009,rope)
rod('Dhow / sheet',C,(.95,-.08,2.43),.009,rope)
for sy in [-1,1]:
 for xx in [-1.53,-1.22,-.92,.92,1.22,1.53]:egg('Case / brass upholstery stud',(xx,sy*1.242,.65),(.032,.016,.032),gold,None)
