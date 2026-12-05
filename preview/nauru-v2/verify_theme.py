import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'nauru.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Pinnacle / undercut limestone',10);parts('Reef / broken surf',22);out['exposed']=[hit(-.14,-.70),hit(.03,-.87),hit(.13,.28)];assert out['exposed'][0][0].startswith('Reef / shallow') and out['exposed'][1][0].startswith('Reef / deep') and out['exposed'][2][1]>2.65
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
