from pathlib import Path
import bpy,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parent;n=R.name.split('-')[0];bpy.ops.wm.open_mainfile(filepath=str(R/(n+'.blend')),use_scripts=False);lid=bpy.data.objects['Lid_Hinge'];dep=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update()
def family(prefix,count):
 objs=[o for o in bpy.data.objects if o.name.startswith(prefix)];assert len(objs)==count and all(o.parent==lid for o in objs),(prefix,len(objs));return objs
def ray(x,y,z,direction,expected):
 hit,loc,_,_,o,_=bpy.context.scene.ray_cast(dep,Vector((x,y,z)),Vector(direction));assert hit and o.name.startswith(expected),(x,y,z,o.name if o else None,expected);return [o.name,*loc]
def bvh(o):
 ev=o.evaluated_get(dep);m=ev.to_mesh();t=BVHTree.FromPolygons([o.matrix_world@v.co for v in m.vertices],[list(p.vertices) for p in m.polygons]);ev.to_mesh_clear();return t
counts={'Terrace / retaining':3,'Terrace / grass':3,'Terrace / irregular':36,'Olive / ancient':1,'Olive / spreading':7,'Olive / twig':28,'Olive / lance':28}
probes=[ray(-1.49,0,4,(0,0,-1),'Terrace'),ray(-.93,0,2.28,(0,0,-1),'Terrace'),ray(.54,.15,2.30,(0,0,-1),'Terrace')];root=family('Olive / ancient',1)[0];assert bvh(root).overlap(bvh(bpy.data.objects['Terrace / grass ledge.002']))
for prefix,count in counts.items():family(prefix,count)
(R/'theme-check.json').write_text(json.dumps({'counts_and_lid_ancestry':counts,'evaluated_rays':probes,'attachment':True},indent=2));print(probes)
