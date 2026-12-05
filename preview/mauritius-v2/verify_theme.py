import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'mauritius.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Morne / basalt escarpment',1);parts('Dodo / hooked bill',1);parts('Dodo / folded wing',2);parts('Cane / culm',5);parts('Cane / blade',25);out['surface_probes']=[hit(0,.22),hit(-.89,-.30),hit(1.45,0)];assert out['surface_probes'][0][0].startswith('Morne / basalt') and out['surface_probes'][1][0].startswith('Dodo') and out['surface_probes'][2][0].startswith('Morne / lagoon');assert len([o for o in sc.objects if o.name.startswith('Rosette / carved')])==12
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
