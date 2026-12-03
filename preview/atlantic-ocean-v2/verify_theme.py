import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'atlantic-ocean.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Rift /',2);parts('Beacon / rail stanchion',12);parts('Beacon / lantern mullion',6);parts('Surf / breaking swell',16)
assert hit(-.83,.57)[0]=='Beacon / copper roof' and hit(-.83,.57)[1]>3
for i in range(8,41,2):
 t=i/48;x=-1.61+3.20*t;y=-.62+.90*t+.14*math.sin(9*t)+.075*math.sin(22*t)
 assert hit(x,y)[0]=='Lid / polished slab',(x,y,hit(x,y));assert all(hit(x,y+side*.14)[0].startswith('Rift /') and hit(x,y+side*.14)[1]>2.04 for side in (-1,1))
out['rift_transects']=17
fields=[o for o in sc.objects if o.name.startswith('Case / carved wave field')];assert len(fields)==4
for o in fields:assert min(o.dimensions)>.043
out['four_sculpted_wave_fields']=True
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
