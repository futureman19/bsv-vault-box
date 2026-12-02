from pathlib import Path
import bpy,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parent;n=R.name.removesuffix('-v2');bpy.ops.wm.open_mainfile(filepath=str(R/(n+'.blend')),use_scripts=False);lid=bpy.data.objects['Lid_Hinge'];dep=bpy.context.evaluated_depsgraph_get();bpy.context.view_layer.update()
def family(prefix,count):
 objs=[o for o in bpy.data.objects if o.name.startswith(prefix)];assert len(objs)==count and all(o.parent==lid for o in objs),(prefix,len(objs));return objs
def ray(x,y,z,direction,expected):
 hit,loc,_,_,o,_=bpy.context.scene.ray_cast(dep,Vector((x,y,z)),Vector(direction));assert hit and o.name.startswith(expected),(x,y,z,o.name if o else None,expected);return [o.name,*loc]
counts={'Lightstick / crown filament': 14, 'Lightstick / grip': 2, 'Tiger / pupil': 2, 'Tiger / cheek stripe': 6, 'Tiger / brow stripe': 4, 'Stage / footlight': 13, 'Stage / monitor driver': 4}
for prefix,count in counts.items():family(prefix,count)
probes=[ray(*args) for args in [(-1.1, 0.18, 4, (0, 0, -1), 'Lightstick'), (1.1, 0.18, 4, (0, 0, -1), 'Lightstick'), (0, -2, 2.55, (0, 1, 0), 'Tiger / nose'), (0, -0.72, 4, (0, 0, -1), 'Stage')]]
shells=[o for o in bpy.data.objects if o.name.startswith(('Case / long shell','Case / end shell'))];assert len(shells)==4 and all(o.data.uv_layers.active and o.data.materials[0].name=='Polished shell' for o in shells)
(R/'theme-check.json').write_text(json.dumps(dict(asset=n,lid_owned_feature_counts=counts,evaluated_rays=probes,textured_body_panels=[o.name for o in shells]),indent=2));print('THEME PASS')
