from pathlib import Path
import bpy,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parent;n=R.name.removesuffix('-v2');bpy.ops.wm.open_mainfile(filepath=str(R/(n+'.blend')),use_scripts=False);lid=bpy.data.objects['Lid_Hinge'];dep=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update()
def family(prefix,count):
 objs=[o for o in bpy.data.objects if o.name.startswith(prefix)];assert len(objs)==count and all(o.parent==lid for o in objs),(prefix,len(objs));return objs
def ray(x,y,z,direction,expected):
 hit,loc,_,_,o,_=bpy.context.scene.ray_cast(dep,Vector((x,y,z)),Vector(direction));assert hit and o.name.startswith(expected),(x,y,z,o.name if o else None,expected);return [o.name,*loc]
counts={'Fort / battered bastion': 4, 'Fort / gate voussoir': 9, 'Dhow / drawing lateen': 1, 'Dhow / sheer hull': 1, 'Nacre / pearl': 1}
for k,v in counts.items():family(k,v)
probes=[ray(x,y,5,(0,0,-1),q) for x,y,q in [(1.35, 0.79, 'Fort / parapet'), (0.27, 0.39, 'Fort / terraced'), (1.29, -0.5, 'Nacre / pearl'), (0.22, -0.61, 'Dhow / drawing')]]
probes.append(ray(.238,-.30,2.14,(0,1,0),'Fort / rear curtain'))
(R/'theme-check.json').write_text(json.dumps(dict(counts=counts,rays=probes),indent=2));print(probes)
