from pathlib import Path
import bpy,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parent;n=R.name.removesuffix('-v2');bpy.ops.wm.open_mainfile(filepath=str(R/(n+'.blend')),use_scripts=False);lid=bpy.data.objects['Lid_Hinge'];dep=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update()
def family(prefix,count):
 objs=[o for o in bpy.data.objects if o.name.startswith(prefix)];assert len(objs)==count and all(o.parent==lid for o in objs),(prefix,len(objs));return objs
def ray(x,y,z,direction,expected):
 hit,loc,_,_,o,_=bpy.context.scene.ray_cast(dep,Vector((x,y,z)),Vector(direction));assert hit and o.name.startswith(expected),(x,y,z,o.name if o else None,expected);return [o.name,*loc]
counts={'Burj / setback wing': 27, 'Palm / frond': 16, 'Screen / interlaced': 14, 'Falcon / folded wing': 2, 'Falcon / hooked bill': 1}
for prefix,num in counts.items():family(prefix,num)
probes=[ray(x,y,5,(0,0,-1),prefix) for x,y,prefix in [(0.55, 0.33, 'Burj / tapering'), (-0.68, -0.65, 'Palm / trunk'), (1.07, -0.56, 'Falcon / hood'), (1.59, -0.68, 'Screen / enamel')]]
(R/'theme-check.json').write_text(json.dumps(dict(asset=n,counts=counts,evaluated_rays=probes),indent=2));print(probes)
