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
tuff=mat('Rose tuff',(.53,.253,.197));trim=mat('Apricot stone',(.72,.395,.23));blue=mat('Midnight enamel',(.023,.063,.142),.33);slate=mat('Church roof / umber',(.21,.103,.071));ridge=mat('Ararat volcanic flanks',(.195,.215,.282));snow=mat('Ararat snowfields',(.88,.88,.83));shade=mat('Unlit recess',(.055,.031,.027));cross=mat('Carved amber stone',(.71,.365,.176));plain=mat('Apricot plain',(.46,.279,.15));
for sy in [-1,1]:
 for z,h,m in [(.54,.06,trim),(.61,.07,blue),(.67,.022,gold),(1.32,.032,blue)]:cube('Case / enamel long course',(0,sy*1.245,z),(3.72,.012,h),m,bevel=.002)
for sx in [-1,1]:
 for z,h,m in [(.54,.06,trim),(.61,.07,blue),(.67,.022,gold),(1.32,.032,blue)]:cube('Case / enamel end course',(sx*1.863,0,z),(.012,2.48,h),m,bevel=.002)
ring('Ararat / alluvial terrace',0,.02,1.70,.98,[(1,1.972),(.96,2.037)],plain,irreg=.016)
def peak(cx,cy,rx,ry,h,tag):
 N=48;vs=[];fs=[];ms=[]
 for k,(r,z) in enumerate([(1,0),(.82,.10),(.59,.30),(.36,.58),(.25,.72),(.12,.90),(.028,.992)]):
  for j in range(N):
   a=j*math.tau/N;w=1+.09*math.sin(5*a+.6)+.06*math.sin(11*a)+.05*math.cos(3*a+k*.3);zz=z+(.065 if k==4 else .019)*math.sin(a*7+.6)+(.038 if k==4 else .009)*math.sin(a*13);vs.append((cx+rx*(r*w*math.cos(a)-.09*z),cy+ry*(r*w*math.sin(a)+.06*z),2.014+h*zz))
   if k:
    b=(k-1)*N+j;c=(k-1)*N+(j+1)%N;fs.extend([(b,c,c+N),(b,c+N,b+N)]);ms.extend([int(k>=5)]*2)
 fs.append(tuple(range(len(vs)-N,len(vs))));ms.append(1);o=mesh('Ararat / '+tag,vs,fs,ridge);o.data.materials.append(snow)
 for f,m in zip(o.data.polygons,ms):f.material_index=m;f.use_smooth=True
peak(.52,.48,1.00,.51,1.03,'greater summit');peak(-.55,.50,.72,.42,.66,'lesser summit')
# Gabled longitudinal nave and transverse arm, drum, cap and carved reveals.
x=-.59;y=-.32;cube('Khor Virap / stepped plinth',(x,y,2.065),(1.04,.71,.085),trim,lid);cube('Khor Virap / nave',(x,y,2.292),(.91,.49,.39),tuff,lid);cube('Khor Virap / transept',(x+.065,y,2.29),(.35,.665,.39),tuff,lid)
def roof(n,x,y,z,L,W,H,rot):
 vs=[]
 for u in [-L/2,L/2]:
  for v,h in [(-W/2,0),(W/2,0),(0,H)]:vs.append((x+(v if rot else u),y+(u if rot else v),z+h))
 return mesh(n,vs,[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],slate)
roof('Khor Virap / nave roof',x,y,2.477,.98,.57,.17,False);roof('Khor Virap / transept roof',x+.065,y,2.486,.73,.41,.15,True)
ring('Khor Virap / octagonal drum',x+.065,y,.18,.18,[(1,2.55),(1,2.786)],trim,N=8,irreg=0);ring('Khor Virap / conical cap',x+.065,y,.23,.23,[(1,2.775),(.93,2.805),(.035,3.024)],slate,N=12,irreg=0)
for u in [-.30,.30]:cube('Khor Virap / narrow window',(x+u,y-.248,2.33),(.055,.014,.141),shade,lid,.007)
for j in range(8):
 a=(j+.5)*math.tau/8;xx=x+.065+.169*math.cos(a);yy=y+.169*math.sin(a);o=cube('Khor Virap / drum slit',(xx,yy,2.685),(.028,.013,.103),shade,lid,.003);o.rotation_euler.z=a-math.pi/2
# Slab with arched shoulders, cross and branching foliage, entirely without lettering.
x=.90;y=-.60;cube('Khachkar / base',(x,y,2.083),(.59,.32,.12),trim,lid);coords=[(-.22,0),(.22,0),(.22,.57),(.16,.66),(0,.70),(-.16,.66),(-.22,.57)];vs=[(x+u,y+v,2.14+h) for v in [-.073,.073] for u,h in coords];n=len(coords);mesh('Khachkar / shouldered stele',vs,[tuple(range(n)),tuple(reversed(range(n,2*n)))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],tuff)
Y=y-.085
for u,v in [((0,.205),(0,.585)),((-.138,.46),(.138,.46))]:tube('Khachkar / cross relief',[(x+u[0],Y,2.14+u[1]),(x+v[0],Y,2.14+v[1])],[.025,.025],cross,sides=8)
for sx in [-1,1]:
 for z in [.28,.36]:tube('Khachkar / scroll relief',[(x+.025*sx,Y,2.14+z-.035),(x+.100*sx,Y,2.14+z),(x+.147*sx,Y,2.14+z+.062)],[.011,.013,.007],cross,sides=6)
 for z in [.425,.493]:tube('Khachkar / flared cross tip',[(x+.11*sx,Y,2.60),(x+.15*sx,Y,2.14+z)],[.016,.015],cross,sides=6)
for a in range(8):
 t=a*math.tau/8;tube('Khachkar / wheel ray',[(x+.021*math.cos(t),Y,2.277+.021*math.sin(t)),(x+.071*math.cos(t+.26),Y,2.277+.071*math.sin(t+.26))],[.011,.009],cross,sides=6)
