import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;s=R.name.split('-')[0];bpy.ops.wm.open_mainfile(filepath=str(R/(s+'.blend')),use_scripts=False);bpy.context.view_layer.update();O=bpy.data.objects;lid=O['Lid_Hinge'];features={}
def check(prefix,n):
 group=[o for o in O if o.name.startswith(prefix)];assert len(group)==n and all(o.parent==lid for o in group),(prefix,len(group));features[prefix]=n;return group
def vert(o):return [o.matrix_world@v.co for v in o.data.vertices]
def ray(x,y,z):
 hit,pt,n,face,obj,mat=bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((x,y,z)),Vector((0,0,-1)));assert hit;return obj.name

for pref,n in [('Tallinn / spire',3),('Tallinn / gabled roof',6),('Tallinn / limestone tower',3),('Bog / open peat lake',1),('Bog / hummock shore',1)]:check(pref,n)
for x,y in [(-.82,.17),(0,.44),(.94,.13)]:assert ray(x,y,4).startswith('Tallinn / spire');assert ray(x,y,2.076).startswith('Bog / hummock shore')
assert ray(-.26,-.30,4)=='Bog / open peat lake';assert len([o for o in O if o.name.startswith('Inlay / honey amber')])==10
assert not any(o.type=='FONT' for o in O); assert len([o for o in O if o.name.startswith('Sash /')])==4
out={'saved_source_reopened':True,'lid_owned_features':features,'status':'PASS'};(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
