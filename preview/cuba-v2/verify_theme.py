import bpy,json
from pathlib import Path
from mathutils import Vector
R=Path(__file__).parent;bpy.ops.wm.open_mainfile(filepath=str(R/'cuba.blend'),use_scripts=False);bpy.context.view_layer.update();O=bpy.data.objects;lid=O['Lid_Hinge'];dep=bpy.context.evaluated_depsgraph_get()
def group(s):return [o for o in O if o.name.startswith(s)]
def verts(o):return [o.matrix_world@v.co for v in o.data.vertices]
groups={'Motor tire':4,'Motor whitewall':4,'Motor bumper':2,'Motor headlamp':2,'Arcade pierced bay':3,'Arcade cut voussoir':33,'Arcade column':4};counts={s:len(group(s)) for s in groups};assert counts==groups
assert all(o.parent==lid for o in O if o.name.startswith(('Motor','Arcade','Street')))
assert all(abs(min(v.z for v in verts(o))-2.0285)<.006 for o in group('Motor tire'))
for x in [-.84,0,.84]:
 hit,*_=bpy.context.scene.ray_cast(dep,Vector((x,0,2.78)),Vector((0,1,0)),distance=1.1);assert not hit
 hit,pos,n,idx,obj,m=bpy.context.scene.ray_cast(dep,Vector((x,0,3.05)),Vector((0,1,0)),distance=1.1);assert hit and obj.name.startswith('Arcade')
(R/'theme-check.json').write_text(json.dumps(dict(groups=counts,feature_geometry='PASS',lid_parentage='PASS'),indent=2));print('THEME PASS')
