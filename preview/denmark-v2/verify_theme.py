import bpy,json,math
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;bpy.ops.wm.open_mainfile(filepath=str(R/'denmark.blend'),use_scripts=False);sc=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get();lid=bpy.data.objects['Lid_Hinge'];out={}
def parts(prefix,n):
 obs=sorted([o for o in sc.objects if o.name.startswith(prefix)],key=lambda o:o.name);assert len(obs)==n and all(o.parent==lid for o in obs),(prefix,len(obs));out[prefix]=len(obs);return obs
def hit(x,y):
 found,loc,_,_,obj,_=sc.ray_cast(dg,Vector((x,y,4)),Vector((0,0,-1)));assert found;return obj.name,loc.z
faces=parts('Nyhavn / facade',5);assert len(set(o.active_material.name for o in faces))==5;parts('Nyhavn / pitched roof',5);parts('Nyhavn / window glass',45);parts('Mill / sail spar',4);parts('Mill / lattice rung',24);parts('Mill / tapered tower',1);parts('Mill / gallery',1);out['surface_probes']=[hit(-.45,-.33),hit(1.10,.025)];assert out['surface_probes'][0][0].startswith('Nyhavn / canal') and out['surface_probes'][1][0].startswith('Mill / onion cap')
assert len([o for o in sc.objects if o.name.startswith('Sash /')])==4
(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
