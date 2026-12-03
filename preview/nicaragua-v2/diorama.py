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
cloth=mat('Granada painted tiles',(.8,.8,.8),.29);maptex(cloth,'weave.png','Base Color')

for sy in [-1,1]:
 o=cube('Sash / long inlaid band',(0,sy*1.244,.78),(3.71,.012,.62),cloth,bevel=0)
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.62+.5
for sx in [-1,1]:
 o=cube('Sash / end inlaid band',(sx*1.863,0,.78),(.012,2.482,.62),cloth,bevel=0,axis='Y')
 for l in o.data.uv_layers.active.data:l.uv.y=(l.uv.y-.5)*1.7/.62+.5

yellow=mat('Granada / colonial yellow',(.92,.52,.045),.54);ivory=mat('Limewashed trim',(.89,.84,.69));clay=mat('Oxide roofs',(.49,.10,.027));ink=mat('Recessed door enamel',(.097,.050,.029));basalt=mat('Masaya basalt',(.075,.046,.039),.82);cinder=mat('Oxidised scoria',(.18,.07,.038),.75);fire=mat('Orange molten lake',(1,.087,.003),.29);bs=fire.node_tree.nodes.get('Principled BSDF');bs.inputs['Emission Color'].default_value=(1,.045,.001,1);bs.inputs['Emission Strength'].default_value=.7;golden=mat('Incandescent seams',(1,.42,.008),.26)
def cyl(n,x,y,z,r,h,m):return ring(n,x,y,r,r,[(1,z),(1,z+h)],m,24,0)
cx,cy=-.83,-.11;N=65;vs=[];fs=[]
for k,(r,z) in enumerate([(1,1.976),(.84,2.08),(.68,2.29),(.52,2.44),(.45,2.42),(.36,2.23)]):
 for j in range(N):
  a=math.tau*j/N;w=1+.065*math.sin(5*a)+.04*math.cos(9*a);vs.append((cx+.86*r*w*math.cos(a),cy+.73*r*w*math.sin(a),z+(0 if k in (0,5) else .05*math.sin(3*a)+.03*math.sin(8*a))-(.10*max(0,-math.sin(a)) if k in (3,4) else 0)))
for k in range(5):
 for j in range(N):a=k*N+j;b=k*N+(j+1)%N;fs.append((a,b,b+N,a+N))
o=mesh('Masaya / crater wall',vs,fs,basalt);o.data.materials.append(cinder)
for f in o.data.polygons:
 if math.sin(f.index%N*.24+f.index//N*.7)>.57:f.material_index=1
ring('Masaya / molten lake',cx,cy,.34,.28,[(1,2.219),(1,2.247)],fire,42,.025)
for j in range(3):
 pts=[(cx-.21+.055*k,cy-.09+.077*j+.025*math.sin(k*1.3+j),2.249) for k in range(8)];tube('Masaya / incandescent fissure',pts,[.005,.008,.005,.011,.009,.006,.008,.003],golden,sides=6)
x=.76;y=.28
cube('Granada / foundation',(x,y,2.005),(1.25,1.07,.063),ivory,lid,.012);cube('Granada / nave',(x,y,2.25),(.75,.88,.45),yellow,lid,.009);roof('Granada / nave roof',x,y,2.47,.84,1,.17,clay)
# Rounded drum and cupola behind the twin-towered entrance.
cyl('Granada / drum',x,y+.25,2.46,.282,.25,yellow);egg('Granada / ribbed cupola',(x,y+.25,2.68),(.292,.292,.29),clay);cyl('Granada / lantern',x,y+.25,2.95,.057,.09,ivory)
for j in range(12):
 a=math.tau*j/12;pts=[(x+.295*math.cos(t)*math.cos(a),y+.25+.295*math.cos(t)*math.sin(a),2.68+.292*math.sin(t)) for t in [0,.28,.57,.85,1.12,1.38]];tube('Granada / cupola rib',pts,[.009]*6,ivory,sides=6)
fy=y-.405
for sign in [-1,1]:
 xx=x+sign*.432;cube('Granada / tower',(xx,fy,2.32),(.27,.31,.60),yellow,lid,.01)
 for z in [2.43,2.60,2.81]:cube('Granada / tower cornice',(xx,fy,z),(.30,.33,.033),ivory,lid,.005)
 cube('Granada / belfry',(xx,fy,2.71),(.235,.246,.20),yellow,lid,.007);cube('Granada / bell opening',(xx,fy-.125,2.70),(.097,.009,.125),ink,lid,.022);egg('Granada / bell cap',(xx,fy,2.82),(.143,.143,.14),clay);cyl('Granada / finial',xx,fy,2.949,.022,.088,ivory)
for j in [-1,0,1]:
 xx=x+.19*j;cube('Granada / door',(xx,fy-.044,2.147),(.12,.014,.218),ink,lid,.012);egg('Granada / arch',(xx,fy-.044,2.253),(.060,.012,.075),ink)
for j in [-1.5,-.5,.5,1.5]:cyl('Granada / portico column',x+.19*j,fy-.07,2.035,.021,.32,ivory)
cube('Granada / architrave',(x,fy-.052,2.365),(.70,.09,.047),ivory,lid,.004);roof('Granada / pediment',x,fy-.05,2.385,.70,.11,.16,yellow)
