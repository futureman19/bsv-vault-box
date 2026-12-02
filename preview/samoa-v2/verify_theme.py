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
counts={'Beach / tidal':1,'Beach / dune':1,'Fale / upright':10,'Fale / thatch':7,'Siapo / hanging':1,'Frangipani / petal':25,'Frangipani / heart':5,'Fale / eave':55}
probes=[ray(.13,.14,4,(0,0,-1),'Fale / thatch'),ray(.13,.14,2.49,(0,0,-1),'Fale / raised floor'),ray(-1.15,-.19,4,(0,0,-1),'Frangipani / heart')];assert not bpy.context.scene.ray_cast(dep,Vector((.13,-1.5,2.4)),Vector((0,1,0)))[0];panel=family('Siapo / hanging',1)[0];assert len([o for o in family('Fale / upright',10) if bvh(o).overlap(bvh(panel))])==2
for prefix,count in counts.items():family(prefix,count)
(R/'theme-check.json').write_text(json.dumps({'counts_and_lid_ancestry':counts,'evaluated_rays':probes,'attachment':True},indent=2));print(probes)
