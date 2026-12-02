import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'croatia.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Rampart / curtain',4);parts('Rampart / merlon',20);parts('Rampart / round bastion',5);parts('Rampart / tile roof',5);parts('Terrace / tufa ledge',3);parts('Terrace / jade basin',3);falls=parts('Karst / falling thread',14);out['basin_probes']=[hit(x,y) for x,y in [(.41,-.77),(.70,-.28),(1.0,.30)]];assert all(a.startswith('Terrace / jade basin') for a,b in out['basin_probes']);assert out['basin_probes'][0][1]<out['basin_probes'][1][1]<out['basin_probes'][2][1];out['visible_fall_lips']=[]
for o in falls:
 points=[o.matrix_world@v.co for v in o.data.vertices];exposed=any(hit(v.x,v.y)[0]==o.name for v in points);out['visible_fall_lips'].append(exposed)
assert all(out['visible_fall_lips'])
assert len([o for o in sc.objects if o.name.startswith('Sash /')])==4
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
