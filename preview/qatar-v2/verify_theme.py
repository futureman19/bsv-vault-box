from pathlib import Path
import bpy,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parent;n=R.name.removesuffix('-v2');bpy.ops.wm.open_mainfile(filepath=str(R/(n+'.blend')),use_scripts=False);lid=bpy.data.objects['Lid_Hinge'];dep=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update()
def family(prefix,count):
 objs=[o for o in bpy.data.objects if o.name.startswith(prefix)];assert len(objs)==count and all(o.parent==lid for o in objs),(prefix,len(objs));return objs
def ray(x,y,z,direction,expected):
 hit,loc,_,_,o,_=bpy.context.scene.ray_cast(dep,Vector((x,y,z)),Vector(direction));assert hit and o.name.startswith(expected),(x,y,z,o.name if o else None,expected);return [o.name,*loc]
counts={'Doha / diagonal veil': 16, 'Torch / gallery': 8, 'Skyline / asymmetric sail': 3, 'Oryx / leg': 4, 'Oryx / horn': 2, 'Pearl / solitaire': 1}
for prefix,num in counts.items():family(prefix,num)
probes=[ray(x,y,5,(0,0,-1),prefix) for x,y,prefix in [(-0.52, 0.4, 'Doha / domed'), (0.2, 0.46, 'Torch / flared'), (-0.65, -0.48, 'Oryx / torso'), (0.75, -0.43, 'Pearl / solitaire')]]
(R/'theme-check.json').write_text(json.dumps(dict(asset=n,counts=counts,evaluated_rays=probes),indent=2));print(probes)
