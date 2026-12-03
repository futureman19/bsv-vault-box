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
cloth=mat('Painted barkcloth',(.8,.6,.4),.35);maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5


# All miniature geometry is authored in closed-lid world space and parented to Lid_Hinge.
from math import sin,cos,tau,pi,exp
rng=random.Random(2981)
def colored(o,colors):
 m=o.data.materials[0]; attr=o.data.color_attributes.new(name='Pigment',type='BYTE_COLOR',domain='POINT')
 for el,c in zip(attr.data,colors):el.color=(*c,1)
 if not m.node_tree.nodes.get('Pigment'):
  node=m.node_tree.nodes.new('ShaderNodeVertexColor');node.name=node.layer_name='Pigment';m.node_tree.links.new(node.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
 return o
def ramp(a,b,t):return tuple(i+(j-i)*max(0,min(1,t)) for i,j in zip(a,b))
water=mat('Lake / deep blue to jade shallows',(1,1,1),.21); moss=mat('Forest / fern to olive earth',(1,1,1),.88)
def bank(name,x,y,rx,ry,z,h,material,waterbody=False):
 N=78;vs=[];fs=[];cs=[]
 for k,(r,dz) in enumerate([(1,-.01),(1,h*.3),(.96,h),(.82,h+.001),(.59,h+.002),(.28,h+.003)]):
  for j in range(N):
   t=j*tau/N; w=1+.061*sin(3*t+.7)+.032*cos(7*t+.45)+.018*sin(11*t)
   X=x+rx*w*r*cos(t);Y=y+ry*w*r*sin(t);vs.append((X,Y,z+dz));
   if waterbody:c=ramp((.009,.080,.149),(.077,.335,.295),max(0,(r-.63)/.36)**1.5)
   else:c=ramp((.034,.075,.023),(.116,.177,.048),.35+.25*cos(6*X-2*Y)+.21*sin(11*Y+X)+.12*cos(t*3))
   cs.append(c)
 for k in range(5):
  for j in range(N):a=k*N+j;b=k*N+(j+1)%N;fs.append((a,b,b+N,a+N))
 vs.append((x,y,z+h+.003));cs.append(cs[-1]);fs.extend([(5*N+j,5*N+(j+1)%N,len(vs)-1) for j in range(N)]);fs.append(tuple(reversed(range(N))));return colored(mesh(name,vs,fs,material),cs)
bank('Lake / deep inlet',0,.025,1.65,.96,1.98,.045,water,True)
bank('Forest / peninsula',-.48,-.045,1.12,.73,2.015,.101,moss);bank('Forest / canopy island',1.06,.47,.48,.33,2.014,.078,moss)
bark=mat('Trunk / warm fissured bark',(.078,.038,.018),.89); barklit=mat('Trunk / exposed branch',(.144,.074,.033),.85);fol=mat('Forest / canopy pigments',(1,1,1),.90);stone=mat('Forest / shale olive',(.15,.159,.112),.79); stonelight=mat('Forest / wet ochre',(.114,.082,.048),.59)
def crag(n,loc,s,material,canopy=False):
 bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2 if canopy else 1,radius=1,location=loc);o=bpy.context.object;o.name=n;o.data.materials.append(material);cs=[];phase=rng.random()*6;idx=rng.random();
 for v in o.data.vertices:
  a,b,c=v.co; q=1+(.19 if canopy else .12)*sin(4*a+phase)*cos(5*b+c)+.07*sin(6*c+4*b);v.co=(s[0]*a*q,s[1]*b*q,s[2]*(c*q+.19*a-.08*b));t=.16+.4*(c+.5)+idx*.27+.15*sin(3*a+phase);cs.append(ramp((.012,.060,.030),(.083,.235,.054),t))
 for f in o.data.polygons:f.use_smooth=canopy
 if canopy:colored(o,cs)
 return parent(o)
for i,(x,y,h,r) in enumerate([(-1.37,.18,.42,.22),(-1.08,.40,.66,.27),(-.80,.48,.77,.25),(-.48,.52,.58,.22),(-.15,.49,.68,.24),(.13,.30,.46,.20),(.87,.49,.51,.21),(1.18,.52,.65,.23)]):
 z=2.08 if i>=6 else 2.105;skew=rng.uniform(-.09,.09);tr=(x+skew,y,z+h*.58)
 tube('Forest / branching trunk',[(x,y,z-.02),(x+.017,y,z+.09),tr,(x+skew*.8,y+.02,z+h*.89)],[.051,.037,.024,.012],bark,sides=8)
 for j in range(4):
  t=i*.77+j*2.38;dx=r*cos(t)*(.66 if j<3 else .13);dy=r*sin(t)*.77;top=(x+skew+dx,y+dy,z+h*(.77+j*.078));tube('Forest / sunlit bough',[tr,(tr[0]+dx*.72,y+dy*.51,top[2]-.07),top],[.023,.017,.008],barklit,sides=7);crag('Forest / crown',top,(r*(.73+.15*rng.random()),r*.68,r*.44),fol,True)
for i in range(31):
 x,y,rx,ry=(-.48,-.045,1.10,.715) if i<20 else (1.06,.47,.46,.318);t=(i*.28+(.10 if i<20 else .83));w=1+.061*sin(3*t+.7)+.032*cos(7*t+.45)+.018*sin(11*t);r=rng.uniform(.034,.081);crag('Forest / shoreline stone',(x+rx*w*cos(t),y+ry*w*sin(t),2.052),(r,r*.73,r*.52),stone if i%3 else stonelight)
# The figure's long axis runs diagonally across the clearing. Face turns independently.
fur=mat('Gorilla / charcoal pelage',(.030,.027,.026),.85);mantle=mat('Gorilla / cool silver saddle',(1,1,1),.84);skin=mat('Gorilla / folded graphite skin',(.051,.045,.044),.75);lip=mat('Gorilla / warm slate lip',(.074,.056,.052),.68);ebony=mat('Gorilla / nostril and pupil',(.006,.005,.004),.56);amber=mat('Gorilla / amber iris',(.37,.164,.041),.32); pad=mat('Gorilla / leathery pads',(.071,.061,.054),.82)
ang=.64;ox,oy=-.50,-.115;ground=2.119
def W(p):
 a,b,c=p;return (ox+a*cos(ang)-b*sin(ang),oy+a*sin(ang)+b*cos(ang),ground+c)
def oval(n,c,s,m=fur,angle=ang,tilt=0):
 o=egg('Gorilla / '+n,W(c),s,m);o.rotation_euler=(0,tilt,angle);return o
def limb(n,path,r,m=fur):return tube('Gorilla / '+n,[W(k) for k in path],r,m,sides=14)
# A single skin loft describes hips, saddle, barrel, withers and neck. No inset silver ellipsoid.
profiles=[(.60,.32,.045,.06),(.55,.36,.19,.16),(.43,.40,.255,.225),(.26,.46,.27,.235),(.08,.53,.305,.26),(-.10,.60,.355,.286),(-.235,.655,.352,.263),(-.335,.70,.272,.204),(-.40,.73,.182,.148)]
N=28;vs=[];cs=[];fs=[]
for b,c,rx,rz in profiles:
 for j in range(N):
  t=tau*j/N;v=sin(t);vs.append(W((rx*cos(t),b,c+rz*v)));coverage=max(0,min(1,(b+.21)*4.1))*max(0,min(1,(v+.30+.05*sin(5*t+7*b))*1.85));cs.append(ramp((.027,.025,.025),(.211,.238,.259),coverage*(.89+.11*cos(6*b+t))))
for k in range(len(profiles)-1):
 for j in range(N):a=k*N+j;b=k*N+(j+1)%N;fs.append((a,b,b+N,a+N))
fs.extend([tuple(reversed(range(N))),tuple(range(len(vs)-N,len(vs)))]);o=colored(mesh('Gorilla / barrel torso and silver saddle',vs,fs,mantle),cs)
for f in o.data.polygons:f.use_smooth=True
for s in [-1,1]:
 shift=.095*s;sh=(s*.25,-.18,.69);el=(s*.358,-.16+shift,.405);wr=(s*.368,-.35+shift,.094);hx,hy,_=wr
 limb('deltoid to elbow',[sh,(s*.316,-.186,.635),(s*.357,-.163+shift*.4,.53),el],[.13,.147,.123,.096]);limb('tapered forearm',[el,(s*.374,-.19+shift,.35),(s*.383,-.263+shift,.246),wr],[.098,.105,.081,.055]);oval('knuckles',(hx,hy-.018,.070),(.079,.078,.071),skin)
 for j in range(4):
  dx=(j-1.5)*.034;tip=hy-.068-.013*sin(j*pi/3);limb('curled finger',[(hx+dx,hy-.027,.086),(hx+dx,tip,.058),(hx+dx,tip+.002,.023),(hx+dx,tip+.029,.021)],[.018,.020,.017,.012],pad)
 limb('folded thumb',[(hx-s*.05,hy,.086),(hx-s*.078,hy-.033,.058),(hx-s*.061,hy-.061,.048)],[.025,.022,.014],skin)
 hip=(s*.173,.37,.405);knee=(s*.226,.224-shift,.202);heel=(s*.21,.455-shift,.072);limb('haunch and thigh',[hip,(s*.206,.333,.338),knee],[.131,.136,.082]);limb('flexed hind calf',[knee,(s*.217,.322-shift,.139),heel],[.079,.068,.048]);oval('hind sole',(heel[0],heel[1]-.053,.051),(.078,.124,.047),skin)
 for j in range(4):oval('hind toe',(heel[0]+(j-1.5)*.032,heel[1]-.15-.012*sin(j),.031),(.021,.043,.025),pad)
 oval('opposable hind toe',(heel[0]-s*.07,heel[1]-.081,.032),(.033,.049,.025),pad)
# Local head frame: turn three-quarter toward the front of the box.
turn=-.63;head=(0,-.341,.788)
def H(x,y,z):return (head[0]+x*cos(turn)-y*sin(turn),head[1]+x*sin(turn)+y*cos(turn),head[2]+z)
def facepart(n,x,y,z,sc,ma,tilt=0):return oval(n,H(x,y,z),sc,ma,ang+turn,tilt)
facepart('sagittal crown',0,.012,.045,(.193,.19,.239),fur);facepart('jaw',0,-.119,-.044,(.162,.128,.162),skin);facepart('chin',0,-.186,-.124,(.117,.082,.064),skin);facepart('lower lip',0,-.243,-.091,(.105,.047,.032),lip)
for s in [-1,1]:
 facepart('ear rim',s*.183,.007,.041,(.035,.060,.068),skin);facepart('ear concha',s*.207,-.010,.045,(.013,.036,.041),ebony);facepart('ear fold',s*.212,-.020,.036,(.009,.016,.021),lip)
 facepart('cheek',s*.124,-.145,-.002,(.068,.087,.105),fur,-s*.24);facepart('socket',s*.076,-.172,.075,(.068,.047,.050),skin);facepart('iris',s*.077,-.212,.075,(.026,.012,.021),amber);facepart('pupil',s*.077,-.222,.076,(.013,.007,.016),ebony);facepart('brow',s*.078,-.174,.112,(.104,.063,.041),fur,s*.12);facepart('muzzle lobe',s*.048,-.222,-.044,(.080,.072,.055),lip);facepart('nasal wing',s*.046,-.248,.012,(.057,.049,.043),skin);facepart('nostril',s*.050,-.289,.012,(.024,.010,.014),ebony,-s*.31)
facepart('nose bridge',0,-.215,.040,(.055,.061,.074),skin)
