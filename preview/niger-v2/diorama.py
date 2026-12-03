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
cloth=mat('Craft inlay',(.8,.6,.4),.47);maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.53),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.53),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.53+.5


from math import sin,cos,pi,exp,sqrt
Z=1.975
def ground(n,fn,m):
 N,L=72,14;vs=[(0,0,fn(0,0))];fs=[]
 for k in range(1,L+1):
  for j in range(N):
   a=j*math.tau/N; u=cos(a);v=sin(a);w=1+.016*sin(7*a)+.012*cos(11*a);x=1.72*math.copysign(abs(u)**.68,u)*k/L*w;y=1.05*math.copysign(abs(v)**.68,v)*k/L*w;vs.append((x,y,fn(x,y)))
 for j in range(N):fs.append((0,1+j,1+(j+1)%N))
 for k in range(L-1):
  for j in range(N):
   a=1+k*N+j;b=1+k*N+(j+1)%N;fs.append((a,a+N,b+N,b))
 for j in range(N):
  x,y,_=vs[-N] if False else vs[1+(L-1)*N+j];vs.append((x,y,Z-.002))
 for j in range(N):
  a=1+(L-1)*N+j;b=1+(L-1)*N+(j+1)%N;fs.append((a,a+N,b+N,b))
 fs.append(tuple(reversed(range(len(vs)-N,len(vs)))));o=mesh(n,vs,fs,m);return o
silver=mat('Hammered silver',(.77,.80,.82),.25,.86)
def tree(n,x,y,z,scale,baobab=False):
 bark=mat(n+' bark',(.26,.155,.079));leaf=[mat(n+' leaves '+str(i),c) for i,c in enumerate([(.11,.22,.052),(.18,.29,.063),(.23,.32,.085)])];S=scale
 def pt(a,b,c):return (x+a*S,y+b*S,z+c*S)
 def limb(ps,rs):tube(n+' / limb',[pt(*v) for v in ps],[v*S for v in rs],bark,sides=11)
 limb([(0,0,-.025),(-.035,.01,.15),(.015,.005,.42),(.03,0,.60)],[.22 if baobab else .105,.17 if baobab else .079,.121 if baobab else .057,.073 if baobab else .033]);
 for j in range(7):
  a=.91*j;r=.26+.034*cos(3*j);h=.76+.075*sin(j*2.3);mid=(r*.54*cos(a),r*.54*sin(a),.56+.09*sin(j));end=(r*cos(a),r*sin(a),h);limb([(.018,0,.42),mid,end],[.075,.048,.024]);
  for t in [-1,1]:
   px=end[0]+.11*cos(a+t*.82);py=end[1]+.11*sin(a+t*.82);ph=h+.097+.038*cos(j+t);limb([end,(px,py,ph)],[.027,.009]);egg(n+' / foliage',pt(px,py,ph),(.126*S,.107*S,(.064 if baobab else .08)*S),leaf[(j+t)%3])

sand=mat('Apricot windward sand',(.75,.42,.17),.86);adobe=mat('Sun dried adobe',(.50,.225,.085));beam=mat('Acacia timber',(.16,.069,.025));cream=mat('Giraffe cream',(.94,.73,.39));patch=mat('Ochre coat patches',(.43,.217,.073))
def H(x,y):return 2.007+.19*exp(-((y-.46-.15*sin(2.1*x))/.23)**2)+.095*exp(-((y+.69+.105*sin(3*x))/.18)**2)+.045*(1+sin(2.8*x+.7*y))
ground('Sahel / sweeping dunes',H,sand)
x,y=.86,.28;z=H(x,y)-.055
cube('Agadez / prayer hall',(x,y,z+.13),(.99,.68,.38),adobe,lid,.025)
for j in range(7):cube('Agadez / parapet pier',(x-.43+j*.143,y-.30,z+.31),(.064,.078,.125),adobe,lid,.01)
x+=.13;y+=.11
vs=[(x+dx*w,y+dy*w,z+h) for w,h in [(.243,.17),(.214,.50),(.146,.88),(.080,1.12)] for dx,dy in [(-1,-1),(1,-1),(1,1),(-1,1)]];fs=[(0,3,2,1),(12,13,14,15)]+[(i*4+j,i*4+(j+1)%4,(i+1)*4+(j+1)%4,(i+1)*4+j) for i in range(3) for j in range(4)];mesh('Agadez / tapering minaret',vs,fs,adobe)
for j in range(6):
 h=.4+j*.12;w=.23-(h-.4)*.19
 for o in [-.51,.51]:
  tube('Agadez / toron',[(x+o*w,y-w-.052,z+h),(x+o*w,y+w+.052,z+h)],[.012,.012],beam,sides=6);tube('Agadez / toron',[(x-w-.052,y+o*w,z+h+.025),(x+w+.052,y+o*w,z+h+.025)],[.012,.012],beam,sides=6)
for x,y,S in [(-.96,-.26,1.02),(-.12,-.44,.76)]:
 z=H(x,y);pt=lambda a,b,c:(x+a*S,y+b*S,z+c*S)
 def line(n,a,b,r1,r2,m):tube('Giraffe / '+n,[pt(*a),pt(*b)],[r1*S,r2*S],m,sides=9)
 def oval(n,a,d,m,rot=0):return egg('Giraffe / '+n,pt(*a),tuple(q*S for q in d),m,rot=rot)
 oval('torso',(0,0,.39),(.213,.088,.104),cream,-.10);line('neck',(.13,0,.42),(.251,0,.789),.074,.043,cream);oval('head',(.278,0,.80),(.103,.050,.053),cream,.1)
 for side in [-1,1]:
  for a in [-.135,.132]:
   off=.026*side;line('leg',(a,side*.054,.37),(a+off,side*.066,(H(x+(a+off)*S,y+side*.066*S)-z)/S-.017),.033,.019,cream)
  line('ossicone',(.25,side*.028,.82),(.244,side*.035,.904),.011,.012,patch);oval('ear',(.215,side*.055,.824),(.034,.031,.017),cream);oval('eye',(.296,side*.044,.815),(.012,.009,.011),beam)
  for j in range(6):oval('coat rosette',(-.145+j*.053,side*(.071+.014*sin(j*pi/5)),.39+.031*sin(j*2)),(.025,.010,.023),patch)
  for j in range(4):oval('neck spot',(.159+.025*j,side*(.054-.004*j),.50+.064*j),(.017,.009,.019),patch)
 line('tail',(-.169,0,.42),(-.238,.005,.24),.014,.009,cream);oval('tail tuft',(-.241,.005,.227),(.020,.016,.025),patch)
for sy in (-1,1):
 for x in [-1.52,-1.08,-.64,.64,1.08,1.52]:
  pts=[(x+a,sy*1.253,.78+b) for a,b in [(-.13,0),(0,.092),(.13,0),(0,-.092),(-.13,0)]];tube('Leather / silver lozenge',pts,[.010]*5,silver,None,6)
