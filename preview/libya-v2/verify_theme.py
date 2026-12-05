import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'libya.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
parts('Ruin / arch voussoir',13);parts('Ruin / column shaft',6);parts('Dune / swept crest',3);parts('Oasis / leaning trunk',2);parts('Oasis / folded frond',22)
out['water']=hit(.96,-.46);assert out['water'][0].startswith('Oasis / green water')
def arch(z):
 found,pt,no,ix,o,m=sc.ray_cast(dg,Vector((-.66,-.5,z)),Vector((0,1,0)),distance=1.1);return o.name if found else None
out['aperture']=arch(2.68);out['crown']=arch(3.04);assert out['aperture'] is None and out['crown'].startswith('Ruin / arch')
assert len([o for o in sc.objects if o.name.startswith('Sash /')])==4
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
