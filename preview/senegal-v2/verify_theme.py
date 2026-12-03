import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'senegal.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Baobab / foliage',14);parts('Goree / wall pier',2);parts('Retba / pink water',1);assert hit(.3,-.49)[0]=='Retba / pink water';
for x,z,expected in [(.89,2.32,False),(.59,2.32,True),(.89,2.70,True)]:
 ok,_,_,_,o,_=sc.ray_cast(dg,Vector((x,-.01,z)),Vector((0,1,0)),distance=.8);assert bool(ok)==expected,(x,z,ok,o)

assert len([o for o in sc.objects if o.name.startswith('Sash /')])==4
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
