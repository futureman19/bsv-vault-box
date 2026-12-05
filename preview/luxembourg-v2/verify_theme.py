import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'luxembourg.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Vianden / palace wing',3);parts('Vianden / chapel helm',1);parts('Vianden / steep gable',3);parts('Adolphe / curved rib',2);parts('Vianden / moss shelf',3);parts('Adolphe / spandrel pier',8)
for x in [.5,.8,1.1]:
 h=sc.ray_cast(dg,Vector((x,-1,2.16)),Vector((0,1,0)),distance=.9);assert not h[0],(x,h[4]);out['aperture_open']=True
h=sc.ray_cast(dg,Vector((.8,-1,2.475)),Vector((0,1,0)),distance=.9);assert h[0] and h[4].name.startswith('Adolphe / curved rib');out['arch_crown']=h[4].name
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
