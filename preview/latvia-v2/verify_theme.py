import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'latvia.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Stork / red leg',2);parts('Stork / beak',1);parts('Blackheads / gable step',10);parts('Blackheads / clock dial',2);parts('Stork / folded wing',2);assert hit(.86,-.08)[0]=='Stork / body';assert hit(-.36,.04)[0].startswith('Blackheads / steep roof');assert len([o for o in sc.objects if o.name.startswith('Belt / amber lozenge')])==12
for ob in parts('Stork / red leg',2):
 v=min((ob.matrix_world@v.co for v in ob.data.vertices),key=lambda v:v.z);assert abs(v.z-1.978)<.012
out['stork_legs_meet_lid']=True
assert len([o for o in sc.objects if o.name.startswith('Sash /')])==4
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
