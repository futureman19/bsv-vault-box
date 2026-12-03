import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'mali.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Djenne / tower',3);parts('Djenne / toron',27);parts('Djenne / finial',3);parts('Djenne / pilaster',13);parts('Niger / river bend',1);out['bend_rays']=[]
for j in range(40):
 t=(j+.5)/40;name,z=hit(-1.61+t*3.18,-.635+.17*math.sin(t*math.tau*1.12+.22));assert name=='Niger / river bend';out['bend_rays'].append(z)
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
