import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'mauritania.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Caravan / torso',3);parts('Caravan / hump',3);parts('Caravan / leg',12);parts('Chinguetti / square minaret',1);parts('Chinguetti / finial',4);parts('Dune / wind field',1);out['surface_probes']=[hit(-1.0,.24),hit(.13,-.44),hit(1.28,.41)];assert [p[0].split(' /')[0] for p in out['surface_probes']]==['Chinguetti','Caravan','Dune'];assert len([o for o in sc.objects if o.name.startswith('Inlay /')])==32
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
