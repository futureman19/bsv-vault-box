import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'nicaragua.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Granada / belfry',2);parts('Granada / cupola rib',12);parts('Granada / portico column',4);parts('Masaya / crater wall',1);out['exposed']=[hit(-.83,-.075),hit(-.83,.26),hit(.76,.53)];assert out['exposed'][0][0]=='Masaya / molten lake' and out['exposed'][1][0]=='Masaya / crater wall' and out['exposed'][1][1]>out['exposed'][0][1]+.10 and out['exposed'][2][1]>3
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
