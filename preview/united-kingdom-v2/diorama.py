def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o

for sy in [-1,1]:
 cube('Case / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),wood,bevel=.012)
for sx in [-1,1]:
 cube('Case / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),wood,bevel=.012,axis='Y')
 for sy in [-1,1]:egg('Foot / turned gold',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)

def rod(n,a,b,r,m):return tube(n,[a,b],[r,r],m,sides=8)
def light(n,c):
 m=mat(n,c,.22,.19);s=m.node_tree.nodes.get('Principled BSDF');s.inputs['Emission Color'].default_value=(*c,1);s.inputs['Emission Strength'].default_value=.48;return m
ink=mat('Obsidian lacquer',(.009,.012,.022),.21,.34);iv=mat('Ivory enamel',(.91,.87,.74),.3)
red=light('Ruby enamel',(.70,.009,.026));blue=light('Sapphire enamel',(.012,.085,.77));pearl=light('Pearl',(.95,.92,.83));stone=mat('Westminster honey limestone',(.68,.47,.246),.53);slate=mat('Slate roof',(.055,.09,.13),.4,.32);velvet=mat('Amethyst velvet',(.19,.014,.12),.75)
navy=mat('Midnight royal enamel',(.017,.033,.088),.25,.32);slab.data.materials[0]=navy
for o in bpy.data.objects:
 if o.name.startswith(('Interior','Case / clasp','Case / rim')):o.data.materials[0]=navy
x=-.79;y=.13
def block(n,z,w,h,m):return cube('Tower / '+n,(x,y,z),(w,w,h),m,lid,.008)
block('foundation',2.026,.65,.105,stone);block('shaft',2.42,.43,.72,stone);block('clock chamber',2.93,.54,.37,stone)
for z,w,h in [(2.13,.5,.045),(2.72,.56,.07),(3.13,.59,.055),(3.27,.41,.05)]:block('string course',z,w,h,gold)
for j in range(4):
 a=j*math.pi/2;u,v=math.sin(a),-math.cos(a);U,V=math.cos(a),math.sin(a)
 def pos(off,side,z):return (x+u*off+U*side,y+v*off+V*side,z)
 for k in [-1,0,1]:rod('Tower / lancet recess',pos(.216,k*.108,2.20),pos(.216,k*.108,2.65),.024,slate)
 m=egg('Tower / ivory dial',pos(.28,0,2.931),(.171,.022,.171),iv);m.rotation_euler.z=a
 for k in range(12):
  t=k*math.tau/12;rod('Tower / hour marker',pos(.305,.137*math.sin(t),2.931+.137*math.cos(t)),pos(.305,.155*math.sin(t),2.931+.155*math.cos(t)),.007,ink)
 for dx,dz in [(-.075,.062),(.10,.070)]:rod('Tower / clock hand',pos(.307,0,2.931),pos(.307,dx,2.931+dz),.011,ink)
block('belfry',3.205,.38,.14,slate)
for w,W,z,Z in [(.52,.25,3.29,3.50),(.25,.12,3.50,3.55),(.15,.018,3.55,3.75)]:
 vs=[(x+s*r/2,y+t*r/2,k) for r,k in [(w,z),(W,Z)] for s,t in [(-1,-1),(1,-1),(1,1),(-1,1)]];mesh('Tower / spire tier',vs,[(3,2,1,0),(4,5,6,7)]+[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)],slate)
cx=.56;cy=-.30
def ring(n,z,r,h,m):
 pts=[(cx+r*math.cos(t*math.tau/40),cy+r*math.sin(t*math.tau/40),z) for t in range(41)];tube(n,pts,[h]*41,m)
egg('Crown / velvet cap',(cx,cy,2.26),(.415,.415,.29),velvet);ring('Crown / circlet',2.07,.40,.079,gold);ring('Crown / upper rope',2.16,.413,.034,gold)
for j in range(12):
 t=j*math.tau/12;egg('Crown / cabochon',(cx+.437*math.cos(t),cy+.437*math.sin(t),2.079),(.048,.048,.048),[red,pearl,blue][j%3]);
for j in range(4):
 t=j*math.pi/2;pts=[(cx+.422*math.cos(t)*math.cos(k*math.pi/24),cy+.422*math.sin(t)*math.cos(k*math.pi/24),2.15+.48*math.sin(k*math.pi/24)) for k in range(13)];tube('Crown / raised arch',pts,[.033]*13,gold)
egg('Crown / orb',(cx,cy,2.665),(.07,.07,.077),gold);rod('Crown / finial',(cx,cy,2.70),(cx,cy,2.84),.022,gold);rod('Crown / crossbar',(cx-.059,cy,2.793),(cx+.059,cy,2.793),.022,gold)
for j,(fx,fy,fz,r) in enumerate([(.42,.66,2.93,.38),(1.19,.55,2.73,.31)]):
 rod('Firework / gilded trail',(fx-.12,fy,1.973),(fx,fy,fz),.019,gold)
 for k in range(15):
  a=k*math.tau/15+j*.23;m=[red,pearl,blue][(k+j)%3];r1=r*(1 if k%2 else .81);pts=[(fx,fy,fz),(fx+.55*r1*math.cos(a),fy-.055*math.sin(3*a),fz+.6*r1*math.sin(a)+.026),(fx+r1*math.cos(a),fy-.1*math.sin(3*a),fz+r1*math.sin(a))];tube('Firework / enamel ray',pts,[.012,.019,.009],m);egg('Firework / spark',pts[-1],(.026,.026,.026),m)
