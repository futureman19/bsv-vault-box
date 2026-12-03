import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'tunisia.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Arena / arcade bay',36);parts('Gateway / arch stone',13);parts('Olive / lance leaf',12);parts('Gateway / brass stud',14);assert hit(.57,.44)[0]=='Arena / arena'
for j in range(18):
 a=(j+.5)*math.tau/18;dx=.86*math.cos(a);dy=.49*math.sin(a);direction=Vector((dx,dy,0)).normalized()
 for h,solid in [(2.08,False),(2.21,True)]:
  ok,_,_,_,obj,_=sc.ray_cast(dg,Vector((.57,.44,h)),direction,distance=math.hypot(dx,dy)+.012);assert bool(ok)==solid,(j,h,obj);assert not solid or obj.name.startswith('Arena / arcade bay')
ok,_,_,_,obj,_=sc.ray_cast(dg,Vector((-.56,-1,2.32)),Vector((0,1,0)));assert ok and obj.name=='Gateway / double door',obj;out['door_face_ray']=True;out['arena_opening_and_crown_rays']=36

assert len([o for o in sc.objects if o.name.startswith('Sash /')])==4
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
