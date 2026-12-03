import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'southern-ocean.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Floe / drifting plate',32);parts('Albatross / banked wing',2);parts('Albatross / tail feather',6);parts('Berg /',3)
assert hit(.76,.30)[0]=='Berg / tabular crown' and hit(.76,.30)[1]>2.62
assert hit(-.63,-.29)[0]=='Albatross / breast' and hit(-.63,-.29)[1]>2.78
plates=[o for o in sc.objects if o.name.startswith('Case / pack-ice plate')];assert len(plates)==78 and all(o.parent is None for o in plates)
out['body_plates']=len(plates)
from collections import Counter
sample=Counter(hit(i*.07,j*.07)[0].split(' /')[0] for i in range(-24,25) for j in range(-14,15));assert sample['Floe']>400 and sample['Lid']>100 and sample['Albatross']>20 and sample['Berg']>60;out['lid_exposure_rays']=dict(sample)
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
