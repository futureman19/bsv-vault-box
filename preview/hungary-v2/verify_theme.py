import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;s=R.name.split('-')[0];bpy.ops.wm.open_mainfile(filepath=str(R/(s+'.blend')),use_scripts=False);bpy.context.view_layer.update();O=bpy.data.objects;lid=O['Lid_Hinge'];features={}
def check(prefix,n):
 group=[o for o in O if o.name.startswith(prefix)];assert len(group)==n and all(o.parent==lid for o in group),(prefix,len(group));features[prefix]=n;return group
def vert(o):return [o.matrix_world@v.co for v in o.data.vertices]
for pref,n in [('Parliament / copper dome',1),('Parliament / dome rib',12),('Chain / suspension chain',6),('Chain / suspended rod',30),('Chain / portal lintel',2),('Danube / river enamel',1)]:check(pref,n)
# Downward rays under deck at its centre and alongside it prove free water and span.
for x,y,z,target in [(0,-.45,2.145,'Danube / river enamel'),(.31,-.79,3,'Danube / river enamel'),(0,-.45,3,'Chain / road deck'),(0,.46,3.8,'Parliament / lantern')]:
 hit,pt,_,_,obj,_=bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((x,y,z)),Vector((0,0,-1)));assert hit and obj.name==target,(x,y,obj)
assert not any(o.type=='FONT' for o in O)
assert len([o for o in O if o.name.startswith('Sash /') and not o.parent])==4
out={'saved_source_reopened':True,'lid_owned_features':features,'status':'PASS'};(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
