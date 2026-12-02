import bpy,json
from mathutils import Vector
from pathlib import Path
R=Path(__file__).resolve().parent
bpy.ops.wm.open_mainfile(filepath=str(R/'germany.blend'),use_scripts=False);bpy.context.view_layer.update();sc=bpy.context.scene;dep=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];parts=[o for o in bpy.data.objects if o.name.startswith('Architecture /')];assert parts and all(o.parent==lid for o in parts)
def count(prefix):return sum(o.name.startswith(prefix) for o in bpy.data.objects)
def ray(x,z):
 hit,loc,no,idx,obj,m=sc.ray_cast(dep,Vector((x,-1.05,z)),Vector((0,1,0)),distance=2.1);return obj.name if hit else None
counts={n:count('Architecture / '+n) for n in ['Doric shaft','horse barrel','eagle wing','chariot wheel']};counts['carved leaves']=count('Carving / lobed oak leaf');assert list(counts.values())==[12,4,2,2,16],counts
probes=[ray(x,2.48) for x in [-.975,-.525,0,.525,.975,-1.2]];assert probes[:5]==[None]*5 and 'Doric shaft' in probes[-1],probes
report=dict(architecture_lid_meshes=len(parts),counts=counts,passage_and_solid_control=probes);(R/'theme-check.json').write_text(json.dumps(report,indent=2));print(report)
