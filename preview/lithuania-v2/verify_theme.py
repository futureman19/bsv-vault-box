import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'lithuania.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Castle / curtain',4);parts('Castle / corner tower',3);parts('Castle / conical roof',3);parts('Castle / pitched gable',3);parts('Bridge / timber deck',13)
out['water_probes']=[hit(x,y)[0] for x,y in [(1.29,0),(-1.3,0),(0,.79),(.41,-.70)]];assert all(x.startswith('Island / lake') for x in out['water_probes']);out['island']=hit(.15,.005)[0];assert out['island'].startswith('Island / shoreline');assert len([o for o in sc.objects if o.name.startswith('Amber / inset')])==12
assert len([o for o in sc.objects if o.name.startswith('Sash /')])==4
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
