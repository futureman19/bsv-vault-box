import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'italy.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Colosseum / arcade bay',28);parts('Duomo / marble rib',8);parts('Cypress / crown',5);assert hit(-.69,-.17)[0]=='Colosseum / arena';assert hit(.70,.18)[0]=='Duomo / gilt finial'
# A radial probe from the arena must pass under each arch but strike its crown higher up.
for j in range(18):
 a=(j+.5)*math.tau/18;dx=.90*math.cos(a);dy=.59*math.sin(a);direction=Vector((dx,dy,0)).normalized()
 for h,solid in [(2.09,False),(2.25,True)]:
  ok,_,_,_,obj,_=sc.ray_cast(dg,Vector((-.69,-.17,h)),direction,distance=math.hypot(dx,dy)+.03);assert bool(ok)==solid,(j,h,obj);assert not solid or obj.name.startswith('Colosseum / arcade bay')
out['radial_aperture_and_crown_probes']=36
assert len([o for o in sc.objects if o.name.startswith('Sash /')])==4
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
