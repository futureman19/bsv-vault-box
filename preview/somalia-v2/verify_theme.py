from pathlib import Path
import bpy,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parent;n=R.name.removesuffix('-v2');bpy.ops.wm.open_mainfile(filepath=str(R/(n+'.blend')),use_scripts=False);lid=bpy.data.objects['Lid_Hinge'];dep=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update()
def family(prefix,count):
 objs=[o for o in bpy.data.objects if o.name.startswith(prefix)];assert len(objs)==count and all(o.parent==lid for o in objs),(prefix,len(objs));return objs
def ray(x,y,z,direction,expected):
 hit,loc,_,_,o,_=bpy.context.scene.ray_cast(dep,Vector((x,y,z)),Vector(direction));assert hit and o.name.startswith(expected),(x,y,z,o.name if o else None,expected);return [o.name,*loc]
def bvh(o):
 ev=o.evaluated_get(dep);m=ev.to_mesh();t=BVHTree.FromPolygons([o.matrix_world@v.co for v in m.vertices],[list(p.vertices) for p in m.polygons]);ev.to_mesh_clear();return t
probes=[]

boat=family('Dhow / pointed hull',1)[0];water=family('Sea / ocean swells',1)[0];assert bvh(boat).overlap(bvh(water)),'keel must enter swells'
sail=family('Dhow / bellied',1)[0];family('Dhow / stay',3);family('Dhow / raked',1);family('Dhow / sailcloth seam',4);family('Wake / wind streak',19);family('Dhow / sheer rail',2);assert len([o for o in bpy.data.objects if o.name.startswith('Case / brass upholstery')])==12
assert min(v.co.y for v in sail.data.vertices)<-.23;probes.append(ray(.23,-2,2.75,(0,1,0),'Dhow / bellied'));probes.append(ray(-1.38,.15,4,(0,0,-1),'Sea / ocean'));probes.append(ray(-.74,0,4,(0,0,-1),'Dhow / pointed hull'))

(R/'theme-check.json').write_text(json.dumps(dict(asset=n,feature_counts_and_lid_ownership=True,evaluated_rays=probes),indent=2));print('THEME PASS',len(probes))
