def mesh(n,vs,fs,m,p=lid):
 me=bpy.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(m);return parent(o,p) if p else o
def egg(n,loc,d,m,p=lid,rot=0):
 bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,location=loc);o=bpy.context.object;o.name=n;o.scale=d;o.rotation_euler.y=rot;o.data.materials.append(m)
 for f in o.data.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o

for sy in [-1,1]:cube('Case / long shell',(0,sy*1.145,.83),(3.72,.19,1.46),field,bevel=.018)
for sx in [-1,1]:
 cube('Case / end shell',(sx*1.745,0,.83),(.23,2.10,1.46),field,bevel=.012,axis='Y')
 for sy in [-1,1]:egg('Foot / brass button',(sx*1.47,sy*.91,-.077),(.245,.222,.184),gold,None)
fur=mat('Grizzled cocoa',(.285,.177,.109),.91);cream=mat('Sloth face silk',(.76,.61,.43));mask=mat('Espresso mask',(.089,.05,.035));ink=mat('Gloss eyes',(.012,.009,.007),.18);ivory=mat('Keratin',(.69,.51,.32));emer=[mat('Leaf jade '+str(k),c) for k,c in enumerate([(.021,.20,.089),(.047,.33,.13),(.15,.43,.105),(.028,.15,.077)])]
lava=mat('Volcanic rock',(.08,.06,.047),.88);ash=mat('Volcano ash band',(.30,.27,.24),.95);char=mat('Volcano crater',(.035,.03,.028),.9);smoke=mat('Volcano smoke',(.55,.55,.58),.95)
egg('Forest moss island',(0,0,1.975),(1.69,.97,.086),emer[3])
# Stratovolcano at back-right: concave profile from the jungle belt up to a rim at z=3.55 (above the canopy bough),
# then inward/down into a crater. Rings are listed bottom to rim (k=0..8), then crater wall and crater floor edge.
V=[];F=[];N=28;CX,CY,RX,RY=.62,.62,.85,.50;RIM=8
for k,(radius,z) in enumerate([(1,1.95),(.82,2.14),(.67,2.34),(.54,2.58),(.45,2.88),(.39,3.08),(.35,3.20),(.30,3.36),(.26,3.55),(.20,3.46),(.08,3.39)]):
 for j in range(N):
  a=j*math.tau/N;r=radius*(1+.07*math.sin(a*7)+.05*math.cos(a*3)) if k<=RIM else radius;dz=.012*math.sin(5*a) if 0<k<RIM else 0
  V.append((CX+RX*r*math.cos(a),CY+RY*r*math.sin(a),z+dz))
for k in range(RIM+2):
 for j in range(N):
  a=k*N+j;b=k*N+(j+1)%N;F.append((a,b,b+N,a+N))
F.append(tuple(range((RIM+2)*N,(RIM+3)*N)));o=mesh('Volcano fluted cone',V,F,emer[3])
for m in (emer[1],lava,ash,char,emer[0]):o.data.materials.append(m)
# Belts bottom to top: moss, bright jungle, deep jungle, basalt, basalt, ash band, basalt, basalt summit; then the dark crater.
for f in o.data.polygons:
 k=f.index//N;f.material_index=[0,1,5,2,2,3,2,2,4,4][k] if k<=RIM+1 else 4
for f in o.data.polygons:f.use_smooth=True
# Smooth rock, but keep the rim, crater lip and base crisp: mark edges whose faces meet at a strong angle.
bm=bmesh.new();bm.from_mesh(o.data);bm.faces.ensure_lookup_table()
for e in bm.edges:
 if len(e.link_faces)==2 and e.calc_face_angle(0)>math.radians(38):e.smooth=False
bm.to_mesh(o.data);bm.free()
# Smoke plume: four soft puffs of decreasing size rising from the crater and leaning with the wind (screen-left);
# the lowest puff sits just high enough that the dark crater mouth stays visible around it. Tops stay below z=3.70 for the viewer framing.
for r,loc in [(.11,(.60,.64,3.575)),(.095,(.47,.63,3.585)),(.08,(.33,.62,3.595)),(.065,(.20,.62,3.605))]:egg('Volcano smoke',loc,(r*1.08,r*1.08,r*.9),smoke)
y=-.23
branch=[(-1.18,.01,1.971),(-1.11,-.08,2.43),(-1.17,-.16,2.81),(-.93,y,3.12),(-.53,y,3.20),(.24,y,3.23),(.80,-.20,3.19),(1.25,-.10,3.30)];tube('Canopy heart bough',branch,[.17,.127,.114,.099,.088,.080,.069,.026],bark,sides=12)
for j,(x,yy,z) in enumerate([(-1.17,-.14,2.70),(-.94,y,3.12),(.79,-.21,3.20),(-1.46,.29,1.98),(1.24,.24,1.98),(1.32,-.56,1.98),(-1.20,-.63,1.98),(-.70,.76,1.98)]):
 high=z+( .33 if j<3 else .50);sx=x+(-.19 if x<0 else .17);tube('Canopy shoot',[(x,yy,z),(sx,yy+.04,high)],[.041,.022],bark)
 for n in range(7):
  a=n*math.tau/7+j;r=.31+.05*math.cos(a);dx=r*math.cos(a);dy=r*math.sin(a);w=.073;nx=-math.sin(a)*w;ny=math.cos(a)*w;v=[(sx,yy+.04,high),(sx+.45*dx+nx,yy+.04+.45*dy+ny,high+.053),(sx+.5*dx,yy+.04+.5*dy,high+.098),(sx+.45*dx-nx,yy+.04+.45*dy-ny,high+.053),(sx+dx,yy+.04+dy,high+.025)];mesh('Canopy lance leaf',v,[(0,3,2),(0,2,1),(1,2,4),(2,3,4)],emer[(n+j)%4]);
egg('Sloth belly',(.12,-.31,2.79),(.54,.23,.263),fur,rot=-.07);egg('Sloth head',(-.37,-.40,2.83),(.251,.201,.232),fur);egg('Sloth face',(-.40,-.55,2.85),(.212,.090,.167),cream)
for a in [-1,1]:
 egg('Sloth eye mask',(-.40+a*.106,-.62,2.867),(.093,.033,.046),mask,rot=a*.38);egg('Sloth eye',(-.40+a*.085,-.650,2.876),(.022,.012,.023),ink)
 for x in [-.25,.46]:
  y0=-.29+a*.13;xt=x+(-.09 if x<0 else .10)+a*.046;yp=-.23+a*.05;tube('Sloth hooked limb',[(x,y0,2.79),(xt+(.13 if x>0 else -.15),y0,2.93),(xt,yp+a*.04,3.17),(xt,yp,3.273),(xt,-.23,3.293)],[.095,.075,.053,.042,.027],fur)
  for n in [-1,0,1]:tube('Sloth curved claw',[(xt+n*.023,-.23,3.29),(xt+n*.023,-.23-a*.055,3.275),(xt+n*.023,-.23-a*.073,3.229)],[.011,.010,.0035],ivory,sides=7)
egg('Sloth nose',(-.405,-.643,2.826),(.043,.025,.030),ink)
