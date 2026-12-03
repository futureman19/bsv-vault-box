import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'tuvalu.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Atoll / sandbank',3);parts('Palm / curved trunk',3);parts('Palm / folded frond',27);parts('Palm / coconut',9);parts('Canoe / crossbeam',2);parts('Canoe / dugout hull',1);parts('Canoe / outrigger float',1)
for x,y,p in [(0,.21,'Atoll / lagoon'),(0,-.15,'Canoe / dugout'),(0,-.49,'Canoe / outrigger'),(0,.72,'Atoll / sandbank')]:assert hit(x,y)[0].startswith(p),(x,y,hit(x,y))
assert len([o for o in sc.objects if o.name.startswith('Shell / nacre')])==20;out['lagoon_bank_hull_float_rays']=4

assert len([o for o in sc.objects if o.name.startswith('Sash /')])==4
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
