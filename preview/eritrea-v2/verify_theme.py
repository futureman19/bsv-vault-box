import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;s=R.name.split('-')[0];bpy.ops.wm.open_mainfile(filepath=str(R/(s+'.blend')),use_scripts=False);bpy.context.view_layer.update();O=bpy.data.objects;lid=O['Lid_Hinge'];features={}
def check(prefix,n):
 group=[o for o in O if o.name.startswith(prefix)];assert len(group)==n and all(o.parent==lid for o in group),(prefix,len(group));features[prefix]=n;return group
def vert(o):return [o.matrix_world@v.co for v in o.data.vertices]
def ray(x,y,z):
 hit,pt,n,face,obj,mat=bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((x,y,z)),Vector((0,0,-1)));assert hit;return obj.name

for pref,n in [('Station / unsupported tapered wing',2),('Station / wrap glazing',1),('Station / pump head',4),('Station / blank central fin',1),('Coast / elliptical',1)]:check(pref,n)
for sign in [-1,1]:
 assert ray(sign*1.29,.09,4).startswith('Station / unsupported'); assert ray(sign*1.29,.09,2.38).startswith('Station / pale traffic island')
 assert ray(sign*.91,-.13,2.39).startswith('Station / pump head')
assert not any(o.type=='FONT' for o in O); assert len([o for o in O if o.name.startswith('Sash /')])==4
out={'saved_source_reopened':True,'lid_owned_features':features,'status':'PASS'};(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
