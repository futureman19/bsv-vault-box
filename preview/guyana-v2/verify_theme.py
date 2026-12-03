import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;s=R.name.removesuffix('-v2');bpy.ops.wm.open_mainfile(filepath=str(R/(s+'.blend')),use_scripts=False);bpy.context.view_layer.update();O=bpy.data.objects;lid=O['Lid_Hinge'];features={}
def check(prefix,n):
 group=[o for o in O if o.name.startswith(prefix)];assert len(group)==n and all(o.parent==lid for o in group),(prefix,len(group));features[prefix]=n;return group
def vert(o):return [o.matrix_world@v.co for v in o.data.vertices]

def downward(o,x,y):
 inv=o.matrix_world.inverted();hit,pt,*_=o.ray_cast(inv@Vector((x,y,4)),inv.to_3x3()@Vector((0,0,-1)));assert hit,(o.name,x,y);return (o.matrix_world@pt).z
assert len([o for o in O if o.name.startswith('Sash /') and not o.parent])==4
if s=='guyana':
 for n,c in [('Jaguar / tapered leg',4),('Jaguar / paw',4),('Jaguar / curling tail',1),('Jaguar / broken rosette',87),('Kaieteur / tabletop',1),('Kaieteur / continuous river',1)]:check(n,c)
 for o in check('Jaguar / paw',4):
  v=min(vert(o),key=lambda p:p.z);z=downward(O['Kaieteur / jaguar ledge'],v.x,v.y);assert abs(v.z-z)<.015
 river=O['Kaieteur / continuous river and drop'];verts=vert(river);assert max(v.z for v in verts)-min(v.z for v in verts)>.62
 for k in [0,1,2,3,4,5,6]:
  f=river.data.polygons[12*k+5];pt=river.matrix_world@f.center;hit,_,_,_,ob,_=bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(),pt+Vector((0,-.7,.7)),Vector((0,1,-1)).normalized());assert hit and ob==river,(k,ob)
else:
 for n,c in [('Turtle / head',2),('Turtle / front flipper',4),('Turtle / hind flipper',4),('Turtle / scute',14),('Basile / canopy',44),('Basile / volcanic massif',1)]:check(n,c)
 for o in check('Turtle / carapace',2):
  v=min(vert(o),key=lambda p:p.z);z=downward(O['Bioko / ocean'],v.x,v.y);assert v.z<z<max(v.z for v in vert(o))
 assert max(v.z for v in vert(O['Basile / volcanic massif']))>2.95
out={'status':'PASS','saved_source_reopened':True,'lid_owned_features':features};(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
