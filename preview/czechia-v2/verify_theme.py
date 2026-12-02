import bpy,json
from mathutils import Vector
from pathlib import Path
R=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(R/'czechia.blend'),use_scripts=False);bpy.context.view_layer.update();sc=bpy.context.scene;dep=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];parts=[o for o in bpy.data.objects if o.name.startswith('Architecture /')];assert parts and all(o.parent==lid for o in parts)
def count(prefix):return sum(o.name.startswith(prefix) for o in bpy.data.objects)
def ray(x,z):
 hit,loc,no,idx,obj,m=sc.ray_cast(dep,Vector((x,-1.05,z)),Vector((0,1,0)),distance=2.1);return obj.name if hit else None
counts={n:count('Architecture / '+n) for n in ['spire','bridge tower arch pier','crystal step cut','engraved lancet']};assert list(counts.values())==[3,2,16,12],counts
probes=[ray(x,2.21) for x in [.84,.93,1.02,.69,1.17]];assert probes[:3]==[None]*3 and all('arch pier' in v for v in probes[3:]),probes
report=dict(architecture_lid_meshes=len(parts),counts=counts,passage_and_solid_control=probes);(R/'theme-check.json').write_text(json.dumps(report,indent=2));print(report)
