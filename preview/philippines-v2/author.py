"""Reference-led Philippines pilot. Authored mesh and maps; no photogrammetry.
Run maps.py first. Reproduction uses only the included trimmed mechanism.blend.
"""
import bpy,bmesh,math,random,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;random.seed(521)
bpy.ops.wm.open_mainfile(filepath=str(R/'mechanism.blend'),use_scripts=False)
lid=bpy.data.objects['Lid_Hinge'];latch=bpy.data.objects['Latch_Pivot']
def select(o):
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def parent(o,p=lid):
 bpy.context.view_layer.update();mw=o.matrix_world.copy();o.parent=p;o.matrix_world=mw;return o
def mat(n,c,r=.5,metal=0):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r;p.inputs['Metallic'].default_value=metal;return m
def maptex(m,file,input,noncolor=False):
 t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(R/'maps'/file),check_existing=True)
 if noncolor:t.image.colorspace_settings.name='Non-Color'
 t.image.pack();m.node_tree.links.new(t.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs[input])
pearl=mat('Capiz | mother of pearl',(.85,.80,.66),.32,.16);maptex(pearl,'shell.png','Base Color');maptex(pearl,'rough.png','Roughness',True)
inside=mat('Interior | midnight blue suede',(.019,.034,.067),.86);maptex(inside,'liner.png','Base Color')
gold=mat('Brass | satin',(.68,.40,.09),.24,.8)
chrome=mat('Chrome | polished nickel',(.75,.85,.93),.17,.87)
red=mat('Enamel | vermilion',(.68,.018,.026),.24,.18);blue=mat('Enamel | cobalt',(.012,.062,.48),.29,.21);sun=mat('Enamel | mango',(.99,.56,.015),.29,.18);glass=mat('Glass | petrol',(.015,.072,.10),.16,.55);rubber=mat('Tyre | graphite',(.013,.014,.02),.65);seam=inside;wood=pearl
def uv(o,axis='X',endgrain=False):
 layer=o.data.uv_layers.active or o.data.uv_layers.new(name='Oriented grain')
 for p in o.data.polygons:
  for li in p.loop_indices:
   co=o.data.vertices[o.data.loops[li].vertex_index].co
   u=co.y if axis=='Y' else co.x;v=co.y if abs(p.normal.z)>.7 else co.z
   if axis=='Y' and abs(p.normal.z)>.7:v=co.x
   layer.data[li].uv=(u/3.72+.5,v/1.7+.5)
def cube(n,loc,dim,material,p=None,bevel=.012,axis='X'):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=dim;select(o);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);uv(o,axis)
 if bevel:
  m=o.modifiers.new('Soft machined edges','BEVEL');m.width=min(bevel,min(dim)*.35);m.segments=3;bpy.ops.object.modifier_apply(modifier=m.name)
 if p:parent(o,p)
 return o
for o in bpy.data.objects:
 if o.type=='MESH' and not o.name.startswith('Studio'):
  o.data.materials.clear();o.data.materials.append(inside if o.name.startswith('Interior') else gold)
  if o.name.startswith('Interior'):uv(o,'Y' if 'end' in o.name else 'X')
# Continuous mineral exterior skins.
for sy in [-1,1]:cube('Capiz / front rear',(0,sy*1.145,.83),(3.72,.19,1.46),wood,bevel=.015)
for sx in [-1,1]:cube('Capiz / side',(sx*1.745,0,.83),(.23,2.10,1.46),wood,bevel=.015,axis='Y')
# Small collar fills the central clasp mounting behind its retained position.
cube('Capiz / clasp seat',(0,-1.255,1.36),(.56,.075,.47),wood,bevel=.025)
for sy in [-1,1]:
 cube('Liner seam / long',(0,sy*(1.14 if sy<0 else 1.10),1.618),(3.28,.16 if sy<0 else .08,.108),seam,bevel=.009)
for sx in [-1,1]:
 cube('Liner seam / side',(sx*1.74,0,1.618),(.16,2.05,.108),seam,bevel=.009)
 for sy in [-1,1]:cube('Capiz / rim corner',(sx*1.745,sy*1.145,1.616),(.23,.19,.112),wood,bevel=.004)
slab=cube('Lid / polished slab',(0,0,1.828),(3.72,2.38,.30),wood,lid,.045)
# Restrained brass corner protectors replace the Iceland wraps entirely.
for sx in [-1,1]:
 for sy in [-1,1]:
  cube('Corner hardware / top',(sx*1.73,sy*1.07,1.989),(.23,.23,.023),gold,lid,.008)
  cube('Corner hardware / edge',(sx*1.73,sy*1.197,1.93),(.23,.018,.12),gold,lid,.005)
def tube(n,points,radii,material,p=lid,sides=9):
 verts=[];faces=[]
 for i,c in enumerate(points):
  c=Vector(c);t=Vector(points[min(i+1,len(points)-1)])-Vector(points[max(0,i-1)]);t.normalize();a=t.cross(Vector((0,1,0)))
  if a.length<.01:a=t.cross(Vector((1,0,0)))
  a.normalize();b=t.cross(a).normalized()
  for j in range(sides):verts.append(c+radii[i]*(a*math.cos(j*math.tau/sides)+b*math.sin(j*math.tau/sides)))
 for i in range(len(points)-1):
  for j in range(sides):a=i*sides+j;bb=i*sides+(j+1)%sides;faces.append((a,bb,bb+sides,a+sides))
 faces.extend([tuple(reversed(range(sides))),tuple((len(points)-1)*sides+j for j in range(sides))]);me=bpy.data.meshes.new(n);me.from_pydata(verts,[],faces);me.update();o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o);me.materials.append(material)
 for f in me.polygons:f.use_smooth=True
 if p:parent(o,p)
 return o
def block(n,loc,dim,m,b=.016):return cube(n,loc,dim,m,lid,b)
def cyl(n,c,axis,r,d,m,p=lid):
 bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=r,depth=d,location=c);o=bpy.context.object;o.name=n;o.rotation_euler=Vector(axis).to_track_quat('Z','Y').to_euler();o.data.materials.append(m)
 if p:parent(o,p)
 return o
def rod(n,pts,t,m,p=lid):return tube(n,pts,[t]*len(pts),m,p,8)
for s in [-1,1]:
 for t in [-1,1]:
  cube('Brass / stepped foot',(s*1.54,t*.96,-.025),(.43,.37,.25),gold,bevel=.072);cube('Brass / foot sole',(s*1.54,t*.96,-.164),(.35,.3,.09),gold,bevel=.04)
 # Scrolls in pairs curl towards each other on each shell panel
 for side in [False,True]:
  lim=1.18 if side else 1.80
  def surf(u,z):return (s*1.866,u,z) if side else (u,s*1.246,z)
  rod('Chrome / lower rail',[surf(-lim,.33),surf(lim,.33)],.017,chrome,None)
  for j in range(4 if side else 6):
   L=4 if side else 6;u=(j+.5)*2*lim/L-lim
   for sign in [-1,1]:
    pts=[surf(u,.34)]+[surf(u+sign*(.133+.113*(1-t*.75)*math.cos(math.pi-t*math.tau*1.12)),.51+.13*(1-t*.77)*math.sin(math.pi-t*math.tau*1.12)) for t in [k/24 for k in range(25)]];rod('Chrome / curled vine',pts,.014,chrome,None)
   if abs(u)>.32 or side:cyl('Brass / cabochon',surf(u,1.39),(s,0,0) if side else (0,s,0),.032,.026,gold,None)
   if j>0:
    v=u-lim/L;rod('Capiz / panel joint',[surf(v,.65),surf(v,1.49)],.009,chrome,None)
# Short bonnet, tall cab and long open-sided passenger compartment; front points toward -X.
Y=-.29
block('Jeepney / chassis',(0,Y,2.23),(2.48,.83,.15),rubber);block('Jeepney / passenger tub',(.29,Y,2.46),(1.91,.91,.37),red,.06);block('Jeepney / yellow bonnet',(-.912,Y,2.51),(.64,.83,.28),sun,.06)
block('Jeepney / chrome roof',(.28,Y,3.09),(2.12,1.02,.11),chrome,.05);block('Jeepney / red roof crown',(.28,Y,3.144),(1.91,.87,.07),red,.045)
block('Jeepney / windscreen',(-.657,Y,2.85),(.055,.83,.38),glass);block('Jeepney / screen divider',(-.693,Y,2.85),(.027,.026,.38),chrome)
for side in [-1,1]:
 y=Y+side*.465
 block('Jeepney / cobalt skirt',(.27,y,2.43),(1.9,.033,.095),blue);block('Jeepney / chrome rail',(.26,y,2.66),(1.94,.046,.033),chrome)
 for x in [-.65,-.22,.26,.75,1.21]:block('Jeepney / window pillar',(x,y,2.85),(.05,.05,.41),sun,.008)
 block('Jeepney / bench',(.36,Y+side*.29,2.65),(1.51,.20,.10),blue);block('Jeepney / running board',(.01,Y+side*.51,2.26),(1.25,.15,.065),chrome)
 for x in [-.86,.88]:
  cyl('Jeepney / tyre',(x,y,2.201),(0,1,0),.226,.135,rubber);cyl('Jeepney / rim',(x,y+side*.075,2.201),(0,1,0),.139,.026,chrome);cyl('Jeepney / hub',(x,y+side*.094,2.201),(0,1,0),.073,.024,blue)
 cyl('Jeepney / lamp',(-1.245,Y+side*.323,2.53),(1,0,0),.08,.063,chrome);cyl('Jeepney / amber lens',(-1.282,Y+side*.323,2.53),(1,0,0),.06,.02,sun)
block('Jeepney / grille',(-1.251,Y,2.47),(.055,.43,.25),rubber);block('Jeepney / chrome bumper',(-1.31,Y,2.31),(.105,1.02,.09),chrome)
for i in range(7):block('Jeepney / grille rib',(-1.29,Y+(i-3)*.052,2.48),(.029,.021,.20),chrome,.005)
# Openwork radial headdress: separate pointed enamel leaves with convex ridge and brass veins
cx=.3;fy=.63;cz=2.00
for i in range(13):
 a=math.radians((i-6)*11.2);h=1.61+.17*math.cos(a*1.3);dx,dz=math.sin(a),math.cos(a)
 def leaf(d,w,y):return(cx+dx*d+dz*w,y,cz+dz*d-dx*w)
 pts=[leaf(.01,0,fy),leaf(h*.56,.096,fy),leaf(h*.84,.076,fy),leaf(h,0,fy),leaf(h*.84,-.076,fy),leaf(h*.56,-.096,fy),leaf(h*.72,0,fy-.065),leaf(h*.72,0,fy+.04)];fs=[(j,(j+1)%6,6) for j in range(6)]+[((j+1)%6,j,7) for j in range(6)];me=bpy.data.meshes.new('Faceted fan');me.from_pydata(pts,[],fs);me.update();o=bpy.data.objects.new('Sinulog / pierced plume',me);bpy.context.collection.objects.link(o);me.materials.append(red if i%2==0 else sun);parent(o);rod('Sinulog / quill',[leaf(.05,0,fy-.012),pts[6],leaf(h*.94,0,fy-.015)],.011,gold)
for i in range(14):
 a=math.radians(-72+i*11.1);h=1.82+.12*math.sin(i*4);x=cx+h*math.sin(a);z=cz+h*math.cos(a);cyl('Sinulog / confetti',(x,fy-.02,z),(0,1,0),.031+(i%3)*.008,.025,[red,blue,sun][i%3]);
# Clean obsolete unreferenced theme resources from source.
for m in list(bpy.data.materials):
 if m.users==0:bpy.data.materials.remove(m)
for i in list(bpy.data.images):
 if i.users==0:bpy.data.images.remove(i)
# Studio rendering is a real render of the exact exported mesh.
for o in bpy.data.objects:
 if o.name=='Studio / shadow floor':o.location.z=-.32
bpy.ops.object.camera_add(location=(-5.6,-7.8,4.95));cam=bpy.context.object;cam.name='Studio / camera';cam.rotation_euler=(Vector((0,0,1.55))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=5.95
scene=bpy.context.scene;scene.camera=cam;scene.render.engine='CYCLES';scene.cycles.samples=14;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=900;scene.render.resolution_y=820;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update();bpy.ops.wm.save_as_mainfile(filepath=str(R/'philippines.blend'))
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
 if not o.name.startswith('Studio') and o.type in ['MESH','EMPTY']:o.select_set(True)
bpy.context.view_layer.objects.active=lid;bpy.ops.export_scene.gltf(filepath=str(R/'philippines.glb'),export_format='GLB',use_selection=True,export_apply=True,export_animations=False)
scene.render.filepath=str(R/'poster.png');bpy.ops.render.render(write_still=True)
print('PHILIPPINES AUTHORED')
