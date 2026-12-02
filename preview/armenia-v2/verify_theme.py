import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parent;s=R.name.split('-')[0];bpy.ops.wm.open_mainfile(filepath=str(R/(s+'.blend')),use_scripts=False);bpy.context.view_layer.update();O=bpy.data.objects;lid=O['Lid_Hinge'];features={}
def check(prefix,n):
 group=[o for o in O if o.name.startswith(prefix)];assert len(group)==n and all(o.parent==lid for o in group),(prefix,len(group));features[prefix]=n;return group
def vert(o):return [o.matrix_world@v.co for v in o.data.vertices]
if s=='angola':
 for pref,n in [('Kalandula / cascade pleat',30),('Kalandula / curved rock',1),('Baobab / bottle trunk',1),('Baobab / bent bough',9),('Baobab / fork',18)]:check(pref,n)
 for o in [o for o in O if o.name.startswith('Kalandula / cascade pleat')]:
  v=vert(o);assert max(p.z for p in v)-min(p.z for p in v)>.40
 knoll=O['Baobab / earth knoll'];inv=knoll.matrix_world.inverted();hit,pt,*_=knoll.ray_cast(inv@Vector((1.13,.09,3)),inv.to_3x3()@Vector((0,0,-1)));assert hit and min(p.z for p in vert(O['Baobab / bottle trunk']))<=(knoll.matrix_world@pt).z
 assert len([o for o in O if o.name.startswith('Sash /') and not o.parent])==4
else:
 for pref,n in [('Ararat / greater summit',1),('Ararat / lesser summit',1),('Khor Virap / octagonal drum',1),('Khor Virap / conical cap',1),('Khachkar / cross relief',2),('Khachkar / wheel ray',8),('Khachkar / scroll relief',4)]:check(pref,n)
 assert max(p.z for p in vert(O['Ararat / greater summit']))>max(p.z for p in vert(O['Ararat / lesser summit']))+.3
 assert not any(o.type=='FONT' for o in O)
out={'saved_source_reopened':True,'lid_owned_features':features,'status':'PASS'};(R/'theme-check.json').write_text(json.dumps(out,indent=2));print(out)
