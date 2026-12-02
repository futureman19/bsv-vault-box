"""Brief-led Palestine pilot. Authored mesh and maps; no photogrammetry.
Run maps.py first. Reproduction uses only the included trimmed mechanism.blend.
"""
import bpy,bmesh,math,random,json
from pathlib import Path
from mathutils import Vector,Matrix,Euler
R=Path(__file__).resolve().parent;random.seed(711)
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
# Linear-light colours: flag green #007A3D, flag red #CE1126, olive leaf greens.
limestone=mat('Limestone / pale cream',(.72,.66,.53),.46);maptex(limestone,'limestone.png','Base Color');maptex(limestone,'rough.png','Roughness',True)
stone=mat('Limestone / ashlar',(.60,.53,.40),.62)
stone2=mat('Limestone / weathered block',(.52,.45,.33),.70)
# House walls sit a clear step darker than the terrace walls so the building
# separates at thumbnail size instead of merging into the retaining walls.
house_stone=mat('House / limestone ashlar',(.395,.350,.280),.68);maptex(house_stone,'limestone.png','Base Color')
soil=mat('Terraced soil / ochre',(.36,.215,.095),.9);maptex(soil,'earth.png','Base Color')
gold=mat('Brass / warm satin',(.48,.30,.10),.28,.8)
black=mat('Flag / black',(.006,.006,.007),.44)
white=mat('Flag / white',(.86,.85,.82),.40)
green=mat('Flag / green',(.0,.1946,.0478),.46)
red=mat('Flag / red',(.6105,.0056,.0194),.46)
bark=mat('Olive / gnarled bark',(.105,.072,.040),.88)
leafm=[mat('Olive foliage / deep',(.074,.098,.038),.86),mat('Olive foliage / silver',(.182,.215,.104),.84),mat('Olive foliage / light',(.258,.296,.152),.82)]
wood=mat('House / door timber',(.085,.042,.016),.62)
dark=mat('Shadow / recess',(.035,.031,.024),.6)
weave=mat('Keffiyeh / woven cloth',(.87,.86,.83),.82);maptex(weave,'keffiyeh.png','Base Color');maptex(weave,'rough.png','Roughness',True)
def uv(o,axis='X',endgrain=False):
 layer=o.data.uv_layers.active or o.data.uv_layers.new(name='Oriented grain')
 for p in o.data.polygons:
  for li in p.loop_indices:
   co=o.data.vertices[o.data.loops[li].vertex_index].co
   u=co.y if axis=='Y' else co.x;v=co.y if abs(p.normal.z)>.7 else co.z
   if axis=='Y' and abs(p.normal.z)>.7:v=co.x
   layer.data[li].uv=(u/3.72+.5,v/1.7+.5)
def boxuv(o,scale=1.0):
 me=o.data;layer=me.uv_layers.active or me.uv_layers.new(name='Box projected')
 for p in me.polygons:
  n=p.normal
  for li in p.loop_indices:
   co=me.vertices[me.loops[li].vertex_index].co
   if abs(n.z)>=max(abs(n.x),abs(n.y)):u,v=co.x,co.y
   elif abs(n.x)>abs(n.y):u,v=co.y,co.z
   else:u,v=co.x,co.z
   layer.data[li].uv=(u/scale,v/scale)
def meshobj(n,verts,faces,mats,fmats=None,smooth=False,p=lid,closed=False):
 me=bpy.data.meshes.new(n);me.from_pydata(verts,[],faces);me.validate();me.update()
 for m in mats:me.materials.append(m)
 if fmats:
  for i,f in enumerate(me.polygons):f.material_index=min(fmats[i],len(mats)-1)
 if smooth:
  for f in me.polygons:f.use_smooth=True
 if closed:
  bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
 o=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(o)
 if p:parent(o,p)
 return o
class MB:
 """Accumulates vertices/faces/material indices for one merged object."""
 def __init__(self):self.v=[];self.f=[];self.m=[]
 def add(self,verts,faces,mi=0):
  b=len(self.v);self.v.extend([tuple(p) for p in verts])
  self.f.extend([tuple(i+b for i in fc) for fc in faces]);self.m.extend([mi]*len(faces))
 def box(self,c,s,mi=0,rot=None):
  cx,cy,cz=c;sx,sy,sz=s
  pts=[(-sx/2,-sy/2,-sz/2),(sx/2,-sy/2,-sz/2),(sx/2,sy/2,-sz/2),(-sx/2,sy/2,-sz/2),(-sx/2,-sy/2,sz/2),(sx/2,-sy/2,sz/2),(sx/2,sy/2,sz/2),(-sx/2,sy/2,sz/2)]
  if rot:
   e=Euler(rot).to_matrix();pts=[tuple(e@Vector(p)) for p in pts]
  self.add([(p[0]+cx,p[1]+cy,p[2]+cz) for p in pts],[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mi)
 def poly(self,pts,mi=0,want=None):
  if want is not None:
   n=Vector((0,0,0));m=len(pts)
   for i in range(m):
    a=Vector(pts[i]);b=Vector(pts[(i+1)%m]);n.x+=(a.y-b.y)*(a.z+b.z);n.y+=(a.z-b.z)*(a.x+b.x);n.z+=(a.x-b.x)*(a.y+b.y)
   if n.dot(Vector(want))<0:pts=list(reversed(pts))
  self.add(pts,[tuple(range(len(pts)))],mi)
 def obj(self,n,mats,smooth=False,p=lid,closed=False):
  return meshobj(n,self.v,self.f,mats,self.m,smooth,p,closed)
def ico(sub=2):
 bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1.0)
 bm.verts.ensure_lookup_table();bm.faces.ensure_lookup_table()
 v=[tuple(x.co) for x in bm.verts];f=[tuple(x.index for x in fc.verts) for fc in bm.faces];bm.free();return v,f
ICO=ico(2)
def lobe(mb,c,r,mi,rot=(0,0,0)):
 e=Euler(rot).to_matrix();mb.add([tuple(e@Vector((p[0]*r[0],p[1]*r[1],p[2]*r[2])))+(c[0],c[1],c[2]) for p in ICO[0]],ICO[1],mi)
def cube(n,loc,dim,material,p=None,bevel=.012,axis='X'):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=n;o.dimensions=dim;select(o);bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(material);uv(o,axis)
 if bevel:
  m=o.modifiers.new('Soft machined edges','BEVEL');m.width=min(bevel,min(dim)*.35);m.segments=3;bpy.ops.object.modifier_apply(modifier=m.name)
 if p:parent(o,p)
 return o
for o in bpy.data.objects:
 if o.type=='MESH' and not o.name.startswith('Studio'):
  o.data.materials.clear();o.data.materials.append(stone if o.name.startswith('Interior') else gold)
  if o.name.startswith('Interior'):uv(o,'Y' if 'end' in o.name else 'X')
# Brass top trim ring under the lid slab (replaces the mineral seam).
cube('Brass / clasp seat',(0,-1.255,1.36),(.56,.075,.47),gold,bevel=.025)
for sy in [-1,1]:
 cube('Brass / top trim',(0,sy*(1.14 if sy<0 else 1.10),1.618),(3.28,.16 if sy<0 else .08,.108),gold,bevel=.009)
for sx in [-1,1]:
 cube('Brass / side trim',(sx*1.74,0,1.618),(.16,2.05,.108),gold,bevel=.009)
 for sy in [-1,1]:cube('Brass / rim corner',(sx*1.745,sy*1.145,1.616),(.23,.19,.112),gold,bevel=.004)
slab=cube('Lid / limestone terrace slab',(0,0,1.828),(3.72,2.38,.30),limestone,lid,.045);boxuv(slab,1.3)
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
def tubes(n,lines,material,p=lid,sides=7,smooth=True):
 """Several tapered polylines in one mesh. lines = [(points,radii), ...]"""
 mb=MB()
 for points,radii in lines:
  verts=[];faces=[]
  for i,c in enumerate(points):
   c=Vector(c);t=Vector(points[min(i+1,len(points)-1)])-Vector(points[max(0,i-1)]);t.normalize();a=t.cross(Vector((0,1,0)))
   if a.length<.01:a=t.cross(Vector((1,0,0)))
   a.normalize();b=t.cross(a).normalized()
   for j in range(sides):verts.append(tuple(c+radii[i]*(a*math.cos(j*math.tau/sides)+b*math.sin(j*math.tau/sides))))
  for i in range(len(points)-1):
   for j in range(sides):
    a=i*sides+j;bb=i*sides+(j+1)%sides;faces.append((a,bb,bb+sides,a+sides))
  faces.extend([tuple(reversed(range(sides))),tuple((len(points)-1)*sides+j for j in range(sides))])
  mb.add(verts,faces,0)
 return meshobj(n,mb.v,mb.f,[material],None,smooth,p,closed=True)
def loft(n,sections,mat_body,p=lid,smooth=True):
 """Loft closed rings (each ring a list of equal-length points), capped top and bottom."""
 mb=MB();m=len(sections[0]);verts=[]
 for ring in sections:verts.extend(ring)
 k=len(sections);faces=[]
 for i in range(k-1):
  for j in range(m):
   a=i*m+j;b=i*m+(j+1)%m;faces.append((a,b,b+m,a+m))
 mb.add(verts,faces,0)
 mb.poly(list(sections[-1]),0,want=(0,0,1))
 mb.poly(list(sections[0]),0,want=(0,0,-1))
 return meshobj(n,mb.v,mb.f,[mat_body],None,smooth,p,closed=True)
exec(compile((R/'diorama.py').read_text(),str(R/'diorama.py'),'exec'))
# Medallion is solid, never an unexplained front opening.
def disk(n,loc,r,depth,rot=(math.pi/2,0,0)):
 bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=r,depth=depth,location=loc,rotation=rot);o=bpy.context.object;o.name=n;o.data.materials.append(gold);m=o.modifiers.new('Rounded brass','BEVEL');m.width=.005;m.segments=3;select(o);bpy.ops.object.modifier_apply(modifier=m.name);return o
disk('Medallion / solid emblem',(0,-1.258,.87),.13,.035)
bpy.ops.mesh.primitive_torus_add(major_segments=48,minor_segments=10,location=(0,-1.282,.87),major_radius=.107,minor_radius=.008,rotation=(math.pi/2,0,0));bpy.context.object.name='Medallion / raised rim';bpy.context.object.data.materials.append(gold)
disk('Side ring / mount',(-1.875,0,1.05),.085,.035,(0,math.pi/2,0))
bpy.ops.mesh.primitive_torus_add(major_segments=48,minor_segments=10,location=(-1.91,0,.91),major_radius=.125,minor_radius=.018,rotation=(0,math.pi/2,0));bpy.context.object.name='Side ring / hanging brass';bpy.context.object.data.materials.append(gold)
# Clean obsolete unreferenced theme resources from source.
for m in list(bpy.data.materials):
 if m.users==0:bpy.data.materials.remove(m)
for i in list(bpy.data.images):
 if i.users==0:bpy.data.images.remove(i)
# Studio rendering is a real render of the exact exported mesh.
for o in bpy.data.objects:
 if o.name=='Studio / shadow floor':o.location.z=-.32
bpy.ops.object.camera_add(location=(-5.0,-7.2,5.1));cam=bpy.context.object;cam.name='Studio / camera';cam.rotation_euler=(Vector((0,-.02,1.56))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=5.15
scene=bpy.context.scene;scene.camera=cam;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=4;scene.use_nodes=False;scene.render.resolution_x=900;scene.render.resolution_y=820;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
bpy.context.view_layer.update();bpy.ops.wm.save_as_mainfile(filepath=str(R/'palestine.blend'))
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.data.objects:
 if not o.name.startswith('Studio') and o.type in ['MESH','EMPTY']:o.select_set(True)
bpy.context.view_layer.objects.active=lid;bpy.ops.export_scene.gltf(filepath=str(R/'palestine.glb'),export_format='GLB',use_selection=True,export_apply=True,export_animations=False)
scene.render.filepath=str(R/'poster.png');bpy.ops.render.render(write_still=True)
print('PALESTINE AUTHORED')
