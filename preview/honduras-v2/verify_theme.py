import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;s=R.name.split('-')[0];bpy.ops.wm.open_mainfile(filepath=str(R/(s+'.blend')),use_scripts=False);bpy.context.view_layer.update();O=bpy.data.objects;lid=O['Lid_Hinge'];features={}
def check(prefix,n):
 group=[o for o in O if o.name.startswith(prefix)];assert len(group)==n and all(o.parent==lid for o in group),(prefix,len(group));features[prefix]=n;return group
def vert(o):return [o.matrix_world@v.co for v in o.data.vertices]
for pref,n in [('Stela / carved upright',2),('Macaw / hooked upper bill',1),('Macaw / wing mantle',2),('Macaw / primary feather',6),('Macaw / cheek patch',2),('Macaw / tapering tail',3)]:check(pref,n)
a,b=check('Stela / carved upright',2);assert max(v.z for v in vert(a))>max(v.z for v in vert(b))+.20
assert max(v.x for v in vert(a))<min(v.x for v in vert(O['Macaw / breast']))
assert not any(o.type=='FONT' for o in O)
assert len([o for o in O if o.name.startswith('Sash /') and not o.parent])==4
out={'saved_source_reopened':True,'lid_owned_features':features,'status':'PASS'};(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
